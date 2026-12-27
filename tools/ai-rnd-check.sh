#!/usr/bin/env bash
# File: "ai-rnd-check.sh"
#
# Аудит готовности проекта к ИИ-разработке по регламенту ai-rnd.
# Ничего не меняет; печатает оценку, находки и следующие шаги.
#
# Использование:
#   tools/ai-rnd-check.sh [--strict] [--json] [--quiet] <путь-к-проекту>
#   tools/ai-rnd-check.sh --report <файл> [--baseline <json>] <путь>
#
#   --report FILE    записать markdown-отчёт: тяжесть, «чем учтено»,
#                    new/unchanged против --baseline, что не проверено
#   --baseline FILE  предыдущий отчёт (--json) для дельты находок
#
# Коды возврата:
#   0 — критичных (P0) находок нет
#   1 — есть P0 (--strict: также P1)
#   2 — ошибка использования/путь не найден
#
# Среда: текущая — Linux; Windows — WSL/Git Bash (GNU grep/find).

set -uo pipefail

PROG=${0##*/}
SELF_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
STRICT=0
JSON=0
QUIET=0
ROOT=""
REPORT=""
BASELINE=""

while [ $# -gt 0 ]; do
    case "$1" in
        --strict) STRICT=1; shift ;;
        --json)   JSON=1; shift ;;
        --quiet)  QUIET=1; shift ;;
        --report)   REPORT=$2; shift 2 ;;
        --baseline) BASELINE=$2; shift 2 ;;
        -h|--help)
            sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        -*) echo "$PROG: unknown option $1" >&2; exit 2 ;;
        *)  ROOT=$1; shift ;;
    esac
done
[ -n "$ROOT" ] || { echo "usage: $PROG [--strict] [--json] <path>" >&2; exit 2; }
[ -d "$ROOT" ] || { echo "$PROG: not a directory: $ROOT" >&2; exit 2; }
cd "$ROOT" || exit 2

EXCLUDES=(--exclude-dir=.git --exclude-dir=vendor --exclude-dir=node_modules
          --exclude-dir=dist --exclude-dir=build --exclude-dir=target
          --exclude-dir=bin --exclude-dir=.venv --exclude-dir=__pycache__)

USE_GIT=0
git rev-parse --is-inside-work-tree >/dev/null 2>&1 && USE_GIT=1
[ "$USE_GIT" -eq 0 ] && blocked "git: не репозиторий — история/трассировка не проверялись"
command -v python3 >/dev/null 2>&1 || blocked "python3: ссылки/матрица/метрики не проверялись"
command -v go >/dev/null 2>&1 || { [ -f go.mod ] && blocked "go: тулчейн отсутствует — сборка/L1 не проверялись"; }

have_file() { [ -f "$1" ]; }
any_file() { local p; for p in "$@"; do [ -f "$p" ] && return 0; done; return 1; }
any_dir()  { local p; for p in "$@"; do [ -d "$p" ] && return 0; done; return 1; }
lines()    { wc -l < "$1" 2>/dev/null | tr -d ' '; }

# Быстрый поиск по отслеживаемым файлам (git grep), с fallback на grep.
scan_l() { # pattern [pathspec...]
    local pat=$1; shift
    if [ "$USE_GIT" -eq 1 ]; then
        git grep -l -E "$pat" -- . ':!vendor' ':!node_modules' ':!dist' \
            ':!build' ':!target' ':!bin' ':!.venv' ':!tools/research' 2>/dev/null
    else
        grep -rIl "${EXCLUDES[@]}" -E "$pat" "${@:-.}" 2>/dev/null
    fi
}
scan_q() {
    local out
    out=$(scan_l "$@" | head -n1)
    [ -n "$out" ]
}
has_target() { [ -f Makefile ] && grep -qE "^$1[[:space:]]*:" Makefile; }

SCORE=0
MAX=0
P0=(); P1=(); P2=(); WAIVED=(); BLOCKED=()
DETAIL=()

add() { # points max name detail
    SCORE=$((SCORE + $1)); MAX=$((MAX + $2))
    DETAIL+=("$1/$2|$3|$4")
}

# Освобождения: doc/ai/quality/AUDIT-WAIVERS.txt
#   КОД | причина | владелец | до ГГГГ-ММ-ДД
WAIVER_FILE=${AI_RND_WAIVERS:-doc/ai/quality/AUDIT-WAIVERS.txt}
declare -A WAIVED_CODES=()
if [ -f "$WAIVER_FILE" ]; then
    while IFS='|' read -r code reason owner until; do
        code=$(printf '%s' "$code" | tr -d '[:space:]')
        case "$code" in ''|'#'*) continue ;; esac
        WAIVED_CODES[$code]=1
    done < "$WAIVER_FILE"
fi
waived() { [ -n "${WAIVED_CODES[$1]:-}" ]; }
blocked() { BLOCKED+=("$1"); }

finding() { # level code text
    local lvl=$1 code=$2 text=$3
    if waived "$code"; then WAIVED+=("$code: $text"); return; fi
    local item="$code: $text"
    case "$lvl" in
        P0) P0+=("$item") ;;
        P1) P1+=("$item") ;;
        P2) P2+=("$item") ;;
    esac
}
p0() { finding P0 "${1%%|*}" "${1#*|}"; }
p1() { finding P1 "${1%%|*}" "${1#*|}"; }
p2() { finding P2 "${1%%|*}" "${1#*|}"; }

# 1. AGENTS.md ---------------------------------------------------------------
agents_pts=0
if any_file AGENTS.md; then
    agents_pts=1
    alines=$(lines AGENTS.md)
    if [ "$alines" -le 500 ]; then agents_pts=$((agents_pts + 1));
    else p2 "AGENTS-01|AGENTS.md разрастается ($alines строк > 500): вынести окружение в TOOLS.md, правила — в SPEC/ссылки (§7.3, PR-03)"; fi
else
    p0 "AGENTS-02|нет AGENTS.md — агенту не с чего начинать"
fi
quality=0
if any_file AGENTS.md; then
    if grep -qE 'make (check|test|gates)|go test|cargo test|pytest' AGENTS.md; then quality=$((quality + 1));
    else p1 "AGENTS-03|в AGENTS.md нет точных команд сборки/тестов"; fi
    if grep -qE 'Запрет|запрещ|Не делать|MUST NOT|нельзя' AGENTS.md; then :;
    else p1 "AGENTS-04|в AGENTS.md нет раздела запретов («что нельзя делать»)"; fi
fi
add "$agents_pts" 2 "AGENTS.md" "$([ -f AGENTS.md ] && echo "$(lines AGENTS.md) строк" || echo "нет")"
add "$quality" 1 "AGENTS: команды и запреты" "$quality/1"

# 2. IDEA -------------------------------------------------------------------
idea_pts=0
if any_file IDEA.md IDEA.txt SPEC/IDEA.txt SPEC/IDEA.md doc/SPEC/IDEA.md; then
    idea_pts=1
    idea_file=""
    for c in IDEA.md IDEA.txt SPEC/IDEA.md SPEC/IDEA.txt doc/SPEC/IDEA.md; do
        [ -f "$c" ] && { idea_file=$c; break; }
    done
    case "$idea_file" in
        doc/SPEC/IDEA.md) p2 "IDEA-05|IDEA в старом месте doc/SPEC/IDEA.md — перенести в корень IDEA.md (плейбуки A/B/C)" ;;
    esac
    if [ -n "$idea_file" ]; then
        grep -q 'idea:spec-map' "$idea_file" || \
            p2 "IDEA-03|IDEA без карты idea:spec-map/принципов — артефакт не проверяем (make idea-check)"
        if [ "${idea_file##*.}" = "md" ]; then
            idea_pdf="$(dirname "$idea_file")/IDEA.pdf"
            [ -s "$idea_pdf" ] || \
                p2 "IDEA-04|нет IDEA.pdf рядом с IDEA.md — производный артефакт не собран (make idea-pdf)"
        fi
    fi
