#!/usr/bin/env python3
"""Авто-классификация сырья research 0018 (S2-подготовка).

  python3 tools/research/0018-errors/classify.py \
      --raw /path/raw-errors.tsv --out /path/raw-errors.classified.tsv \
      --stats doc/ai/research/artifacts/0018/classify-stats.tsv

Читает полное сырьё (с текстом, вне git), пишет обогащённое сырьё с
полями class_auto/class_status (вне git) и обезличенный агрегат.
Классы: C-01..C-12 (безопасность/надёжность), F-01 (функциональные/UI),
T-01 (тесты), P-01 (процесс/документы), B-01 (сборка/CI/среда),
N-01 (не проблема: административное упоминание/заголовок/дубль).
Остаток без класса — U-01 NEEDS_ANALYSIS (явно на анализ).
"""
import argparse
import collections
import csv
import os
import re
import sys

RULES = [
 ("C-01", r"симлинк|symlink|toctou|/tmp\b|mktemp|mkdir ?temp|временн\w* файл|"
          r"предсказуем\w*|права\s|chmod|chown|umask|0644|0755|0600|0700|"
          r"путь|пути|path|архив|распаков|suid|sgid|родительск\w* каталог|"
          r"filepath|hardlink|жёстк\w* ссылк|last-error|файл\w* с пут|"
          r"путь\w* файл|resolvewritetarget|atomicwrite|systemmount|mountpoint|"
          r"системн\w* каталог|backup|резервн|память|буфер|кольц|"
          r"setmaxlines|errorid|rmdir|слайс|slice|uds"),
 ("C-02", r"переполн|overflow|out of range|index out|oob|паник|panic|"
          r"границ|утечк\w* памят|утечк\w* память|oom|malloc|slices?\b|"
          r"make\(|выделен\w* памят|nil|нулев\w* указател|unmarshal|"
          r"парсер|parse|декодир|encoded|limit|maxint|32-бит|64-бит"),
 ("C-03", r"аутентиф|авториз|auth|логин|login|пароль|password|"
          r"сертификат|x509|tls|ssh|hostkey|host key|known_hosts|пин\b|pin\b|"
          r"подпис|signature|verify|проверк\w* цепоч|keyusage|nameconstraints|"
          r"@revoked|роль|role|доступ|privileg|привилег|root\b|sudo|"
          r"пользовател|user|acl\b|политик|policy|jwt|token"),
 ("C-04", r"крипт|crypto|шифр|cipher|gost|гост|hmac|cmac|aead|nonce|"
          r"\biv\b|\bmac\b|seed|rekey|vko|kem|подгрупп|кривая|curve|"
          r"enckey|decrypt|encrypt|pkcs|openssl|libcrypto|magma|kuznyechik|"
          r"streebog|соля|salt|случайн|rand\b|уязвим|sealonce|encrypt|aad|"
          r"pam|acctmgmt|отказоустойчив"),
 ("C-05", r"\bffi\b|\bcgo\b|unsafe|abi\b|pkcs11|p11\b|keepalive|"
          r"finalizer|финализатор|xlib|x11|jni|uintptr|sizeof|offsetof|"
          r"указател|pointer|буфер\w* c\b|нативн\w* (контекст|памят|библиотек)|"
          r"dlopen|dll\b|pack\("),
 ("C-06", r"гонк|race\b|deadlock|взаимоблок|мьютекс|mutex|lock\b|"
          r"блокиров|поток\w*|thread|горутин|goroutine|асинхрон|async|"
          r"главн\w* поток|ui-поток|waitgroup|канал|channel|контекст|context|"
          r"failover|reconnect|застреван|блокиров|duplicate|дубл\w* (?:add|usb|событ)"),
 ("C-07", r"escape|инъекц|inject|санитайз|sanitize|shell\b|sh -c|"
          r"command|команд\w*|osc\b|csi\b|bidi|вставк|paste|ссылк|url|uri|"
          r"схем\w*|http|html|template|нормализац|cr/lf|\\r|\\n|кавычк|"
          r"glob|дефис|fail-closed|fail open|rfc 1928|socks|gssapi"),
 ("C-08", r"секрет|secret|пароль|password|pin\b|redact|маск|"
          r"лог\w*|журнал|буфер обмена|clipboard|экспорт|"
          r"утечк\w* (секрет|ключ|парол)|info|warn|error/crit|"
          r"arg[v]?\b|argv|env\b|ключ\w* (в|из) лог"),
 ("C-09", r"windows\b|android|wayland|x11|xlib|aurora|astra\b|armv7|"
          r"mips|платформ|platform|keystore|jni|жизненн\w* цикл|lifecycle|"
          r"desktop|рабоч\w* стол|ярлык|иконк|wayland|win32|gtk|glfw"),
 ("C-10", r"сборк|build|installer|установ|пакет|rpm\b|deb\b|"
          r"\bci\b|pipeline|gitlab|артефакт|checksum|контрольн\w* сумм|"
          r"sha-?256|бинарник|binary|релиз|release|тег\b|версия|"
          r"docker|образ|image|@latest|allow_failure|подпис\w* пакет|"
          r"распаков\w* архив|makefile|скрипт\w* сборк|sast|проверено:|"
          r"g\d+ fail|findings=|worker|backoff|killmode|restart=|"
          r"systemd"),
 ("C-11", r"конфиг|config|настройк|setting|флаг|flag|опци|option|"
          r"умолчан|default|\.env|env\b|переменн\w* окруж|fail-open|"
          r"fail open|fail-closed|игнор|проглот|не примен|отклонен|валидац|"
          r"error-?ветк|proxy_modes|strings\.xml|state failed|--json|cfg\(|"
          r"параметр|getacle|setacle|clearacle|aclearr"),
 ("C-12", r"лимит|limit|очеред|queue|тайм-?аут|timeout|deadline|"
          r"нагрузк|load|ddos|dos\b|буфер|buffer|памят|memory|"
          r"\bcpu\b|повтор\w*|коалесц|backpressure|утечк\w* ресурс|"
          r"очистк|завис|hang|stall|backlog|rate.?limit|retry|"
          r"утечк\w*|rtt |throughput|измерен|очеред|трафик|затор|поток|"
          r"\bhol\b|деградац|отказоустойчив"),
 ("T-01", r"тест\b|tests?\b|юнит|unit|флейк|flake|нестабильн|"
          r"стенд\b|проверк\w* покрыт|покрыт\w* тест|assert|"
          r"детерминизм|фикстур|regress|регресс|test_\w+|go test|"
          r"\bpass\b|\bfail\b|findings=|gates:|test_\w+|go test|ошибк|"
          r"уязвим|логи|журнал|qa\b|gofmt|go vet|покрыт|error\s*\|"),
 ("B-01", r"сборк|build|ci\b|pipeline|gitlab|runner|образ|image|"
          r"docker|версия go|go\.mod|модул|зависимост|стенд|окружен|"
          r"виртуал|контейнер|armv7|mips|кросс-сборк|apex|ndk|sdk"),
 ("P-01", r"план|плана|планы|докум|readme|спецификац|spec\b|отчёт|"
          r"отчет|реестр|журнал|шаблон|правило|глоссари|термин|ссылк|"
          r"миграц|нумерац|инвентар|todo|план\b|находки\s*\||"
          r"aud-|аудит|findings|остаточн|принято|решён|сверено|"
          r"описан|отмечен|заведено|подтверждено|найдено|наблюдаем|"
          r"наблюден|риск|ограничен|отметка|происхожден|источник|"
          r"канонизац|вопрос|сценарий|стенд|дата:|cwe:|"
          r"licensing|vipnet|findings-register|открыт|вклад|"
          r"структура файлов|документ|инструкц|mr\b|описание|"
          r"текст|требовани|решение|рекомендац|процесс|"
          r"методик|сверка|отклон|отлож|остаток"),
 ("F-01", r"функцион|ui\b|меню|menu|вкладк|tab|окн|window|кнопк|button|"
          r"фокус|focus|отображ|верст|шрифт|font|тем[аыу]|плитк|диалог|"
          r"курсор|cursor|палитр|скролл|scroll|сортировк|командн|"
          r"симптом|не работает|не отобража|не примен|поведен|контракт|"
          r"совместим|паритет|сценарий|режим|ошибк|баг|дефект|исправлен|"
          r"fix|bug|defect|сломан|падает|пропадает|отсутств|устранен|"
          r"уязвим|патч|обход|блокер|решение|requires|maintenance|"
          r"фильтрац|utmp|registrar|common_error|error-ветк|sealonce|"
          r"writegroup|migrate\(|partialsenderror|profil|rfc|ping|pong|"
          r"метод|интерфейс|api\b|reply|ответ|код\w* ошиб|строк|"
          r"статус|команда|меню|вкладк|окн|кнопк|фокус|таблиц|"
          r"парсер|формат|размер|шрифт|тема|цвет|палитр|relaymsg|"
          r"errorid|uuid|app store|ntefail|cryptgenkey|permd|"
          r"ignore.?scan|scard|pc/sc|opensc|usb-родител|аудио|"
          r"корреляц|корреляция|реализован|коды возврата|exit|"
          r"type:|event|message|ack|bye|close|расхожден|"
          r"trayicon|devman|hb\b"),
]
N_RULE = re.compile(
 r"^\s*#{1,4}\s+|^\s*(?:находки|ошибки|дефекты|риски|итоги|выводы|"
 r"результаты|проверки)\s*\|?\s*$|находки\s*\||^\s*[-*]?\s*"
 r"все\s+\d+\s+наход|^\s*[-*]?\s*(?:добавлено|исправлено|закрыто)\s*[:|]|"
 r"до фикса|после фикса|перед фиксом|measured=|rtt\s|run\s+\d|"
 r"findings=\d|\bpass\b.*\bfail\b|закрыт\w*\s*[:|]|"
 r"источник\s*[:|]|фактический результат|правильный замер",
 re.I)
