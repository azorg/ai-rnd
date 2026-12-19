#!/usr/bin/env python3
"""Сборка обработанной (систематизированной) базы research 0018.

Читает classes.tsv, practices.tsv, detectors.tsv, recurrence.tsv и
пишет processed-base.tsv: класс → ось/CWE/частота → первопричина →
профилактика (dev/test/audit) → нормы/практики/детекторы → статус.
"""
import argparse
import collections
import csv
import os
import re
import sys

SUMMARY = {
 "C-01": ("неполная проверка путей/симлинков/прав, доверие /tmp и TOCTOU",
  "проверка компонентов, O_NOFOLLOW+fstat, IsRegular+лимит, mktemp 0700, атомарная запись/fsync",
  "негативы symlink/FIFO/устройство/права/владелец", "class-sweep путей, root-процессов, архивов, /tmp и прав",
  "SPEC-F §6.7-6.8, §7 C-01, §7.3.4; safe-go"),
 "C-02": ("границы/размеры по недоверенному входу до аллокации; паника/OOM/переполнение",
  "len/count до make/срезов, safe-unmarshal, лимиты, recover на границе",
  "fuzz, негативы nil/пустой/максимум/обрезка UTF-8", "проверка всех парсеров/декодеров и лимитов",
  "SPEC-F §6.4-6.5, §7 C-02, §7.3.3; safe-go"),
 "C-03": ("рассинхрон источника пользователя/политики; fail-open; неполная проверка цепочки/пинов/@revoked",
  "один источник, fail-closed, проверка цепочки/срока/KeyUsage/NameConstraints/@revoked/пинов",
  "негативы подписи/срока/чужого сертификата/роли/обхода", "сверка authn/authz на всех входах и повторах",
  "SPEC-F §4, §7 C-03; safe-go; security-audit"),
 "C-04": ("несоответствие алгоритма/ключа/кривой/подгруппы/IV/MAC; самодельная крипто; random seed",
  "явный алгоритм/ключ/кривая/подгруппа/UKM/IV/MAC; crypto/rand; fail-closed",
  "пустой MAC/длина IV/сбой seed/кривая/подгруппа", "проверка CryptoMode/провайдеров/форматов ключей",
  "SPEC-F §5, §7 C-04, §7.3.7; safe-go"),
 "C-05": ("FFI/unsafe/ABI допущения 64-бит; отсутствие KeepAlive/финализаторов; границы буферов",
  "KeepAlive/финализаторы, len(dst)>=len(src), точные IV, pack/ABI, allowlist",
  "32/64 Sizeof/Offsetof, UAF/GC, границы FFI", "проверка всех cgo/unsafe/FFI границ и сборок",
  "SPEC-F §6.6, §7 C-05, §7.3.6; safe-go"),
 "C-06": ("общие данные/UI-вызовы вне контракта потока; блокировки поверх callback/сети; нет владельца/таймаута",
  "владелец горутин/каналов, context первым, таймауты, UI через главный поток, порядок блокировок",
  "-race, утечки горутин, отмена/таймаут, главный поток", "проверка потоков/блокировок/UI/FFI-конкурентности",
  "SPEC-F §6.6, §7 C-06, §7.3.5; safe-go"),
 "C-07": ("неполная нормализация/санитайзинг; shell/инъекции; обход bracketed paste и схем",
  "exec без shell/allowlist, санитайзинг C0/C1/CSI/OSC/Bidi, нормализация CR/LF/Unicode, URL allowlist",
  "fuzz/негативы обхода нормализации, paste, дефис/glob", "поиск обходов нормализации в UI/логах/командах",
  "SPEC-F §7 C-07, §7.3.8; safe-go"),
 "C-08": ("секреты в коде/argv/логах/экспорте; нет redaction/очистки/прав; опасные действия без подтверждения",
  "менеджер секретов, 0600/0700, redaction, очистка буферов, подтверждение",
  "redaction/логи/права/буфер обмена/экспорт; gitleaks", "скан tracked/истории/логов/артефактов",
  "SPEC-F §5.2, §7 C-08; safe-go; sast-gate"),
 "C-09": ("платформенные допущения (Windows/X11/Android), смешение build tags, жизненный цикл",
  "платформенные контракты, build tags, права/ACL/X11/Keystore/JNI UTF-16",
  "кросс-сборка 32/64, платформенные тесты/стенды", "матрица платформ и внешних API",
  "SPEC-F §7 C-09, §11; safe-go"),
 "C-10": ("незафиксированные версии/дайджесты; небезопасная установка/распаковка; фиктивный зелёный CI",
  "SHA-256/пины, запрет master/latest, безопасная распаковка, артефакты вне git",
  "CI: SAST_REQUIRE=1, allow_failure, xargs, установщик", "проверка CI/поставки/бинарников/подписей",
  "SPEC-F §9.4-9.5, §11; security-audit"),
 "C-11": ("опция не применяется, fail-open, ошибки глотаются, дубли env/privsep",
  "каждая опция применяется/отклоняется; безопасные умолчания; ошибки не глотать",
  "тесты пустого/конфликта/дубликата/неизвестной опции", "сверка конфигурации/умолчаний/fail-closed",
  "SPEC-F §6.2, §7 C-11, §7.3.9; safe-go"),
 "C-12": ("нет лимитов/таймаутов/очистки; неограниченные очереди/буферы/повторы/горутины",
  "лимиты соединений/горутин/каналов/буферов, таймауты, коалесцирование, очистка",
  "нагрузочные/стресс, утечки, лимиты и таймауты", "проверка ресурсов/очередей/DoS и очистки",
  "SPEC-F §6.3, §6.5, §7 C-12, §7.3.9; safe-go"),
 "F-01": ("контракт/совместимость/UX не зафиксированы до кода; регресс контракта",
  "SPEC до кода, CR/D-*, обратная совместимость, минимальный дифф",
  "регресс контракта/сценарии/матрица", "сверка SPEC↔код↔тест",
  "REGULATION §2-§6; CODING-STANDARD §7-§8"),
 "T-01": ("слабые/флейк-тесты, зависимость от среды/времени, фиктивный PASS",
  "детерминизм, изоляция, фиксированные дата/локаль/seed",
  "повторы/флейк-прогон, запрет ослабления тестов", "проверка тестов на поведение и негативы",
  "CODING-STANDARD §7; checklists/testing.md"),
 "P-01": ("норма декларативна, класс не закрывается классом, нет обратной связи/валидации",
  "шаг в моменте (скил/чек-лист/шаблон)+проверка+регресс; class-sweep",
  "регресс ДО/ПОСЛЕ, сценарии AC", "матрица требование→код→тест→доказательство; повтор→мера",
  "REQ-SELF-018..022; REGULATION §6.9"),
 "B-01": ("среда/CI/версии/стенд не зафиксированы; allow_failure; окружение не воспроизводимо",
  "фиксация версий/образов/зависимостей; инфраструктура как код",
  "CI-гейты блокирующие; воспроизводимый стенд", "проверка CI/среды/стенда",
  "SPEC-F §9.4-9.5, §11; SPEC-J §4a"),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="doc/ai/research/artifacts/0018")
    args = ap.parse_args()
    d = args.dir

    def read_tsv(name):
        with open(os.path.join(d, name), encoding="utf-8") as fh:
            return list(csv.DictReader(fh, delimiter="\t"))

    classes = read_tsv("classes.tsv")
    practices = read_tsv("practices.tsv")
    detectors = read_tsv("detectors.tsv")
    rec = read_tsv("recurrence.tsv")
    freq = {r["class_id"]: int(r["records"]) for r in rec
            if r["scope"] == "all" and r["source_cat"] == "all"}

    def expand(cid):
        out = set()
        for tok in re.split(r"[/,]", cid or ""):
            tok = tok.strip()
            m = re.fullmatch(r"C-(\d{2})\.\.C-(\d{2})", tok)
            if m:
                for i in range(int(m.group(1)), int(m.group(2)) + 1):
                    out.add(f"C-{i:02d}")
            elif tok:
                out.add(tok)
        return out

    p_by = collections.defaultdict(list)
    for p in practices:
        for c in expand(p.get("class_id", "")):
            p_by[c].append(p["practice_id"])
        if ".." in p.get("class_id", ""):
            for i in range(1, 13):
                p_by[f"C-{i:02d}"].append(p["practice_id"])
    d_by = collections.defaultdict(list)
    for det in detectors:
        for c in ([det["class_id"]] if det["class_id"] != "all"
                  else [x["class_id"] for x in classes]):
            d_by[c].append(det["detector_id"])

    with open(os.path.join(d, "processed-base.tsv"), "w",
              encoding="utf-8") as fh:
        cols = ["class_id", "name", "axis", "cwe", "records_heuristic",
                "root_cause", "prevention_dev", "prevention_test",
                "detection_audit", "norm_ref", "practice_ids",
                "detector_ids", "status"]
        fh.write("\t".join(cols) + "\n")
        for c in classes:
            cid = c["class_id"]
            s = SUMMARY.get(cid, ("", "", "", "", ""))
            fh.write("\t".join((
                cid, c["name"], c["axis"], c["cwe"], str(freq.get(cid, 0)),
                s[0], s[1], s[2], s[3], s[4],
                ",".join(sorted(set(p_by.get(cid, [])))),
                ",".join(sorted(set(d_by.get(cid, [])))),
                "DRAFT")) + "\n")
    print(f"processed-base: classes={len(classes)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