else
    # идея подпроекта не заменяет идею проекта, но отмечаем
    if [ "$(find . -maxdepth 3 -name 'IDEA.*' -not -path './.git/*' 2>/dev/null | wc -l)" -gt 0 ]; then
        p1 "IDEA-01|IDEA есть только у подпроектов; нет IDEA проекта"
    else
        p1 "IDEA-02|нет IDEA — не зафиксировано «зачем»"
    fi
fi
add "$idea_pts" 1 "IDEA" "$([ "$idea_pts" -eq 1 ] && echo "есть" || echo "нет")"

# 3. SPEC core --------------------------------------------------------------
spec_pts=0
SPEC=""
for c in SPEC/SPEC.md SPEC/SPEC.txt doc/SPEC/SPEC.md doc/SPEC/SPEC.md SPEC.md SPEC.txt; do
    [ -f "$c" ] && { SPEC=$c; break; }
done
if [ -n "$SPEC" ]; then
    spec_pts=1
    reqs=$(grep -oE '\b(REQ|INV)-[A-Z0-9]+-[0-9]+' "$SPEC" 2>/dev/null | wc -l | tr -d ' ')
    musts=$(grep -oE '\b(MUST|SHOULD|MAY)\b' "$SPEC" 2>/dev/null | wc -l | tr -d ' ')
    legacy=$(grep -cE '^[[:space:]]*[A-Z][0-9]{1,2}[[:space:]]' "$SPEC" 2>/dev/null || true)
    [ "$reqs" -eq 0 ] && reqs=$musts
    [ "$reqs" -eq 0 ] && reqs=$legacy
    if [ "$reqs" -ge 5 ]; then spec_pts=$((spec_pts + 1));
    else p1 "SPEC-01|в SPEC мало требований ($reqs): ядро неполное"; fi
else
    p0 "SPEC-02|нет корневого SPEC — поведение нигде не зафиксировано"
fi
add "$spec_pts" 2 "SPEC-ядро" "${SPEC:-нет}"

# 4. Приложения -------------------------------------------------------------
app_pts=0
appdir=""
for d in SPEC doc/SPEC; do [ -d "$d" ] && { appdir=$d; break; }; done
apps=0; hasR=0; hasS=0
if [ -n "$appdir" ]; then
    apps=$(find "$appdir" -maxdepth 1 -type f \( -name '*.txt' -o -name '*.md' \) \
        ! -name 'SPEC.*' ! -name 'README.*' ! -name 'IDEA.*' 2>/dev/null | wc -l | tr -d ' ')
    if [ -n "$(find "$appdir" -maxdepth 1 \( -iname 'R.*' -o -iname 'SPEC-R-*' \) 2>/dev/null)" ]; then hasR=1; fi
    if [ -n "$(find "$appdir" -maxdepth 1 \( -iname 'S.*' -o -iname 'SPEC-S-*' \) 2>/dev/null)" ]; then hasS=1; fi
fi
# корневые SPEC-<тема> считаем приложениями (компактные проекты)
root_apps=$(find . -maxdepth 1 -type f -name 'SPEC-*' 2>/dev/null | wc -l | tr -d ' ')
[ "$root_apps" -gt "$apps" ] && apps=$root_apps
[ -n "$(find . -maxdepth 1 -iname 'SPEC-R-*' 2>/dev/null)" ] && hasR=1
[ -n "$(find . -maxdepth 1 -iname 'SPEC-S-*' 2>/dev/null)" ] && hasS=1
[ "$apps" -ge 3 ] && app_pts=1
[ "$hasR" -eq 1 ] && app_pts=$((app_pts + 1))
[ "$apps" -lt 3 ] && p1 "APP-01|приложений к SPEC мало ($apps): нужен минимум A–G, I, N, R"
[ "$hasR" -eq 0 ] && p2 "APP-02|нет приложения R (инструменты/утилиты)"
if [ "$hasS" -eq 0 ] && [ -n "$(scan_l 'СЗИ|ФСТЭК|сертификац' SPEC doc 2>/dev/null | head -n1)" ]; then
    p1 "APP-03|упоминается сертификация/СЗИ, но нет приложения S"
fi
add "$app_pts" 2 "Приложения SPEC" "$apps файл(ов)$([ "$hasR" -eq 1 ] && echo ", R есть")$([ "$hasS" -eq 1 ] && echo ", S есть")"

# 4b. Глоссарий RU/EN и гейт жаргонизмов (P-19, REQ-SELF-025/026) --------
# В подконтрольном проекте обязательны SPEC-P, машинный блок, скрипт и
# цель glossary-check в make check; у самого комплекта допускаются шаблоны.
is_kit_gloss=0
[ -f REGULATION.md ] && [ -f templates/SPEC.md ] && is_kit_gloss=1
GLOSS=""
for c in doc/SPEC/SPEC-P-glossary.md doc/SPEC/P.glossary.md SPEC-P-glossary.md doc/ai/GLOSSARY.md; do
    [ -f "$c" ] && { GLOSS=$c; break; }
done
if [ -z "$GLOSS" ] && [ "$is_kit_gloss" -eq 1 ] && [ -f templates/SPEC-P-glossary.md ]; then
    GLOSS=templates/SPEC-P-glossary.md
fi
gloss_pts=0
if [ -n "$GLOSS" ] && grep -qE '<!--[[:space:]]*glossary:jargon[[:space:]]*-->' "$GLOSS"; then
    gloss_pts=$((gloss_pts + 1))
elif [ -n "$GLOSS" ]; then
    p1 "GLOSS-02|$GLOSS: нет машинного блока glossary:jargon (P-19, REQ-SELF-025)"
else
    p1 "GLOSS-01|нет глоссария RU/EN SPEC-P — создать по шаблону templates/SPEC-P-glossary.md (P-19, REQ-SELF-026)"
fi
GLOSS_SCRIPT=""
if [ -f scripts/check-glossary.py ]; then
    GLOSS_SCRIPT=scripts/check-glossary.py
elif [ "$is_kit_gloss" -eq 1 ] && [ -f templates/scripts/check-glossary.py ]; then
    GLOSS_SCRIPT=templates/scripts/check-glossary.py
fi
gl_ok=0
gl_check_ok=0
if [ -n "$GLOSS_SCRIPT" ]; then
    # Агрегирующая цель (check/gates/process-check), содержащая glossary-check,
    # эквивалентна: шаблон не навязывает одно имя цели.
    gtarget=""
    for _gt in check gates process-check ci; do
        if grep -qE "^$_gt:.*(^|[[:space:]])glossary-check([[:space:]]|$)" Makefile 2>/dev/null; then
            gtarget=$_gt; break
        fi
    done
    if [ -n "$gtarget" ]; then
        gl_ok=1
    elif has_target glossary-check; then
        p1 "GLOSS-04|цель glossary-check не входит в check/gates/process-check — гейт не блокирует (P-19, REQ-SELF-026)"
    else
        p1 "GLOSS-03|нет цели glossary-check в Makefile (P-19, REQ-SELF-026)"
    fi
    if [ -n "$GLOSS" ] && command -v python3 >/dev/null 2>&1; then
        case "$GLOSS" in
            templates/SPEC-P-glossary.md)
                if python3 "$GLOSS_SCRIPT" --self-test >/dev/null 2>&1 \
                    && python3 "$GLOSS_SCRIPT" --validate "$GLOSS" >/dev/null 2>&1; then
                    gl_check_ok=1
                else
                    p1 "GLOSS-05|заготовка глоссария/скрипта не проходит self-test/validate"
                fi ;;
            *)
                if python3 "$GLOSS_SCRIPT" --self-test >/dev/null 2>&1 \
                    && python3 "$GLOSS_SCRIPT" --root . >/dev/null 2>&1; then
                    gl_check_ok=1
                else
                    gl_out=$(python3 "$GLOSS_SCRIPT" --root . 2>&1 | head -n1 | tr '\n' ' ')
                    p1 "GLOSS-05|гейт глоссария не проходит: ${gl_out:-self-test}"
                fi ;;
        esac
    fi