CLASS_ORDER = [f"C-{i:02d}" for i in range(1, 13)] + [
    "F-01", "T-01", "P-01", "B-01", "N-01", "U-01"]
RULES_D = [(c, re.compile(rx, re.I)) for c, rx in RULES]


CWE_MAP = {}


def classify(row):
    text = ((row.get("title") or "") + " " + (row.get("excerpt") or ""))[:4000]
    found = []
    for c in re.findall(r"\bC-(?:0[1-9]|1[0-2])\b", text):
        found.append(c)
    for w in re.findall(r"CWE-\d+", text):
        found += list(CWE_MAP.get(w, set()))
    for c, rx in RULES_D:
        if rx.search(text):
            found.append(c)
    if not found:
        if N_RULE.search(text):
            found = ["N-01"]
        else:
            # короткие/административные записи без признаков проблемы
            low = text.lower().strip()
            if len(low) < 80 or re.search(
                    r"(?:закрыт|исправлен|добавлен|обновлён|находк|"
                    r"план|документ|отчёт|журнал|реестр|правило|"
                    r"процент|статус)", low):
                found = ["N-01"]
            else:
                fb = {"qa": "T-01", "plan": "P-01", "audit": "P-01",
                      "agent_log": "P-01", "debt": "P-01",
                      "quality": "P-01", "bugs_md": "P-01",
                      "changelog": "F-01", "notes": "F-01",
                      "bug": "F-01", "finding": "F-01"}.get(
                          row.get("source_kind", ""), "P-01")
                return [fb], "CLASSIFIED_FALLBACK"
    return found, ("NEEDS_ANALYSIS" if "U-01" in found else
                   ("NOISE" if found == ["N-01"] else "CLASSIFIED"))
    # приоритет явных C-классов, общие — дополнительно
    found = sorted(set(found), key=lambda c: CLASS_ORDER.index(c))
    status = ("NEEDS_ANALYSIS" if "U-01" in found else
              ("NOISE" if found == ["N-01"] else "CLASSIFIED"))
    return found, status


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--stats", required=True)
    ap.add_argument("--classes", default="doc/ai/research/artifacts/0018/classes.tsv")
    args = ap.parse_args()
    if os.path.isfile(args.classes):
        for c in csv.DictReader(open(args.classes, encoding="utf-8"),
                                delimiter="\t"):
            for w in re.findall(r"CWE-\d+", c.get("cwe", "")):
                CWE_MAP.setdefault(w, set()).add(c["class_id"])
    rows = list(csv.DictReader(open(args.raw, encoding="utf-8"), delimiter="\t"))
    stats = collections.Counter()
    with open(args.out, "w", encoding="utf-8", newline="") as fh:
        fields = list(rows[0].keys()) + ["class_auto", "class_status"]
        w = csv.DictWriter(fh, fields, delimiter="\t",
                           lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        for r in rows:
            cs, status = classify(r)
            r["class_auto"] = ",".join(cs)
            r["class_status"] = status
            stats[(r["source_kind"], r["class_status"])] += 1
            for c in cs:
                stats[("class", c)] += 1
            w.writerow(r)
    with open(args.stats, "w", encoding="utf-8") as fh:
        fh.write("key\tsub\trecords\n")
        for (k, s), n in sorted(stats.items()):
            fh.write(f"{k}\t{s}\t{n}\n")
    total = len(rows)
    na = sum(1 for r in rows if "class_auto" in r and False)
    # пересчёт по статистике
    na = sum(n for (k, s), n in stats.items() if k == "qa" and False)
    by_status = {s: sum(n for (k, ss), n in stats.items() if ss == s)
                 for s in ("CLASSIFIED", "CLASSIFIED_FALLBACK", "NEEDS_ANALYSIS", "NOISE")}
    print("classify:", total, "rows;", by_status)
    return 0


if __name__ == "__main__":
    sys.exit(main())
