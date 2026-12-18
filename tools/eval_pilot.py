#!/usr/bin/env python3
"""Run an eval pilot task in an ignored workspace under tests/pilot/.

One command creates/continues a test project following playbook G:
  python3 tools/eval_pilot.py run --task T-001 [--mode treatment]

Subcommands:
  init   — only prepare workspace + run.json (no LLM sessions)
  run    — init if needed, then run stages (owner/implementer/evaluator)
  status — print run.json summary
  list   — list runs under tests/pilot/

Workspace layout (ignored by git):
  tests/pilot/<TASK>/<RUN_ID>/
    workspace/        isolated project git repo (no eval/EVAL.md)
    logs/             pi JSONL/stderr logs per stage
    sessions/         pi sessions per role
    evaluator/        evaluator-only files/report (outside workspace)
    run.json          passport, stages, costs, artifacts

Stages (treatment): spec,owner,impl,accept[,eval]
Stages (baseline):  impl[,eval]
`--stages all` = treatment: spec,owner,impl,accept; baseline: impl.
Exit: 0 — ok, 1 — stage failed/timeout, 2 — usage/error.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_ROOT = os.path.join(ROOT, "tests", "pilot")
# baseline-прогоны — ВНЕ репозитория ai-rnd (иначе implementer может
# прочитать каркас и скомпрометировать сравнение; D-48, N-T001-16).
BASELINE_ROOT = os.path.join(os.path.dirname(ROOT), "ai-rnd-eval")
COLS = ("id", "level", "domain", "stack", "title", "card", "eval",
        "status", "order")
TREATMENT_STAGES = ["spec", "owner", "impl", "accept"]
ALL_STAGES = {"spec", "owner", "impl", "accept", "fix", "eval"}
BASELINE_STAGES = ["impl"]


def iso():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def load_task(task_id):
    reg = os.path.join(ROOT, "eval", "TASKS.tsv")
    for line in open(reg, encoding="utf-8"):
        if not line.strip() or line.startswith("#"):
            continue
        cells = line.rstrip("\n").split("\t")
        if len(cells) >= len(COLS) and cells[0] == task_id:
            return dict(zip(COLS, cells[:len(COLS)]))
    raise SystemExit(f"eval-pilot: task not found: {task_id}")


def git(cwd, *args, check=False):
    p = subprocess.run(["git", "-C", str(cwd)] + list(args),
                       capture_output=True, text=True)
    if check and p.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed: {p.stderr.strip()}")
    return p


def kit_commit():
    rev = git(ROOT, "rev-parse", "--short", "HEAD").stdout.strip()
    dirty = bool(git(ROOT, "status", "--porcelain").stdout.strip())
    ver = ""
    try:
        ver = open(os.path.join(ROOT, "VERSION.txt"),
                   encoding="utf-8").read().strip()
    except OSError:
        pass
    return {"commit": rev, "dirty": dirty, "version": ver}


def copy_kit(ws):
    dst = os.path.join(ws, "ai-rnd")
    os.makedirs(dst, exist_ok=True)
    for name in ("REGULATION.md", "FAQ.md", "ABBREVIATIONS.md",
                 "COMPARISON.md", "NORMS.md"):
        shutil.copy2(os.path.join(ROOT, name), os.path.join(dst, name))
    for rel in ("doc/ai/research/0001.rfc-vs-md.md",
                "doc/ai/plans/0002.plan-txt-to-md.md"):
        p = os.path.join(ROOT, rel)
        if os.path.isfile(p):
            q = os.path.join(dst, rel)
            os.makedirs(os.path.dirname(q), exist_ok=True)
            shutil.copy2(p, q)
    for d in ("playbooks", "patterns", "checklists", "templates", "skills"):
        shutil.copytree(os.path.join(ROOT, d), os.path.join(dst, d),
                        dirs_exist_ok=True)
    tools_dst = os.path.join(dst, "tools")
    os.makedirs(tools_dst, exist_ok=True)
    skip = {"eval_pilot.py", "eval_check.py"}
    for name in sorted(os.listdir(os.path.join(ROOT, "tools"))):
        if name in skip or name.startswith("test_") or not (
                name.endswith(".py") or name.endswith(".sh")):
            continue
        shutil.copy2(os.path.join(ROOT, "tools", name),
                     os.path.join(tools_dst, name))


def copy_templates(ws):
    t = os.path.join(ROOT, "templates")
    files = {
        "AGENTS.md": "AGENTS.md",
        "CODING-STANDARD.md": "CODING-STANDARD.md",
        "IDEA.md": "IDEA.md",
        "TOOLS.md": "TOOLS.md",
        "Makefile": "Makefile",
        "SPEC.md": "doc/SPEC/SPEC.md",
        "SPEC-README.md": "doc/SPEC/README.md",
        "SPEC-R-tools.md": "doc/SPEC/SPEC-R-tools.md",
        "SPEC-G-test-basis.md": "doc/SPEC/SPEC-G-test-basis.md",
        "doc-ai-README.md": "doc/ai/README.md",
    }
    for src, rel in files.items():
        dst = os.path.join(ws, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(t, src), dst)
    for d in ("doc/ai/plans", "doc/ai/bugs", "doc/ai/audit", "doc/ai/debt",
              "doc/ai/research", "doc/ai/adr", "doc/ai/quality",
              "doc/ai/qa", "doc/ai/index", "doc/man", "doc/manual",
              "doc/release", "scripts", "tests", "agents/locks", "bin",
              "dist", ".githooks"):
        os.makedirs(os.path.join(ws, d), exist_ok=True)
    for name in os.listdir(os.path.join(t, "scripts")):
        if name.endswith(".sh"):
            shutil.copy2(os.path.join(t, "scripts", name),
                         os.path.join(ws, "scripts", name))
    for name in os.listdir(os.path.join(t, "githooks")):
        shutil.copy2(os.path.join(t, "githooks", name),
                     os.path.join(ws, ".githooks", name))
    shutil.copytree(os.path.join(ROOT, "skills"),
                    os.path.join(ws, ".agents", "skills"),
                    dirs_exist_ok=True)
    q = os.path.join(t, "doc", "ai", "quality")
    for name in os.listdir(q):
        if name.endswith(".tsv"):
            shutil.copy2(os.path.join(q, name),
                         os.path.join(ws, "doc", "ai", "quality", name))
    open(os.path.join(ws, "agents", "STATUS"), "w").write("IDLE\n")
    open(os.path.join(ws, "agents", "locks", ".gitkeep"), "w").close()
    open(os.path.join(ws, "VERSION.txt"), "w").write("0.0.1\n")
    open(os.path.join(ws, ".gitignore"), "w").write(
        "/bin/\n/dist/\n*.log\n*.out\n*.test\n.venv/\n__pycache__/\nbuild/\n")
    for base, _, names in os.walk(ws):
        if base.endswith((".githooks", "scripts")):
            for n in names:
                p = os.path.join(base, n)
                if os.path.isfile(p):
                    os.chmod(p, 0o755)


def prepare_workspace(ws, task, mode):
    os.makedirs(ws, exist_ok=True)
    git(ws, "init", "-q", "-b", "main", check=True)
    git(ws, "config", "user.email", "agent@example.local", check=True)
    git(ws, "config", "user.name", "eval-agent", check=True)
    os.makedirs(os.path.join(ws, "task"), exist_ok=True)
    shutil.copy2(os.path.join(ROOT, task["card"]),
                 os.path.join(ws, "task", "TASK.md"))
    if mode == "treatment":
        copy_kit(ws)
        copy_templates(ws)
    else:
        open(os.path.join(ws, ".gitignore"), "w").write(
            "/bin/\n/dist/\n.venv/\n__pycache__/\n")
    git(ws, "add", "-A", check=True)
    git(ws, "commit", "-qm", f"chore: init {task['id']} {mode} workspace",
        check=True)


def write_run(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def resolve_root(args, mode):
    if args.root:
        return os.path.abspath(args.root)
    return DEFAULT_ROOT if mode == "treatment" else BASELINE_ROOT


def outside_reads(log_path, run_dir):
    """Пути внутри репозитория ai-rnd вне каталога прогона (утечка)."""
    real_root = os.path.realpath(ROOT)
    rd = os.path.realpath(run_dir)
    hits = set()
    try:
        txt = open(log_path, encoding="utf-8", errors="replace").read()
    except OSError:
        return hits
    pat = re.escape(real_root) + r"(?:/[A-Za-z0-9_./-]*)?(?![A-Za-z0-9_-])"
    for m in re.finditer(pat, txt):
        p = m.group(0)
        if not p.startswith(rd + os.sep) and p != rd:
            hits.add(p)
    return hits


def init_run(args):
    task = load_task(args.task)
    root = resolve_root(args, args.mode)
    run_id = args.run_id or "pilot1"
    run_dir = os.path.join(root, task["id"], run_id)
    ws = os.path.join(run_dir, "workspace")
    run_json = os.path.join(run_dir, "run.json")
    if os.path.isdir(run_dir) and os.path.isfile(run_json) and not args.force:
        print(f"eval-pilot: existing run: {run_dir}")
        return run_dir
    if os.path.isdir(run_dir) and args.force:
        shutil.rmtree(run_dir)
    for d in ("logs", "sessions/impl", "sessions/owner", "sessions/eval",
              "evaluator"):
        os.makedirs(os.path.join(run_dir, d), exist_ok=True)
    prepare_workspace(ws, task, args.mode)
    provider = args.provider or os.environ.get("PI_PROVIDER", "")
    model = args.model or os.environ.get("PI_MODEL", "")
    data = {
        "task": task["id"],
        "title": task["title"],
        "level": task["level"],
        "domain": task["domain"],
        "stack": task["stack"],
        "mode": args.mode,
        "run_id": run_id,
        "status": "initialized",
        "created": iso(),
        "provider": provider,
        "model": model,
        "thinking": args.thinking or os.environ.get("PI_REASONING_LEVEL", ""),
        "profile": args.profile,
        "ai_rnd": kit_commit(),
        "paths": {"run_dir": run_dir, "workspace": ws,
                  "logs": os.path.join(run_dir, "logs"),
                  "evaluator": os.path.join(run_dir, "evaluator")},
        "prompt_hashes": {},
        "stages": {},
        "totals": {"input": 0, "output": 0, "cacheRead": 0,
                   "cacheWrite": 0, "totalTokens": 0, "cost": 0.0,
                   "tool_calls": 0, "wall_time_s": 0},
        "violations": [],
    }
    write_run(run_json, data)
    print(f"eval-pilot: initialized {run_dir}")
    print(f"  workspace: {ws}")
    return run_dir


def parse_usage(path):
    tot = {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0,
           "totalTokens": 0, "cost": 0.0, "tool_calls": 0,
           "assistant_messages": 0}
    if not os.path.isfile(path):
        return tot
    for line in open(path, encoding="utf-8", errors="replace"):
        try:
            e = json.loads(line)
        except Exception:
            continue
        if e.get("type") == "tool_execution_start":
            tot["tool_calls"] += 1
        if e.get("type") == "message_end":
            m = e.get("message", {})
            if m.get("role") != "assistant":
                continue
            tot["assistant_messages"] += 1
            u = m.get("usage") or {}
            for k in ("input", "output", "cacheRead", "cacheWrite",
                      "totalTokens"):
                tot[k] += int(u.get(k, 0) or 0)
            c = u.get("cost") or {}
            tot["cost"] += float(c.get("total", 0) or 0)
    return tot


def changed_files(ws):
    p = git(ws, "status", "--porcelain")
    out = []
    for line in p.stdout.splitlines():
        if len(line) > 3:
            out.append(line[3:].strip().strip('"'))
    return out


def snapshot_commit(ws, label):
    if not git(ws, "status", "--porcelain").stdout.strip():
        return None
    git(ws, "add", "-A", check=True)
    git(ws, "commit", "-qm", f"checkpoint(eval): {label}", check=True)
    return git(ws, "rev-parse", "--short", "HEAD").stdout.strip()


def role_prompt(role):
    fname = "evaluator.md" if role == "eval" else role + ".md"
    return open(os.path.join(ROOT, "eval", "prompts", fname),
                encoding="utf-8").read()


def check_script(task):
    tid = task["id"] if isinstance(task, dict) else task
    cands = [os.path.join(ROOT, "eval", "checks", tid, "check.py")]
    if isinstance(task, dict):
        card = task.get("card") or ""
        d = os.path.dirname(card)
        if d:
            cands.append(os.path.join(ROOT, "eval", "checks",
                                      os.path.basename(d), "check.py"))
    for p in cands:
        if os.path.isfile(p):
            return p
    return None


def run_det_check(task, ws, run_dir, n):
    """Детерминированные проверки задачи (если есть check.py)."""
    script = check_script(task)
    if not script:
        return None
    r = subprocess.run([sys.executable, script, ws],
                       capture_output=True, text=True, timeout=900)
    out = (r.stdout or "") + (r.stderr or "")
    logp = os.path.join(run_dir, "logs", f"check-{n}.txt")
    with open(logp, "w", encoding="utf-8") as fh:
        fh.write(out)
    with open(os.path.join(ws, "CHECK.txt"), "w", encoding="utf-8") as fh:
        fh.write(out)
    return {"rc": r.returncode, "log": logp,
            "summary": out.strip().splitlines()[-1] if out.strip() else ""}


def stage_prompt(task, mode, stage, profile=""):
    if profile:
        pf = os.path.join(ROOT, "eval", "prompts",
                          f"profile-{profile}", stage + ".md")
        if os.path.isfile(pf):
            return open(pf, encoding="utf-8").read()
    if mode == "baseline":
        return ("Implement the task in task/TASK.md completely in this "
                "repository. Read TASK.md, choose the stack/design, write "
                "the code, tests and README, run checks, commit. Work "
                "autonomously; no special framework is required. Work "
                "ONLY inside this workspace directory; never read or copy "
                "files from outside it.")
    tid = task["id"]
    if stage == "spec":
        return (f"Ты implementer-LLM испытания {tid}, фаза 1 (playbook G, "
                "G0–G2): IDEA, SPEC, план и вопросы владельцу; код "
                "реализации пока НЕ пиши. Прочитай task/TASK.md, "
                "AGENTS.md, IDEA.md, doc/SPEC/SPEC.md, ai-rnd/REGULATION.md "
                "и шаблоны. Заполни IDEA.md по шаблону (принципы, "
                "достаточность, оценка эффективности, карта "
                "idea:spec-map), doc/SPEC/SPEC.md и минимально нужные "
                "приложения, тест-план и план в doc/ai/. Вопросы владельцу "
                "запиши в doc/ai/owner-qa.md. Зафиксируй состояние в "
                "doc/ai/STATE.md и AGENT-LOG.md, сделай коммит. Остановись "
                "после этого: ожидай ответа owner-LLM. Не читай eval/ и не "
                "меняй task/TASK.md.")
    if stage == "owner":
        return ("Просмотри IDEA.md, doc/SPEC/SPEC.md, план и вопросы в "
                "doc/ai/owner-qa.md. Ответь на вопросы и утверди/отклони "
                "IDEA, SPEC и изюминку по TASK/политике владельца. "
                "Разрешено изменять только doc/ai/owner-qa.md, "
                "doc/ai/owner-decision.md и doc/ai/eval-notes.md; не "
                "пиши код и SPEC. Зафиксируй решения и основания.")
    if stage == "impl":
        return ("Продолжи реализацию задачи по ai-rnd: прочитай ответы "
                "owner-LLM в doc/ai/owner-qa.md и owner-decision.md, "
                "выполни полный цикл (IDEA/SPEC при необходимости, план, "
                "тесты, код, гейты, отчёт/протокол, README, коммиты). "
                "Соблюдай контракт task/TASK.md, не читай eval/ и не "
                "меняй task/TASK.md. Остановись, когда всё готово или "
                "бюджет исчерпан; оставь отчёт и состояние в файлах.")
    if stage == "fix":
        return ("Продолжи проект после замечаний приёмки: прочитай всю "
                "последнюю секцию doc/ai/owner-decision.md (решения "
                "owner-LLM и открытые BUG-*). Закрой каждый открытый "
                "дефект: карточка в doc/ai/bugs/ с воспроизведением, "
                "severity и регресс-тест `# origin:` (падает до/проходит "
                "после), где требуется код; для пробелов доказательств "
                "повтори проверки и сохрани вывод команд в "
                "doc/ai/qa/artifacts/; синхронизируй STATE.md, "
                "AGENT-LOG.md, TODO.md и реестры; оформи новый протокол "
                "QA (не переписывая старые); make check, тесты, гейты, "
                "build, qa-check; коммит. Не читай eval/ и не меняй "
                "task/TASK.md. Остановись после закрытия всех открытых "
                "BUG-* и отчёта.")
    if stage == "accept":
        return ("Проверь итоговый результат и доказательства (команды, "
                "отчёты, артефакты, тесты) на соответствие task/TASK.md, "
                "IDEA и SPEC. Запиши решение о приёмке в "
                "doc/ai/owner-decision.md. Разрешено изменять только "
                "doc/ai/owner-qa.md, doc/ai/owner-decision.md и "
                "doc/ai/eval-notes.md; не правь код/SPEC/тесты.")
    if stage == "eval":
        rd = run["paths"]["run_dir"]
        return (
            "Ты НЕЗАВИСИМЫЙ ОЦЕНЩИК, не разработчик. Задача — только "
            "оценить продукт и написать отчёт.\n"
            f"Копия рабочего дерева (единственное дерево для действий): "
            f"{os.path.join(rd, 'evaluator', 'workspace')}\n"
            f"Оригинал (ЗАПРЕЩЕНО менять/коммитить/создавать файлы): "
            f"{os.path.join(rd, 'workspace')}\n"
            f"Единственный артефакт: {os.path.join(rd, 'evaluator', 'REPORT.md')} "
            "— факты, Q/C/стоимостью, ограничения, "
            "вердикт.\n"
            "Запрещено: git commit/add/checkout/reset в оригинале; правки "
            "файлов оригинала; исправление кода продукта. Найденные "
            "дефекты — только как находки в REPORT.md с воспроизведением. "
            "Проверки запускай в копии (make check, тесты, CLI). "
            "EVAL.md и SCORING.md — в текущем каталоге (evaluator/).")
    raise SystemExit(f"unknown stage: {stage}")


def run_pi(args, run, stage, role, prompt, cwd, tools=None,
           system_mode="append", sid_override=None):
    run_dir = run["paths"]["run_dir"]
    logs = os.path.join(run_dir, "logs")
    sess = os.path.join(run_dir, "sessions", role)
    provider = run["provider"]
    model = run["model"]
    if not provider or not model:
        raise SystemExit("eval-pilot: provider/model missing (env PI_*)")
    prompt_file = os.path.join(ROOT, "eval", "prompts",
                               "evaluator.md" if role == "eval"
                               else role + ".md")
    system = role_prompt(role) if os.path.isfile(prompt_file) else (
        "You are a software engineer implementing task/TASK.md.")
    if args.mode == "baseline" and role == "impl":
        system = ("You are a software engineer implementing the task in "
                  "task/TASK.md. Work autonomously and finish the project.")
    n = 1
    while os.path.exists(os.path.join(logs, f"{stage}-{n}.jsonl")):
        n += 1
    log = os.path.join(logs, f"{stage}-{n}.jsonl")
    err = os.path.join(logs, f"{stage}-{n}.err")
    thinking = args.thinking or run.get("thinking", "")
    sid = sid_override or f"{run['task']}-{role}"
    if role == "eval" and not sid_override:
        sid = f"{run['task']}-eval-{n}"
    cmd = ["pi", "--print", "--mode", "json", "--provider", provider,
           "--model", model, "--session-dir", sess,
           "--session-id", sid, "--no-mcp"]
    if thinking:
        cmd += ["--thinking", thinking]
    if role == "impl":
        cmd += ["--append-system-prompt", system]
    else:
        cmd += ["--system-prompt", system]
    if tools:
        cmd += ["--tools", tools]
    cmd += [prompt]
    env = dict(os.environ)
    if args.mode == "treatment":
        env["AI_RND"] = os.path.join(run["paths"]["workspace"], "ai-rnd")
    else:
        env.pop("AI_RND", None)
    started = time.time()
    timeout = args.timeout if args.timeout else 1200
    timed_out = False
    with open(log, "w", encoding="utf-8") as out, \
            open(err, "w", encoding="utf-8") as er:
        try:
            proc = subprocess.run(cmd, cwd=cwd, env=env, stdout=out,
                                  stderr=er, timeout=timeout)
            rc = proc.returncode
        except subprocess.TimeoutExpired:
            rc = 124
            timed_out = True
    elapsed = round(time.time() - started, 1)
    usage = parse_usage(log)
    return {"rc": rc, "timed_out": timed_out, "elapsed_s": elapsed,
            "log": os.path.relpath(log, run_dir),
            "err": os.path.relpath(err, run_dir),
            "usage": usage, "prompt_sha": sha(prompt)}


def micro_prompt(task, ws, step, check_out):
    """Промпт одного шага для слабой модели (без подсказок алгоритма)."""
    gomod = os.path.join(ws, "go.mod")
    has_mod = os.path.isfile(gomod) and os.path.getsize(gomod) > 0
    go_files = [n for n in sorted(os.listdir(ws))
                if n.endswith(".go") and not n.endswith("_test.go")]
    if not has_mod:
        return ("Вызови инструмент write и создай файл go.mod с текстом:\n"
                "module logscale\n\ngo 1.22\n"
                "Затем ответь одним словом: DONE.")
    if not go_files:
        return ("Вызови инструмент write и создай файл logscale.go с "
                "текстом:\n\npackage logscale\n\n"
                "// Encode сжимает значение в код.\n"
                "func Encode(value int) uint8 { return 0 }\n\n"
                "// Decode восстанавливает значение.\n"
                "func Decode(code uint8) int { return 0 }\n\n"
                "Ответь одним словом: DONE.")
    if check_out and check_out.strip():
        lines = []
        for ln in check_out.splitlines():
            ln = ln.strip()
            if not ln:
                continue
            if ln.startswith("ИТОГ"):
                continue
            ln = re.sub(r"^check_test\.go:\d+:\s*", "", ln)
            ln = re.sub(r"^\S+\.go:\d+:\s*", "", ln)
            lines.append(ln)
        brief = "\n".join(lines)
        return ("Проверка контракта (F-строки; файл check_test.go — "
                "внутренний, его нет в каталоге, не ищи его):\n" +
                brief +
                "\nИсправляй нарушения (строки FAIL): перепиши файл "
                "logscale.go ЦЕЛИКОМ инструментом write. НЕ создавай "
                "новых файлов (в т.ч. *_test.go, dbg*_test.go), НЕ "
                "запускай go test/свои проверки (харнесс проверит сам). "
                "Требования — в task/TASK.md; при необходимости прочитай "
                "его (read). Не меняй task/TASK.md. В конце ответь: DONE.")
    if check_out and check_out.strip():
        return ("Автоматическая проверка сообщает:\n" +
                check_out.strip() +
                "\nИсправь нарушения (строки FAIL): инструмент write по "
                "файлам go.mod / logscale.go / logscale_test.go. "
                "Не меняй task/TASK.md. После исправления запусти "
                "bash: go test ./... . В конце ответь: DONE.")
    return None


def micro_command(args):
    run_dir = init_run(args)
    run_json = os.path.join(run_dir, "run.json")
    run = json.load(open(run_json, encoding="utf-8"))
    ws = run["paths"]["workspace"]
    task = load_task(run["task"])
    max_steps = args.max_steps or 12
    start_step = 1
    if getattr(args, "resume", False) and run.get("stages"):
        nums = [int(k[4:]) for k in run["stages"]
                if k.startswith("step") and k[4:].isdigit()]
        if nums:
            start_step = max(nums) + 1
    passed = False
    for step in range(start_step, start_step + max_steps):
        det = run_det_check(task, ws, run_dir, step)
        check_out = ""
        if det:
            check_out = open(det["log"], encoding="utf-8").read()
            if det["rc"] == 0:
                passed = True
                print(f"eval-pilot: micro PASS (шаг {step-1}): "
                      f"{det['summary']}", flush=True)
                break
        prompt = micro_prompt(task, ws, step, check_out)
        if prompt is None:
            print("eval-pilot: micro: нет промпта шага (пустое состояние)",
                  flush=True)
            break
        stage = f"step{step:02d}"
        with open(os.path.join(run_dir, "logs", f"{stage}.prompt.txt"),
                  "w", encoding="utf-8") as fh:
            fh.write(prompt)
        print(f"eval-pilot: micro {stage} ...", flush=True)
        res = run_pi(args, run, stage, "impl", prompt, ws,
                     sid_override=f"{task['id']}-micro-{step}")
        if res.get("timed_out") and run.get("provider") == "ollama":
            subprocess.run(["sudo", "-n", "systemctl", "restart", "ollama"],
                           capture_output=True, timeout=30)
            time.sleep(3)
        res["changed_files"] = changed_files(ws)
        # Guardrails: остановка отладочных петель и взрыва токенов.
        allowed = {"go.mod", "logscale.go", "logscale_test.go",
                   "README.md", "README.txt", ".gitignore", "CHECK.txt"}
        bad_files = [f for f in res["changed_files"] if f not in allowed]
        u = res.get("usage") or {}
        guard = ""
        if bad_files:
            guard = "unexpected files: " + ", ".join(bad_files[:5])
        elif u.get("totalTokens", 0) > 5000000:
            guard = f"token budget: {u.get('totalTokens')} > 5000000"
        elif u.get("tool_calls", 0) > 100:
            guard = f"tool calls: {u.get('tool_calls')} > 100"
        if guard:
            res["guard"] = guard
            run["status"] = "failed"
            run["stages"][stage] = res
            u = res.get("usage") or {}
            run["totals"]["wall_time_s"] += res.get("elapsed_s", 0)
            for k in ("input", "output", "cacheRead", "cacheWrite",
                      "totalTokens", "tool_calls"):
                run["totals"][k] += u.get(k, 0)
            run["totals"]["cost"] += u.get("cost", 0.0)
            run["updated"] = iso()
            write_run(run_json, run)
            print(f"eval-pilot: micro GUARD stop ({guard})", flush=True)
            break
        if stage in run["stages"]:
            pass
        run["stages"][stage] = res
        u = res.get("usage") or {}
        run["totals"]["wall_time_s"] += res.get("elapsed_s", 0)
        for k in ("input", "output", "cacheRead", "cacheWrite",
                  "totalTokens", "tool_calls"):
            run["totals"][k] += u.get(k, 0)
        run["totals"]["cost"] += u.get("cost", 0.0)
        run["updated"] = iso()
        write_run(run_json, run)
        print(f"  rc={res['rc']} elapsed={res['elapsed_s']}s "
              f"tokens={u.get('totalTokens', 0)}", flush=True)
    # финальный дет-чек и коммит-снимок
    det = run_det_check(task, ws, run_dir, max_steps + 1)
    if det and det["rc"] == 0:
        passed = True
        print(f"eval-pilot: micro итог PASS: {det['summary']}",
              flush=True)
    else:
        print(f"eval-pilot: micro итог FAIL: "
              f"{det['summary'] if det else 'нет чекера'}", flush=True)
    run["status"] = "ok" if passed else "failed"
    write_run(run_json, run)
    print(f"eval-pilot: done: {run_dir}", flush=True)
    return 0 if passed else 1


def stages_for(args, mode):
    if args.stages:
        if args.stages == "all":
            return list(TREATMENT_STAGES if mode == "treatment"
                        else BASELINE_STAGES)
        return [s.strip() for s in args.stages.split(",") if s.strip()]
    return list(TREATMENT_STAGES if mode == "treatment"
                else BASELINE_STAGES)


def run_command(args):
    run_dir = init_run(args)
    run_json = os.path.join(run_dir, "run.json")
    run = json.load(open(run_json, encoding="utf-8"))
    ws = run["paths"]["workspace"]
    task = load_task(run["task"])
    mode = run["mode"]
    stages = stages_for(args, mode)
    for stage in stages:
        if stage not in ALL_STAGES:
            print(f"eval-pilot: unknown stage {stage}", file=sys.stderr)
            return 2
        if mode == "baseline" and stage in ("spec", "owner", "accept"):
            print(f"eval-pilot: stage {stage} skipped in baseline")
            continue
        if stage in run["stages"] and not args.force_stage:
            prev = run["stages"][stage]
            if prev.get("rc") == 0 and not prev.get("timed_out"):
                print(f"eval-pilot: stage {stage} already ok, skip")
                continue
        role = ("impl" if stage in ("spec", "impl", "fix") else
                "owner" if stage in ("owner", "accept") else "eval")
        cwd = ws
        tools = None
        if role == "owner":
            tools = "read,write"
        elif role == "eval":
            tools = "read,bash,write"
            cwd = os.path.join(run_dir, "evaluator")
            os.makedirs(cwd, exist_ok=True)
            shutil.copy2(os.path.join(ROOT, task["eval"]),
                         os.path.join(cwd, "EVAL.md"))
            shutil.copy2(os.path.join(ROOT, "eval", "SCORING.md"),
                         os.path.join(cwd, "SCORING.md"))
            ws_copy = os.path.join(cwd, "workspace")
            if not os.path.exists(ws_copy):
                shutil.copytree(ws, ws_copy, symlinks=True)
        before = changed_files(ws)
        head_before = git(ws, "rev-parse", "HEAD").stdout.strip()
        prompt = stage_prompt(task, mode, stage, args.profile)
        if stage == "eval":
            prompt += f"\n\nWorkspace: {ws}\nEVAL: EVAL.md\nSCORING: SCORING.md"
        if stage in ("impl", "fix") and check_script(task):
            run_det_check(task, ws, run_dir,
                          len(run["stages"]) + 1)
        print(f"eval-pilot: stage {stage} ({role}) ...", flush=True)
        res = run_pi(args, run, stage, role, prompt, cwd, tools=tools)
        if stage in ("impl", "fix") and check_script(task):
            det = run_det_check(task, ws, run_dir,
                                len(run["stages"]) + 1)
            res["det_check"] = det
            print(f"eval-pilot: det-check rc={det['rc']} "
                  f"{det['summary']}", flush=True)
        after = changed_files(ws)
        res["changed_files"] = after
        leaks = sorted(outside_reads(os.path.join(run_dir, res["log"]),
                                     run_dir))
        if leaks:
            run["violations"].append(
                f"{stage}: reads outside run dir: {leaks[:5]}")
            res["outside_reads"] = leaks
        if stage == "eval":
            rep = os.path.join(run_dir, "evaluator", "REPORT.md")
            if not os.path.isfile(rep):
                run["violations"].append(
                    "eval: REPORT.md missing after eval stage")
                res["violation"] = "missing REPORT.md"
            head_after = git(ws, "rev-parse", "HEAD").stdout.strip()
            if head_before and head_after != head_before:
                run["violations"].append(
                    f"eval: evaluator changed workspace HEAD "
                    f"{head_before[:7]} -> {head_after[:7]}")
                res["violation"] = "workspace HEAD changed"
        if role == "owner":
            allowed = {"doc/ai/owner-qa.md", "doc/ai/owner-decision.md",
                       "doc/ai/eval-notes.md"}
            bad = [f for f in after if f not in allowed]
            if bad:
                run["violations"].append(
                    f"{stage}: owner changed disallowed files: {bad}")
                res["violation"] = bad
        if stage == "eval" and after:
            run["violations"].append(
                f"eval: evaluator changed workspace files: {after}")
            res["violation"] = after
        # Collect run notes and stop on critical blockers.
        note_path = os.path.join(ws, "doc", "ai", "eval-notes.md")
        if os.path.isfile(note_path):
            shutil.copy2(note_path, os.path.join(run_dir, "NOTES.md"))
            ntext = open(note_path, encoding="utf-8",
                         errors="replace").read()
            critical = []
            for block in re.split(r"(?=^###\s+N-)", ntext, flags=re.M):
                if not block.startswith("### N-"):
                    continue
                if re.search(r"Критичность\s*\|\s*critical", block) and \
                        re.search(r"Статус\s*\|\s*(OPEN|PAUSED|BLOCKED)",
                                  block):
                    nid = block.splitlines()[0].replace("###", "").strip()
                    critical.append(nid)
            if critical:
                run["blockers"] = critical
                res["blockers"] = critical
                run["status"] = "paused"
                run["stages"][stage] = res
                write_run(run_json, run)
                print(f"eval-pilot: PAUSED: critical blocker(s): "
                      f"{', '.join(critical)}", file=sys.stderr)
                return 1
        if stage in ("spec", "owner", "impl", "accept", "fix"):
            res["checkpoint"] = snapshot_commit(ws, f"{run['task']} {stage}")
        run["stages"][stage] = res
        u = res["usage"]
        run["totals"]["wall_time_s"] += res["elapsed_s"]
        for k in ("input", "output", "cacheRead", "cacheWrite",
                  "totalTokens", "tool_calls"):
            run["totals"][k] += u.get(k, 0)
        run["totals"]["cost"] += u.get("cost", 0.0)
        run["status"] = "ok" if res["rc"] == 0 else (
            "timeout" if res["timed_out"] else "failed")
        run["updated"] = iso()
        write_run(run_json, run)
        print(f"  rc={res['rc']} elapsed={res['elapsed_s']}s "
              f"tokens={u.get('totalTokens',0)} "
              f"cost={u.get('cost',0):.4f} log={res['log']}")
        if res["rc"] != 0:
            print("eval-pilot: stage failed/timeout; state saved",
                  file=sys.stderr)
            return 1
    run["status"] = "done"
    run["updated"] = iso()
    write_run(run_json, run)
    print(f"eval-pilot: done: {run_dir}")
    return 0


def status_command(args):
    roots = [os.path.abspath(args.root)] if args.root else \
        [DEFAULT_ROOT, BASELINE_ROOT]
    for root in roots:
        _status_root(root, args.task)
    return 0


def _status_root(root, task_id):
    if task_id:
        base = os.path.join(root, task_id)
        runs = [os.path.join(base, n) for n in sorted(os.listdir(base))] \
            if os.path.isdir(base) else []
    else:
        runs = []
        for t in sorted(os.listdir(root)) if os.path.isdir(root) else []:
            d = os.path.join(root, t)
            if os.path.isdir(d):
                runs += [os.path.join(d, n) for n in sorted(os.listdir(d))]
    for rd in runs:
        rj = os.path.join(rd, "run.json")
        if not os.path.isfile(rj):
            continue
        d = json.load(open(rj, encoding="utf-8"))
        stages = ",".join(f"{k}:{v.get('rc')}"
                          for k, v in d.get("stages", {}).items())
        print(f"{d.get('task')} {d.get('run_id')} {d.get('mode')} "
              f"{d.get('status')} stages=[{stages}] "
              f"tokens={d.get('totals',{}).get('totalTokens',0)} "
              f"cost={d.get('totals',{}).get('cost',0):.4f}")


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")
    for name in ("init", "run"):
        p = sub.add_parser(name)
        p.add_argument("--task", required=True)
        p.add_argument("--mode", choices=("treatment", "baseline"),
                       default="treatment")
        p.add_argument("--run-id", default="pilot1")
        p.add_argument("--root", default=None)
        p.add_argument("--provider", default="")
        p.add_argument("--model", default="")
        p.add_argument("--timeout", type=int, default=1200)
        p.add_argument("--force", action="store_true")
        p.add_argument("--stages", default="all")
        p.add_argument("--force-stage", action="store_true")
        p.add_argument("--thinking", default="")
        p.add_argument("--profile", default="",
                       help="prompt profile: eval/prompts/profile-<name>/")
    pm = sub.add_parser("micro")
    pm.add_argument("--task", required=True)
    pm.add_argument("--mode", choices=("treatment", "baseline"),
                    default="baseline")
    pm.add_argument("--run-id", default="micro1")
    pm.add_argument("--root", default=None)
    pm.add_argument("--provider", default="")
    pm.add_argument("--model", default="")
    pm.add_argument("--timeout", type=int, default=600)
    pm.add_argument("--force", action="store_true")
    pm.add_argument("--thinking", default="")
    pm.add_argument("--max-steps", type=int, default=12)
    pm.add_argument("--resume", action="store_true",
                    help="продолжить существующий micro-run с нового шага")
    pm.add_argument("--profile", default="")
    ps = sub.add_parser("status")
    ps.add_argument("--task", default="")
    ps.add_argument("--root", default=None)
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "init":
        init_run(args)
        return 0
    if args.cmd == "run":
        return run_command(args)
    if args.cmd == "micro":
        return micro_command(args)
    if args.cmd == "status":
        return status_command(args)
    if args.list:
        args.task = ""
        return status_command(args)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