else
    p1 "GLOSS-03|нет scripts/check-glossary.py — гейт жаргонизмов не установлен (P-19, REQ-SELF-026)"
fi
[ "$gl_ok" -eq 1 ] && [ "$gl_check_ok" -eq 1 ] && gloss_pts=$((gloss_pts + 1))
add "$gloss_pts" 2 "Глоссарий RU/EN" "$([ -n "$GLOSS" ] && echo "$GLOSS" || echo "нет")$([ "$gl_ok" -eq 1 ] && echo ", gate ok")"

# 4a. Процессные разделы SPEC (роли/изменения/дефекты/аудит) ---------------
# Эвристика: ядро по ГОСТ 19.201/34.602 обязано содержать не только
# требования, но и порядок работы. Ищем маркеры в SPEC и приложениях.
proc_scope=""
[ -n "$SPEC" ] && proc_scope="$SPEC"
if [ -n "$appdir" ]; then
    while IFS= read -r _f; do proc_scope="$proc_scope $_f"; done \
        < <(find "$appdir" -maxdepth 1 -type f \
            \( -name '*.md' -o -name '*.txt' \) 2>/dev/null)
fi
proc_missing=""
check_proc() { # label pattern
    if [ -z "$(grep -El "$2" $proc_scope 2>/dev/null | head -n1)" ]; then
        proc_missing="$proc_missing $1"
    fi
}
is_kit=0
[ -f REGULATION.md ] && [ -f templates/SPEC.md ] && is_kit=1
if [ -n "$proc_scope" ] && [ "$is_kit" -eq 0 ]; then
    # Для самого комплекта doc/SPEC — мета-спека: PROC-01 не применим.
    check_proc "роли" 'REQ-ROLE|RACI|ответственност'
    check_proc "изменения" 'REQ-CHG|CR-|изменени'
    check_proc "дефекты" 'REQ-DEF|BUG-|дефект'
    check_proc "аудит" 'REQ-AUD|AUD-|аудит'
    [ -n "$proc_missing" ] && p1 \
        "PROC-01|в SPEC нет процессных разделов:$proc_missing (роли, изменения, дефекты, аудит — REGULATION §2.3)"
fi

# 5. Подпроекты и наследование ---------------------------------------------
subs=$(find . -mindepth 2 -maxdepth 3 \( -name 'SPEC.txt' -o -name 'SPEC.md' \) 2>/dev/null \
       | grep -vE '^./\.git/|^./doc/|/templates?/|/testdata/|/examples?/|/fixtures?/|/pkg/|/internal/|/cmd/|/tools/' | wc -l | tr -d ' ')
sub_pts=0
if [ "$subs" -eq 0 ]; then
    sub_pts=1   # подпроектов нет - требование не применимо
elif [ "$subs" -gt 0 ]; then
    if [ "$USE_GIT" -eq 1 ]; then
        inh=$(git grep -l -E 'НАСЛЕДОВАНИЕ|Родительский SPEC|inherits|родительский SPEC' -- '*SPEC.txt' '*SPEC.md' 2>/dev/null | wc -l | tr -d ' ')
    else
        inh=$(grep -rIl "${EXCLUDES[@]}" -E 'НАСЛЕДОВАНИЕ|Родительский SPEC|inherits|родительский SPEC' \
              --include='SPEC.txt' --include='SPEC.md' . 2>/dev/null | wc -l | tr -d ' ')
    fi
    if [ "$inh" -gt 0 ]; then sub_pts=1;
    else p1 "SUB-01|у подпроектов ($subs) нет объявленного наследования SPEC"; fi
fi
add "$sub_pts" 1 "Подпроекты" "$subs SPEC подпроект(ов), наследование: $sub_pts/1"

# 6. Контракты --------------------------------------------------------------
contract_pts=0
if any_file SPEC/contracts.snapshot doc/SPEC/contracts.snapshot doc/SPEC/SPEC-contracts.snapshot SPEC-contracts.snapshot contracts.snapshot; then
    contract_pts=1
elif [ -n "$(find . -maxdepth 3 \( -name '*.schema.json' -o -name 'openapi*.yaml' -o -name 'openapi*.json' \) -not -path './.git/*' 2>/dev/null | head -n1)" ]; then
    contract_pts=1
else
    p1 "CON-01|нет снимка контрактов/схемы — контракты не защищены"
fi
add "$contract_pts" 1 "Контракты" "$([ "$contract_pts" -eq 1 ] && echo "есть" || echo "нет")"

# 7. Трассировка ------------------------------------------------------------
tr_pts=0
if [ "$USE_GIT" -eq 1 ]; then
    spec_tags=$(git grep -l -E '(//|#) *spec:' -- '*_test.go' '*test*.py' '*.sh' 2>/dev/null | wc -l | tr -d ' ')
    orig_tags=$(git grep -l -E '(//|#) *origin:' -- '*_test.go' '*test*.py' '*.sh' 2>/dev/null | wc -l | tr -d ' ')
else
    spec_tags=$(grep -rIl "${EXCLUDES[@]}" -E '(//|#) *spec:' --include='*_test.go' --include='*test*.py' --include='*.sh' . 2>/dev/null | wc -l | tr -d ' ')
    orig_tags=$(grep -rIl "${EXCLUDES[@]}" -E '(//|#) *origin:' --include='*_test.go' --include='*test*.py' --include='*.sh' . 2>/dev/null | wc -l | tr -d ' ')
fi
[ "$spec_tags" -gt 0 ] && tr_pts=$((tr_pts + 1))
[ "$orig_tags" -gt 0 ] && tr_pts=$((tr_pts + 1))
[ "$spec_tags" -eq 0 ] && p1 "TR-01|нет тегов 'spec:' — требования не связаны с тестами"
[ "$orig_tags" -eq 0 ] && p2 "TR-02|нет тегов 'origin:' — регресс не связан с происхождением"
add "$tr_pts" 2 "Трассировка" "spec:$spec_tags файл(ов), origin:$orig_tags"

# 7a. Фантомные ссылки spec: (PR-02, §4.6) — балл не меняется.
# Ссылка на ID, которого нет ни в одном документе SPEC, — ошибка гейта.
if command -v python3 >/dev/null 2>&1; then
    phantom=$(python3 - <<'PY' 2>/dev/null
import glob, os, re
IDRE = re.compile(r'^(REQ|INV|AC|FEAT)-[A-Z0-9]+-[0-9]+$')
IDSCAN = re.compile(r'\b(REQ|INV|AC|FEAT)-[A-Z0-9]+-[0-9]+\b')
SKIP_DIRS = {'.git', 'vendor', 'node_modules', 'dist', 'build', 'target',
             'bin', '.venv', '__pycache__'}
defined = set()
scopes = set()
for root, dirs, files in os.walk('.'):
    dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
    for fn in files:
        if fn.startswith('SPEC') and fn.endswith(('.md', '.txt')):
            scopes.add(root)
            defined |= {m.group(0) for m in IDSCAN.finditer(
                open(os.path.join(root, fn), encoding='utf-8',
                     errors='replace').read())}
if defined:
    refs = set()
    files = glob.glob('**/*_test.go', recursive=True) + \
        glob.glob('**/*.sh', recursive=True)
    for p in files:
        if any(s in '/' + p for s in ('/node_modules/', '/vendor/',
                                      '/dist/', '/build/')):
            continue
        for line in open(p, encoding='utf-8', errors='replace'):
            m = re.search(r'(?://|#)\s*spec:\s*(.+)$', line)
            if not m:
                continue
            for tok in re.split(r'[,\s]+', m.group(1)):
                tok = tok.strip('`"\'().;:')
                if IDRE.match(tok):
                    refs.add(tok)
    missing = sorted(refs - defined)
    if missing:
        print(' '.join(missing[:5]) + f" (found {len(missing)}, scopes: "
              + ', '.join(sorted(scopes)) + ')')
PY
)
    [ -n "$phantom" ] && p1 "TR-03|ссылки spec: на несуществующие ID: $phantom — фантомная ссылка (§4.6, PR-02)"
fi

# 8. Матрица ----------------------------------------------------------------
matrix_pts=0
if [ -n "$(find . -maxdepth 4 \( -iname '*traceability*' -o -iname '*trace*matrix*' -o -iname 'TRACE.txt' \) 2>/dev/null | grep -v '^./.git/' | head -n1)" ]; then
    matrix_pts=1
else
    p2 "MAT-01|нет матрицы трассировки (генерируемой)"
fi
add "$matrix_pts" 1 "Матрица" "$([ "$matrix_pts" -eq 1 ] && echo "есть" || echo "нет")"

# 9. doc/ai ----------------------------------------------------------------
ai_pts=0
ai_dirs=$(find doc/ai -maxdepth 1 -type d 2>/dev/null | wc -l | tr -d ' ')
[ "$ai_dirs" -ge 4 ] && ai_pts=1
if [ ! -d doc/ai ]; then p1 "AI-01|нет doc/ai — отчётам агента негде жить"
elif [ "$ai_dirs" -lt 4 ]; then p2 "AI-02|doc/ai неполон ($ai_dirs каталогов)"; fi
add "$ai_pts" 1 "doc/ai" "$ai_dirs каталог(ов)"

ai2=0
if any_file doc/ai/README.md doc/ai/README.txt; then ai2=$((ai2 + 1)); else p2 "AI-03|нет doc/ai/README.* (соглашения серии)"; fi
if any_file doc/ai/STATE.md doc/ai/STATE.md; then ai2=$((ai2 + 1)); else p2 "AI-04|нет doc/ai/STATE.md (снимок состояния)"; fi
add "$ai2" 2 "doc/ai: README/STATE" "$ai2/2"

# 10. Дефекты ---------------------------------------------------------------
bug_pts=0
bugs=0
[ -d doc/ai/bugs ] && bugs=$(find doc/ai/bugs -maxdepth 1 \( -name '*.txt' -o -name '*.md' \) ! -name 'README.*' 2>/dev/null | wc -l | tr -d ' ')
[ "$bugs" -gt 0 ] && bug_pts=$((bug_pts + 1))
if [ "$bugs" -gt 0 ]; then
    if grep -rIq -E 'Происхождение' doc/ai/bugs 2>/dev/null; then bug_pts=$((bug_pts + 1));
    else p1 "BUG-01|в отчётах о дефектах нет раздела «Происхождение»"; fi
else
    p1 "BUG-02|нет отчётов о дефектах (doc/ai/bugs) — дисциплина не начата"
fi
add "$bug_pts" 2 "Дефекты" "$bugs отчёт(ов)"

# 10a. Закрытый дефект нового образца без ссылки/даты закрытия (BUG-03).
bug_closure=""
for f in $(find doc/ai/bugs -maxdepth 1 -type f -name '*.md' 2>/dev/null); do
    base=$(basename "$f")
    case "$base" in README*) continue ;; esac
    num=${base%%[!0-9]*}
    [ -n "$num" ] || continue
    [ "$num" -ge 11 ] 2>/dev/null || continue
    grep -qE '^\|[[:space:]]*Статус[[:space:]]*\|[^|]*(ИСПРАВЛЕН|ЗАКРЫТ)' "$f" || continue
    val=$(grep -m1 -E '^\|[[:space:]]*Закрытие[[:space:]]*\|' "$f" | cut -d'|' -f3 | xargs)
    if [ -z "$val" ] || [ "${val#<}" != "$val" ]; then
        bug_closure="$bug_closure $base"
    fi
done
[ -n "$bug_closure" ] && p2 "BUG-03|закрытый дефект без ссылки/даты закрытия:$bug_closure (§5.2)"

# 11. Долг/решения ---------------------------------------------------------
dd_pts=0
if [ -d doc/ai/debt ] || [ -d doc/ai/dept ] || any_file doc/ai/TECH-DEBT.txt doc/ai/debt/TECH-DEBT.txt; then dd_pts=$((dd_pts + 1)); else p1 "DD-01|нет реестра техдолга"; fi
if [ -f doc/ai/debt/TECH-DEBT.md ] && [ -f "$SELF_DIR/debt_check.py" ]; then
    dd_out=$(python3 "$SELF_DIR/debt_check.py" --check --root "$PWD" 2>&1 || true)
    if [ -n "$dd_out" ] && printf '%s' "$dd_out" | grep -qE '^(DB-[0-9]{2}:)'; then
        p1 "DD-03|реестр техдолга не проходит debt-check: $(printf '%s' "$dd_out" | grep -E '^(DB-[0-9]{2}:)' | head -n2 | tr '\n' '; ')"
    fi
fi
if any_file doc/ai/quality/DECISIONS.md doc/ai/quality/DECISIONS.md doc/ai/DECISIONS.md doc/ai/DECISIONS.md; then dd_pts=$((dd_pts + 1)); else p1 "DD-02|нет реестра решений (D-*)"; fi
add "$dd_pts" 2 "Долг/решения" "$dd_pts/2"

# 12. Гейты ----------------------------------------------------------------
gate_pts=0
if has_target check || has_target test; then gate_pts=$((gate_pts + 1)); else p0 "GATE-01|нет цели make check/test — нечего запускать"; fi
if has_target gates || has_target sdd-check || any_file .gitlab-ci.yml .github/workflows/*.yml 2>/dev/null; then
    gate_pts=$((gate_pts + 1))
else
    p1 "GATE-02|нет полного гейта (make gates/sdd-check) и CI"
fi
add "$gate_pts" 2 "Гейты" "$gate_pts/2"

# 13. Храповики/baseline ---------------------------------------------------
ratchet=0
if [ -n "$(find . -maxdepth 4 \( -iname '*baseline*' -o -iname '*ratchet*' \) -not -path './.git/*' 2>/dev/null | head -n1)" ] \
   || [ -n "$(scan_l 'храповик|ratchet' doc 2>/dev/null | head -n1)" ]; then ratchet=1; else p2 "RAT-01|нет baselines/храповиков (покрытие, SAST, флаки)"; fi
add "$ratchet" 1 "Храповики" "$([ "$ratchet" -eq 1 ] && echo "есть" || echo "нет")"

# 13a. История метрик (REGULATION §10, PR-20) — балл не меняется.
if [ -d doc/ai ] && [ -f go.mod ]; then
    if [ -z "$(find . -maxdepth 4 -name 'METRICS-HISTORY*' -not -path './.git/*' 2>/dev/null | head -n1)" ]; then
        p2 "MET-01|нет истории метрик (METRICS-HISTORY) — тренд не виден (§10, PR-20)"
    fi
fi

# 14. Документы ------------------------------------------------------------
doc_pts=0
if [ -n "$(find . -maxdepth 4 \( -name 'build-docs.sh' -o -name 'release-docs.tsv' -o -name 'build-manual.sh' \) -not -path './.git/*' 2>/dev/null | head -n1)" ] \
   || has_target docs || [ -d doc/release ]; then
    doc_pts=1
else
    p2 "DOC-01|нет сборки релизных документов (TXT/ODT/PDF)"
fi
add "$doc_pts" 1 "Сборка документов" "$([ "$doc_pts" -eq 1 ] && echo "есть" || echo "нет")"

# 15. Журналы --------------------------------------------------------------
j_pts=0
if any_file AGENT-LOG.md; then j_pts=1
elif any_file ChangeLog.ai; then
    j_pts=1; p2 "J-01|ChangeLog.ai — legacy: переименовать в AGENT-LOG.md (D-09, playbook E)"
else p1 "J-01|нет AGENT-LOG.md — история действий агента теряется"; fi
add "$j_pts" 1 "Журнал агента" "$([ "$j_pts" -eq 1 ] && echo "есть" || echo "нет")"

# 15a. Журналы подпроектов: у подпроекта со своим AGENTS.md должен быть AGENT-LOG.md
jp_missing=""
while IFS= read -r a; do
    d=${a%/AGENTS.md}
    case "$d" in ./templates*|./examples*|./vendor*|./doc*|./node_modules*) continue ;; esac
    [ -f "$d/AGENT-LOG.md" ] || jp_missing="$jp_missing $d"
done < <(find . -mindepth 2 -maxdepth 3 -name AGENTS.md -not -path './.git/*' 2>/dev/null)
if [ -n "$jp_missing" ]; then
    p2 "J-02|подпроекты без AGENT-LOG.md:$jp_missing — детали теряются (§2.7, D-10)"
fi

# 16. Координация агентов (REGULATION §7.6, templates/agents) ---------------
# agents/ обязателен: вторая сессия появляется внезапно (дефект 0003).
# Состав/гигиена — без влияния на балл (оценки проектов не «едут»).
ag_pts=0
if [ -d agents ] && any_file agents/STATUS; then
    ag_pts=1
    [ -f agents/coord.sh ] || p2 "AG-02|agents/: нет coord.sh (минимум §7.6)"
    [ -f agents/README.md ] || p2 "AG-02|agents/: нет README.md (минимум §7.6)"
    [ -d agents/locks ] || p2 "AG-02|agents/: нет locks/ (по-файловые лочки)"
    if [ -f agents/coord.sh ]; then
        [ -x agents/coord.sh ] || p2 "AG-02|agents/coord.sh не исполняемый (chmod +x)"
        bash -n agents/coord.sh 2>/dev/null || p2 "AG-02|agents/coord.sh не проходит bash -n"
    fi
    st=$(head -n1 agents/STATUS 2>/dev/null | awk '{print $1}')
    case "$st" in
        IDLE|WORKING|DONE|WAIT) : ;;
        *) p2 "AG-02|agents/STATUS: '$st' не из IDLE|WORKING|DONE|WAIT (§7.6)" ;;
    esac
    stale=$(find agents/locks -maxdepth 1 -name '*.lock' -mmin +1440 2>/dev/null | head -n5)
    [ -n "$stale" ] && p2 "AG-03|брошенные лочки >24ч ($(echo "$stale" | tr '\n' ' ')): coord.sh sweep --apply"
else
    p1 "AG-01|нет agents/STATUS — координация не готова ко второй сессии (§7.6)"
fi
add "$ag_pts" 1 "Координация агентов" "$([ "$ag_pts" -eq 1 ] && echo "есть" || echo "нет")"

# 17. Секреты --------------------------------------------------------------
sec_pts=0
cand=$(scan_l 'BEGIN [A-Z ]*PRIVATE KEY|sk-[A-Za-z0-9]{16,}' 2>/dev/null \
        | grep -vE '(testdata|/test/|fixtures|/examples?/|ai-rnd-check\.sh|_test\.go$|AUDIT-WAIVERS|SAST-EXCEPTIONS|\.disabled$)' | head -n20)
leaks=""
while IFS= read -r f; do
    [ -n "$f" ] || continue
    # строка-таблица, инлайн-код и шапка-комментарий — пример, а не секрет
    hit=$(grep -nE 'BEGIN [A-Z ]*PRIVATE KEY|sk-[A-Za-z0-9]{16,}' "$f" 2>/dev/null \
        | grep -vE '\||`|^[0-9]+:[[:space:]]*(//|#)' | head -n1)
    [ -n "$hit" ] && leaks="$leaks $f"
done <<< "$cand"
leaks=$(printf '%s' "$leaks" | tr -s ' ' | sed 's/^ //'); leaks=${leaks:0:300}
if [ -z "$leaks" ]; then sec_pts=1; else
    p1 "SEC-01|похоже на секреты (проверить вручную): $(echo "$leaks" | tr '\n' ' ')"
fi
add "$sec_pts" 1 "Секреты" "$([ "$sec_pts" -eq 1 ] && echo "чисто" || echo "ЕСТЬ НАХОДКИ")"

# 17a. Гейт секретов/SAST (REGULATION §6.4, §6.9, PR-19) — балл не меняется.
if [ -f go.mod ]; then
    if ! has_target sast && ! has_target sast-gate && ! has_target sast-secret; then
        p2 "SEC-02|нет цели sast/sast-gate — секреты и SAST не в гейте (§6.9, PR-19)"
    fi
fi

# 18. Версия ---------------------------------------------------------------
v_pts=0
if any_file VERSION.txt VERSION; then v_pts=1; else p2 "VER-01|нет VERSION.txt — версия может дублироваться"; fi
add "$v_pts" 1 "Версия" "$([ "$v_pts" -eq 1 ] && echo "есть" || echo "нет")"

# 19. TODO/PLAN -------------------------------------------------------------
todo_pts=0
if any_file TODO.md TODO.md; then todo_pts=1; else p1 "TODO-01|нет TODO — порядок задач не зафиксирован"; fi
plan_pts=0
if any_file PLAN.md PLAN.txt; then plan_pts=1; else p2 "PLAN-01|нет PLAN — направления/этапы не зафиксированы"; fi
add "$todo_pts" 1 "TODO" "$([ "$todo_pts" -eq 1 ] && echo "есть" || echo "нет")"
add "$plan_pts" 1 "PLAN" "$([ "$plan_pts" -eq 1 ] && echo "есть" || echo "нет")"

# 19a. Внешние модули (Go) -------------------------------------------------
# Реестр обязателен при наличии зависимостей (REGULATION §2.10).
ext_pts=0
if [ -f go.mod ]; then
    if any_file pkg/EXTERNAL.md; then ext_pts=$((ext_pts + 1));
    else
        p1 "EXT-01|нет pkg/EXTERNAL.md — реестр внешних модулей обязателен (REGULATION §2.10)"
    fi
    if has_target check-external || any_file scripts/check-external.sh; then
        ext_pts=$((ext_pts + 1))
    else
        p2 "EXT-02|нет гейта check-external (make check-external) для реестра"
    fi
    add "$ext_pts" 2 "Внешние модули (Go)" "$ext_pts/2"
fi

# 19b. Legacy-журналы (ChangeLog.ai) --------------------------------------
# После миграции (playbook E) имя агентского журнала — AGENT-LOG.md.
legacy_cl=$(find . -name 'ChangeLog.ai' -not -path './.git/*' \
    -not -path './doc/history/*' -not -path './vendor/*' 2>/dev/null | head -n 5)
if [ -n "$legacy_cl" ]; then
    p2 "J-03|ChangeLog.ai вместо AGENT-LOG.md: $(echo "$legacy_cl" | tr '\n' ' ')— миграция playbook E"
fi

# 20. Свежесть TODO/PLAN (git, >90 дней) -----------------------------------
if [ "$USE_GIT" -eq 1 ]; then
    now=$(date +%s)
    for f in TODO.md TODO.md PLAN.md PLAN.txt; do
        [ -f "$f" ] || continue
        ct=$(git log -1 --format=%ct -- "$f" 2>/dev/null || true)
        [ -n "$ct" ] || continue
        age=$(( (now - ct) / 86400 ))
        if [ "$age" -gt 90 ]; then
            p2 "STALE-01|$f не менялся $age дней (>90): обновить/DEPRECATED/архив"
        fi
    done
fi

# 20a. Git-поток (REGULATION §5.12.1) — балл не меняется.
# Формат коммита и наличие хука: дрейф дисциплины видно без разбора diff.
if [ "$USE_GIT" -eq 1 ]; then
    # Формат считается с момента появления хука commit-msg: история до
    # внедрения формата — не долг (измеряем дисциплину, а не прошлое).
    hook_ts=$(git log --diff-filter=A --format=%ct -- .githooks/commit-msg .git/hooks/commit-msg 2>/dev/null | tail -n1)
    total=0; badc=0
    while IFS= read -r ts subj; do
        [ -n "$subj" ] || continue
        [ -n "$hook_ts" ] && [ "$ts" -lt "$hook_ts" ] && continue
        total=$((total + 1))
        case "$subj" in
            Merge\ *|Revert\ \"*|fixup!*|squash!*|amend!*) continue ;;
        esac
        printf '%s' "$subj" | grep -Eq \
            '^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|release|research|merge)(\([a-z0-9._/-]+\))?!?: .+' \
            || badc=$((badc + 1))
    done < <(git log -40 --no-merges --format='%ct %s' 2>/dev/null)
    if [ "$total" -ge 10 ] && [ $((badc * 100 / total)) -ge 20 ]; then
        p2 "GIT-01|$badc из $total последних коммитов вне Conventional Commits (§5.12.1): включить commit-msg"
    fi
    hook=0
    hp=$(git config --get core.hooksPath 2>/dev/null || true)
    [ -n "$hp" ] && [ -x "$hp/commit-msg" ] && hook=1
    [ -x .githooks/commit-msg ] && hook=1
    [ -x .git/hooks/commit-msg ] && hook=1
    [ "$is_kit" -eq 1 ] && [ -x templates/githooks/commit-msg ] && hook=1
    if [ "$hook" -eq 0 ]; then
        p2 "GIT-02|нет хука commit-msg — формат коммита не проверяется (§5.12.1, make hooks)"
    fi
fi

# 21. Формат документов (REGULATION §4.10, RSCH-0001) ----------------------
# Документы — Markdown; TXT — только артефакт сборки/машинный реестр.
# Здесь ищем «документы в TXT»: SPEC/приложения/рабочие документы агента.
fmt_txt=$(find doc/SPEC doc/ai -maxdepth 2 -type f -name '*.txt' 2>/dev/null \
    | grep -vE 'README\.txt$|/index/|/rfc-notes/|INVENTORY|WAIVERS|TECH-DEBT|BASELINE|traceability|\.tsv$|\.snapshot$|DOC-|RELEASE-NOTES|VERSION' \
    | head -n 5)
if [ -n "$fmt_txt" ]; then
    p2 "FMT-01|документы в TXT: $(echo "$fmt_txt" | tr '\n' ' ')— Markdown по §4.10; миграция: playbooks/D-txt-to-md.md"
fi
# FMT-03: документы RFC-стиля обязаны оставаться TXT (REGULATION §4.10).
rfc_md=$(find . -not -path './.git/*' -not -path './doc/history/*' \
    \( -path '*/doc/ai/rfc-notes/*.md' -o -name 'rfc-*.md' -o -name 'rfc_*.md' \) \
    2>/dev/null | head -n 5)
if [ -n "$rfc_md" ]; then
    p2 "FMT-03|RFC-стиль переведён в Markdown: $(echo "$rfc_md" | tr '\n' ' ')— вернуть TXT (§4.10)"
fi
# FMT-04: машинные реестры обязаны оставаться TXT (REGULATION §4.10,
# дефект 0007): файлы, читаемые кодом (инвентари, чеки, храповики,
# статусы), не мигрируют в Markdown. Признаки — по txt2md.
if command -v python3 >/dev/null 2>&1 && [ -f tools/machine-registry-scan.py ]; then
    mr_md=$(find . -not -path './.git/*' -not -path './doc/history/*' \
        -name '*.md' -print0 2>/dev/null \
        | xargs -0 python3 tools/machine-registry-scan.py 2>/dev/null)
    if [ -n "$mr_md" ]; then
        p2 "FMT-04|машинный реестр в Markdown: $(echo "$mr_md" | tr '\n' ' ')— вернуть TXT (§4.10, дефект 0007)"
    fi
fi
# 21a. Служебные маркеры в документах (REGULATION §2, PR-16).
# Маркеры `File:`/`EOF` допустимы в исходниках, но не в тексте документов
# (ловить любые формы: // EOF:, # EOF:, ; EOF:, EOF: - в т.ч. без комментария).
markers=$(scan_l "^[[:space:]]*(//[[:space:]]*|#[[:space:]]*|;[[:space:]]*)?EOF:([[:space:]]*[\"']?[^[:space:]\"']*[\"']?)?[[:space:]]*\$" 2>/dev/null | grep -E '\.(md|txt)$' | head -n3)
[ -n "$markers" ] && p2 "DOC-02|«хвост» EOF в документах: $(echo "$markers" | tr '\n' ' ')— §2, PR-16"

if command -v python3 >/dev/null 2>&1 && [ -f tools/doc-metrics.py ]; then
    if ! python3 tools/doc-metrics.py --baseline=doc/ai/quality/DOC-WIDTH.tsv . >/dev/null 2>&1; then
        p2 "FMT-02|ширины таблиц выросли относительно doc/ai/quality/DOC-WIDTH.tsv"
    fi
fi

# 21d. План с закрытым статусом без статуса шагов (дефект 0005) — P2.
unst=""
for f in $(find doc/ai/plans -maxdepth 1 -type f -name '*.md' 2>/dev/null); do
    grep -qE '^\|[[:space:]]*Статус[[:space:]]*\|[[:space:]]*ВЫПОЛН' "$f" || continue
    grep -qE 'Статус шагов|ВЫПОЛНЕНО —|Остаток' "$f" && continue
    unst="$unst $f"
done
[ -n "$unst" ] && p2 "DOC-04|план закрыт без статуса шагов:$unst — таблица «шаг → состояние → где → коммит» (§5.13)"

# 21e. Дефект закрыт без раздела «Остаток» (дефект 0005) — P2.
unb=""
for f in $(find doc/ai/bugs -maxdepth 1 -type f -name '*.md' 2>/dev/null); do
    grep -qE '^\|[[:space:]]*Статус[[:space:]]*\|[^|]*(ИСПРАВЛЕН|ЗАКРЫТ)' "$f" || continue
    grep -qE 'Остаток' "$f" && continue
    unb="$unb $f"
done
[ -n "$unb" ] && p2 "DOC-05|дефект закрыт без раздела «Остаток»:$unb (§5.6 п.10)"

# 21c. Отчёт с предложениями без статуса (дефект 0004, §5.13) — P2.
# Отчёт аудита/исследование обязан содержать статус своих предложений в
# том же документе; иначе «сделано/нет» ищут в журнале и теряют.
unscoped=""
for f in $(find doc/ai/research pilot doc/ai/audit -maxdepth 2 -type f -name '*.md' 2>/dev/null); do
    grep -qE '^##+ +((Предложения)|(6a\. Статус)|(План и предложения))' "$f" || continue
    grep -qE 'ВЫПОЛНЕНО|ОТКЛОНЕНО|ОТЛОЖЕНО|Статус предложений' "$f" && continue
    unscoped="$unscoped $f"
done
[ -n "$unscoped" ] && p2 "DOC-03|отчёт с предложениями без статуса исполнения:$unscoped — статус в том же документе (§5.13)"

# 21f. Наблюдаемость в SPEC (REGULATION §6.10a, REQ-OBS-*) — P2.
# Продукт с runtime (cmd/ или служба) обязан описать наблюдаемость.
if [ -n "$SPEC" ] && [ -d cmd ]; then
    if ! grep -qiE 'наблюдаем|observab|health|readiness|REQ-OBS' "$SPEC"; then
        p2 "OBS-01|в SPEC нет требований наблюдаемости (health/метрики/логи/SLO) — §6.10a, REQ-OBS-*"
    fi
fi

# 21b. Обезличивание (REQ-SELF-015, Open Source) — балл не меняется.
# Внутренние адреса, абсолютные домашние пути и не-GitHub GitLab-хосты
# в документах и артефактах: пример должен быть заглушкой.
anon=$(scan_l '(/home/[a-z0-9_-]+/|https?://gitlab\.|\b10\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\b|\b192\.168\.[0-9]{1,3}\.[0-9]{1,3}\b|\bfd00:[0-9a-f]{2,4}:)' 2>/dev/null \
    | grep -E '\.(md|txt|tsv|sh|py)$' | head -n3)
[ -n "$anon" ] && p2 "ANON-01|внутренние адреса/абсолютные пути в документах: $(echo "$anon" | tr '\n' ' ')— заменить заглушками (REQ-SELF-015)"

# 21g. Терминология: запрещённые синонимы (P-18, §13.F.2) — P2.
# Нормативные документы используют один термин; синоним — дефект
# документации, а не стиль. Список берётся из §13.F.2 REGULATION.md.
if command -v python3 >/dev/null 2>&1 && [ -f REGULATION.md ]; then
    bad_terms=$(python3 "$SELF_DIR/check-terms.py" "$ROOT" 2>/dev/null | head -n4)
    [ -n "$bad_terms" ] && p2 "TERM-01|синоним вместо принятого термина: $(echo "$bad_terms" | tr '\n' ';')(§13.F.2, P-18)"
fi

# 21h. Владельцы зон — роли, а не люди (§2.9) — P2.
# Личная учётка в CODEOWNERS устаревает при кадровом изменении;
# владелец зоны объявляется ролью/группой, состав — вне репозитория.
OWNERS_FILE=""
for c in CODEOWNERS .gitlab/CODEOWNERS .github/CODEOWNERS docs/CODEOWNERS; do
    [ -f "$c" ] && { OWNERS_FILE=$c; break; }
done
if [ -n "$OWNERS_FILE" ]; then
    personal=$(grep -vE '^[[:space:]]*(#|$)' "$OWNERS_FILE" 2>/dev/null \
        | sed 's/#.*//' | grep -oE '@[A-Za-z0-9_./-]+' | grep -v '/' \
        | sort -u | head -n3 | tr '\n' ' ')
    [ -n "$personal" ] && p2 "OWN-01|$OWNERS_FILE: личные учётки вместо ролей/групп: $personal — «роль → люди» вне репозитория (§2.9)"
fi

# 21k. Классы знания: инварианты, ловушки, журнал замеров (§5.6, §5.2,
# PR-53..55) — P2; проверяются только существующие файлы, старые записи
# не переписываются.
if [ -f doc/ai/quality/CODE-INVARIANTS.md ]; then
    miss=""
    for k in "Правило" "Куплено" "Граница" "Регресс"; do
        grep -q "$k" doc/ai/quality/CODE-INVARIANTS.md || miss="$miss $k"
    done
    [ -n "$miss" ] && p2 "INV-01|CODE-INVARIANTS: нет полей$miss — шаблон templates/CODE-INVARIANTS.md"
fi
if [ -f doc/ai/quality/PITFALLS.md ]; then
    miss=""
    for k in "Симптом" "Как поймать" "Правильный замер" "Регресс"; do
        grep -q "$k" doc/ai/quality/PITFALLS.md || miss="$miss $k"
    done
    [ -n "$miss" ] && p2 "PIT-01|PITFALLS: нет полей$miss — шаблон templates/pitfall.md"
fi
if [ -f doc/ai/load/BENCH-LOG.md ]; then
    miss=""
    for k in "Статус" "Профиль" "Результат" "Репро"; do
        grep -q "$k" doc/ai/load/BENCH-LOG.md || miss="$miss $k"
    done
    [ -n "$miss" ] && p2 "BENCH-01|BENCH-LOG: нет полей$miss — шаблон templates/bench-log.md"
fi

# 21l. Приёмка на живом контуре: штамп артефакта, чистота, точка
# раскатки (PR-58) — P2 для файлов приёмки.
acc_bad=""
for f in $(find doc/ai/qa -maxdepth 1 -type f -name '*acceptance*.md' 2>/dev/null); do
    for k in "Штамп артефакта" "Чистота контура" "Точка раскатки"; do
        grep -q "$k" "$f" || { acc_bad="$acc_bad $f"; break; }
    done
done
[ -n "$acc_bad" ] && p2 "ACC-01|приёмка без штампа/чистоты/точки раскатки:$acc_bad — templates/acceptance.md"

# 21m. Запрет HANDOFF о состоянии (PR-59) — P2, кроме agents/ и templates.
hand_bad=$(find . -not -path './.git/*' -not -path './doc/history/*'     -not -path './agents/*' -not -path './templates/*'     -name 'HANDOFF-*.md' 2>/dev/null | head -n3 | tr '\n' ' ')
[ -n "$hand_bad" ] && p2 "HAND-01|HANDOFF о состоянии проекта:$hand_bad — вход сессии в постоянном плане (§5.10)"

# 21n. Уведомление потребителей при изменении внешнего контракта
# (PR-62) — P2 для активных пакетов изменения SPEC.
cons_bad=""
for f in $(find doc/ai/changes -mindepth 2 -maxdepth 2 -name 'proposal.md'         -not -path '*/archive/*' 2>/dev/null); do
    if grep -qiE 'внешн[а-я]+ (API|контракт|протокол|SDK|формат)|меняется (API|контракт|протокол|SDK|формат)' "$f"        && ! grep -qiE 'потребител|уведом|записк|notice' "$f"; then
        cons_bad="$cons_bad $f"
    fi
done
[ -n "$cons_bad" ] && p2 "CONS-01|внешний контракт без списка потребителей/записки:$cons_bad — templates/notice.md"

# 21i. Гигиена списка работ (§5.14a) — P2.
if [ -f TODO.md ]; then
    todo_open=$(grep -cE '^\[ \] ' TODO.md || true)
    [ "$todo_open" -gt 6 ] && p2 "TODO-01|в TODO $todo_open открытых пунктов (> 6) — список стал хранилищем (§5.14a)"
fi

# 21j. Протокол агентов: грязное дерево при STATUS=IDLE (§7.6) — P2.
if [ "$USE_GIT" -eq 1 ] && [ -f agents/STATUS ]; then
    if [ "$(head -n1 agents/STATUS 2>/dev/null | tr -d '[:space:]')" = "IDLE" ] \
        && [ -n "$(git status --porcelain 2>/dev/null | head -n1)" ]; then
        p2 "GIT-03|agents/STATUS=IDLE, но дерево грязное — протокол не ведётся (§7.6)"
    fi
fi

# --- вывод -----------------------------------------------------------------
pct=$(( MAX > 0 ? SCORE * 100 / MAX : 0 ))
if   [ "$pct" -ge 85 ]; then LVL=5
elif [ "$pct" -ge 70 ]; then LVL=4
elif [ "$pct" -ge 50 ]; then LVL=3
elif [ "$pct" -ge 30 ]; then LVL=2
elif [ "$pct" -ge 15 ]; then LVL=1
else LVL=0; fi

# Потолок уровня по ключевым артефактам: оценка не должна обгонять реальность.
CAP=""
if [ ${#P0[@]} -gt 0 ] || [ -z "$SPEC" ] || [ ! -f AGENTS.md ]; then
    [ "$LVL" -gt 1 ] && CAP="нет SPEC/AGENTS или есть P0"
    [ "$LVL" -gt 1 ] && LVL=1
fi
if [ "$tr_pts" -eq 0 ] && [ "$LVL" -gt 2 ]; then CAP="нет трассировки spec:/origin:"; LVL=2; fi
if [ "$gate_pts" -eq 0 ] && [ "$LVL" -gt 2 ]; then CAP="нет гейтов check/gates"; LVL=2; fi
if [ ${#P1[@]} -gt 0 ] && [ "$LVL" -gt 4 ]; then CAP="есть P1-находки"; LVL=4; fi
case "$LVL" in
    5) level="L5 (measured)";;
    4) level="L4 (gated)";;
    3) level="L3 (spec-anchored)";;
    2) level="L2 (spec-first)";;
    1) level="L1 (documented)";;
    *) level="L0 (ad-hoc)";;
esac
[ -n "$CAP" ] && level="$level; уровень ограничен: $CAP"

# --- дельта, учтённость и отчёт (--report/--baseline) ---------------------
find_codes() { for x in "${P0[@]}" "${P1[@]}" "${P2[@]}"; do printf '%s\n' "${x%%:*}"; done | sort -u; }
FIND_CODES=$(find_codes)
PREV_CODES=""
if [ -n "$BASELINE" ] && [ -f "$BASELINE" ]; then
    PREV_CODES=$(grep -oE '\b[A-Z]{2,8}-[0-9]{1,2}\b' "$BASELINE" 2>/dev/null | sort -u)
fi
is_new() { # code -> NEW|UNCHANGED|-
    [ -z "$PREV_CODES" ] && { echo "-"; return; }
    printf '%s\n' "$PREV_CODES" | grep -qx "$1" && echo "UNCHANGED" || echo "NEW"
}
tracked_by() { # code -> файл:строка | «не учтено»
    local f
    f=$(grep -rlE "\\b$1\\b" TODO.md PLAN.md doc/ai/debt doc/ai/bugs \
            doc/ai/plans doc/ai/audit 2>/dev/null | head -n1)
    if [ -n "$f" ]; then printf '%s' "$f"; else printf 'не учтено'; fi
}


write_report() { # файл
    local out=$1
    {
        echo "# Отчёт проверки: $ROOT"
        echo
        echo "| Поле | Значение |"
        echo "|---|---|"
        echo "| Дата | $(date +%F) |"
        echo "| Оценка | $SCORE/$MAX ($pct%) — $level |"
        echo "| Команда | ai-rnd-check.sh $([ -n "$BASELINE" ] && echo "--baseline $BASELINE ")${ROOT} |"
        echo "| Находок | P0=${#P0[@]}, P1=${#P1[@]}, P2=${#P2[@]}, освобождено=${#WAIVED[@]} |"
        echo "| Шкала | P0 — блокирует, P1 — важно, P2 — улучшение (§1, P-09) |"
        echo
        echo "## Статус проверок"
        echo
        echo "| Статус | Что |"
        echo "|---|---|"
        if [ ${#P0[@]} -gt 0 ] || [ ${#P1[@]} -gt 0 ]; then
            echo "| FAILED | есть находки P0/P1 — см. таблицу ниже |"
        else
            echo "| PASSED | находок P0/P1 нет |"
        fi
        if [ ${#BLOCKED[@]} -gt 0 ]; then
            for b in "${BLOCKED[@]}"; do echo "| BLOCKED | $b |"; done
        else
            echo "| PASSED | все проверки выполнены |"
        fi
        echo
        echo "## Находки"
        echo
        echo "| P | Код | Находка | Учтено | Дельта |"
        echo "|---|---|---|---|---|"
        for lvl in P0 P1 P2; do
            eval "arr=(\"\${${lvl}[@]}\")"
            for x in "${arr[@]}"; do
                local code=${x%%:*} text=${x#*:}
                echo "| $lvl | $code | ${text# } | $(tracked_by "$code") | $(is_new "$code") |"
            done
        done
        if [ -z "$FIND_CODES" ]; then echo "| — | — | находок нет | — | — |"; fi
        echo
        echo "## Не проверено (BLOCKED)"
        echo
        if [ ${#BLOCKED[@]} -eq 0 ]; then echo "Нет: все проверки выполнены в этом окружении."
        else for b in "${BLOCKED[@]}"; do echo "- $b"; done; fi
        echo
        echo "## Освобождено (waiver)"
        echo
        if [ ${#WAIVED[@]} -eq 0 ]; then echo "Нет."; else for x in "${WAIVED[@]}"; do echo "- $x"; done; fi
        echo
        echo "## Следующий шаг"
        echo
        echo "Закрыть P0/P1 (P0 — до любых новых задач), затем BLOCKED;"
        echo "находки с «не учтено» завести как \`TD-\`/\`AR-\` (\`REGULATION\` §5.7)."
    } > "$out"
    echo "report: $out" >&2
}

if [ -n "$REPORT" ]; then write_report "$REPORT"; fi

if [ "$JSON" -eq 1 ]; then
    esc() { printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g'; }
    printf '{"path":"%s","score":%d,"max":%d,"percent":%d,"level":"%s",' \
        "$(esc "$ROOT")" "$SCORE" "$MAX" "$pct" "$level"
    printf '"p0":['
    for i in "${!P0[@]}"; do [ "$i" -gt 0 ] && printf ','; printf '"%s"' "$(esc "${P0[$i]}")"; done
    printf '],"p1":['
    for i in "${!P1[@]}"; do [ "$i" -gt 0 ] && printf ','; printf '"%s"' "$(esc "${P1[$i]}")"; done
    printf '],"p2":['
    for i in "${!P2[@]}"; do [ "$i" -gt 0 ] && printf ','; printf '"%s"' "$(esc "${P2[$i]}")"; done
    printf '],"blocked":['
    for i in "${!BLOCKED[@]}"; do [ "$i" -gt 0 ] && printf ','; printf '"%s"' "$(esc "${BLOCKED[$i]}")"; done
    printf '],"waived":['
    for i in "${!WAIVED[@]}"; do [ "$i" -gt 0 ] && printf ','; printf '"%s"' "$(esc "${WAIVED[$i]}")"; done
    printf ']}\n'
else
    if [ "$QUIET" -eq 0 ]; then
        echo "ai-rnd-check: $ROOT"
        echo "Оценка: $SCORE/$MAX ($pct%) — $level"
        echo
        printf '%-8s %-28s %s\n' "БАЛЛ" "ИЗМЕРЕНИЕ" "ДЕТАЛИ"
        printf '%-8s %-28s %s\n' "-----" "----------" "-------"
        for row in "${DETAIL[@]}"; do
            IFS='|' read -r sc name det <<< "$row"
            printf '%-8s %-28s %s\n' "$sc" "$name" "$det"
        done
        echo
    fi
    if [ ${#P0[@]} -gt 0 ]; then
        echo "P0 (критично, блокирует внедрение):"
        for x in "${P0[@]}"; do echo "  - $x"; done
    fi
    if [ ${#P1[@]} -gt 0 ]; then
        echo "P1 (важно, без этого схема не живёт):"
        for x in "${P1[@]}"; do echo "  - $x"; done
    fi
    if [ ${#P2[@]} -gt 0 ]; then
        echo "P2 (улучшения):"
        for x in "${P2[@]}"; do echo "  - $x"; done
    fi
    if [ ${#WAIVED[@]} -gt 0 ]; then
        echo "Освобождено (AUDIT-WAIVERS.txt):"
        for x in "${WAIVED[@]}"; do echo "  - $x"; done
    fi
    if [ "$QUIET" -eq 0 ]; then
        echo
        echo "Дальше:"
        if [ ${#P0[@]} -gt 0 ]; then
            echo "  playbooks/A-legacy-to-ai.md — этапы A0–A3 (каркас и SPEC)."
        elif [ "$pct" -lt 70 ]; then
            echo "  playbooks/B-improve-existing.md — оценка зрелости и roadmap 30/90/180."
        else
            echo "  playbooks/B-improve-existing.md §B5–B6 — зрелость и анти-дрейф."
        fi
        echo "  REGULATION.md §2–§7; шаблоны: ai-rnd/templates/."
    fi
fi

if [ ${#P0[@]} -gt 0 ]; then exit 1; fi
if [ "$STRICT" -eq 1 ] && [ ${#P1[@]} -gt 0 ]; then exit 1; fi
exit 0
