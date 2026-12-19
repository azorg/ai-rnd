#!/usr/bin/env python3
"""S2: выявление случаев REPEAT_AFTER_FIX и FIX_CAUSED_NEW (research 0018).

  python3 tools/research/0018-errors/detect_regressions.py \
      --raw /path/raw-errors.classified.tsv \
      --map /path/pilots.tsv \
      --out doc/ai/research/artifacts/0018/regressions.tsv \
      --summary-out doc/ai/research/artifacts/0018/regressions-summary.tsv \
      --enriched-out /path/raw-errors.enriched.tsv \
      --detail-out /path/regressions-detail.tsv

В git — только ID/метки/классы/тип/правило (без текста); фрагменты
доказательств — только в detail-out вне git.
Типы: REPEAT_AFTER_FIX (дефект воспроизведён после исправления/неполного
закрытия), FIX_CAUSED_NEW (исправление/правка породили новый дефект).
"""
import argparse
import collections
import csv
import os
import re
import sys

NEG = re.compile(r"(?i)(?:не\s+(?:является\s+)?(?:регресс\w*)|это\s+не\s+регресс|"
                 r"не\s+был\w*\s+регресс|не\s+обязательно\s+регресс|"
                 r"не\s+регресс\s+(?:последн|одной|версии)|"
                 r"ложн\w*\s+регресс|регресс-тест|регрессн\w*)")
TEMPLATE = re.compile(r"(?i)(?:отсутствовала\s+проверка/лимит\s+либо\s+"
                      r"неполное\s+исправление\s+прошлого\s+аудита|"
                      r"исправление\s+и\s+регресс-тест\s+внесены|"
                      r"дефект\s+закрыт,\s+исправление\s+и\s+регресс-тест|"
                      r"регресс-тест\s+внес[её]н)")

NEG = re.compile(r"(?i)(?:не\s+(?:является\s+)?(?:регресс\w*)|это\s+не\s+регресс|"
                 r"не\s+был\w*\s+регресс|не\s+обязательно\s+регресс|"
                 r"не\s+регресс\s+(?:последн|одной|версии)|"
                 r"ложн\w*\s+регресс|регресс-тест|регрессн\w*|"
                 r"не\s+сломал\w*|не\s+сломано|не\s+доказано|"
                 r"не\s+переоткрыт\w*|критери\w*\s+переоткрыт|"
                 r"не\s+[«\"']?тих\w*\s+регресс|"
                 r"завести/переоткрыт|переоткрыть\s+дефект|"
                 r"не\s+должн\w*\s+регрессиров|"
                 r"регресси\w*\s*:\s*[^.\n]{0,80}\b0\s+(?:WARN|ERROR)|"
                 r"\(регрессия\s+REG-)")

RULES = [
 ("REPEAT_AFTER_FIX", "R-REP-01", re.compile(
  r"(?i)(?:регресси\w*\s*:\s*\S|"
  r"тема\s*:\s*регресси\w*\s+[^.\n]{5,}|"
  r"регрессия\s+[А-ЯA-Z][\w-]+)")),
 ("REPEAT_AFTER_FIX", "R-REP-02", re.compile(
  r"(?i)(?:неполн\w*\s+(?:закрыт|исправлен|фикс)\w*|"
  r"исправлен\w*\s+неполно|закрыт\w*\s+неполно|"
  r"неполные\s+закрытия\s+прошл\w*|"
  r"исправлен\w*\s+неполно\s+прошл\w*)")),
 ("REPEAT_AFTER_FIX", "R-REP-03", re.compile(
  r"(?i)(?:(?:повторно|снова|вновь)\s+(?:открыт|переоткрыт)\w*|"
  r"переоткрыт(?:ы|о|а)?\s+(?:ранее|закрыт|баг|дефект)|"
  r"статус\w*\s+(?:снова|повторно)\s+открыт)")),
 ("REPEAT_AFTER_FIX", "R-REP-04", re.compile(
  r"(?i)(?:ранее\s+(?:исправлен|закрыт|найден)\w*[^.\n]{0,120}"
  r"(?:снова|вновь|повторно|не\s+работает|воспроизв|проявил|ошибк)|"
  r"вернул\w*ся\s+(?:дефект|баг|проблем|ошибк)|"
  r"повторно\s+(?:проявил|возник|воспроизв|найден)|"
  r"with reopen|reopened\s+after|reintroduced|reproduced\s+again|"
  r"incomplete\s+fix|regression\s+of)")),
 ("FIX_CAUSED_NEW", "R-NEW-01", re.compile(
  r"(?i)(?:(?:исправ\w*|исправлен\w*|правк\w*|изменен\w*|доработк\w*|"
  r"миграц\w*|эксперимент\w*|автофикс\w*|--fix|фильтр\w*|коммит\w*|"
  r"сделал\w*)[^.\n]{0,140}(?:сломал\w*|привел\w*\s+к\s+"
  r"(?:регресс|дефект|ошибк)|породил\w*|вызвал\w*\s+"
  r"(?:регресс|дефект|ошибк))|"
  r"(?:сломал\w*)[^.\n]{0,100}(?:сборк|тест|гейт|регресс|машинн|"
  r"справк|работу)|"
  r"ранее\s+были\s+внесены[^.\n]{0,80}правки[^.\n]{0,60}сломали|"
  r"(?:миграц|эксперимент|фильтр|автофикс|--fix|исправ|правк|доработк|"
  r"изменен)[^.\n]{0,140}сломал\w*|"
  r"сломал\w*\s+(?:сборк|тест|гейт|регресс|машинн|справк|работу)|"
  r"в\s+результате\s+исправлен\w*|при\s+исправлен\w*[^.\n]{0,80}сломал|"
  r"побочн\w*\s+(?:дефект|ошибк)\s+исправлен\w*|"
  r"новый\s+дефект[^.\n]{0,80}(?:исправлен|правк|изменен|доработк)|"
  r"регресси\w*\s+от\s+исправлен\w*|regression\s+introduced|"
  r"caused\s+by\s+fix|introduced\s+by\s+fix|new\s+defect\s+after\s+fix)")),
]


TEMPLATE = re.compile(r"(?i)(?:отсутствовала\s+проверка/лимит\s+либо\s+"
                      r"неполное\s+исправление\s+прошлого\s+аудита|"
                      r"исправление\s+и\s+регресс-тест\s+внесены|"
                      r"дефект\s+закрыт,\s+исправление\s+и\s+регресс-тест|"
                      r"регресс-тест\s+внес[её]н)")

def norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--map", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--summary-out", required=True)
    ap.add_argument("--enriched-out", required=True)
    ap.add_argument("--detail-out", required=True)
    ap.add_argument("--open", default="")
    args = ap.parse_args()
    mp = {}
    for line in open(args.map, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#"):
            parts = line.split("\t")
            if len(parts) >= 2:
                mp[parts[0]] = parts[1]
    rows = list(csv.DictReader(open(args.raw, encoding="utf-8"),
                               delimiter="\t"))
    opened = {x.strip() for x in args.open.split(",") if x.strip()}
    detail = []
    found = {}
    for r in rows:
        text = (r.get("title") or "") + " " + (r.get("excerpt") or "")
        if r.get("source_kind") in ("bug", "finding"):
            p = os.path.join(mp.get(r.get("pilot", ""), ""),
                             r.get("source_path", ""))
            try:
                text = open(p, encoding="utf-8", errors="ignore").read()
            except OSError:
                pass
        types, rules = [], []
        for typ, rid, rx in RULES:
            m = rx.search(text)
            if not m:
                continue
            sn = text[max(0, m.start() - 120):m.end() + 160]
            if NEG.search(sn) or TEMPLATE.search(sn):
                continue
            types.append(typ)
            rules.append(rid)
            detail.append((r["record_id"], r["pilot"], r["source_kind"],
                           typ, rid, norm(sn)))
        if types:
            found[r["record_id"]] = (",".join(types), ",".join(rules))
    os.makedirs(os.path.dirname(os.path.abspath(args.detail_out)),
                exist_ok=True)
    with open(args.detail_out, "w", encoding="utf-8") as fh:
        fh.write("record_id\tpilot\tsource_kind\tregression_type\t"
                 "rule_id\tsnippet\n")
        for d in detail:
            fh.write("\t".join(x.replace("\t", " ").replace("\n", " ")
                               for x in d) + "\n")
    fields = list(rows[0].keys()) + ["regression_type", "regression_rule"]
    with open(args.enriched_out, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fields, delimiter="\t",
                           lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        for r in rows:
            t, rule = found.get(r["record_id"], ("", ""))
            r["regression_type"] = t
            r["regression_rule"] = rule
            w.writerow(r)
    summary = collections.Counter()
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write("record_id\tpilot\tsource_kind\tdate\tstatus\t"
                 "regression_type\tregression_rule\tclass_auto\n")
        for r in rows:
            if r["record_id"] not in found:
                continue
            t, rule = found[r["record_id"]]
            fh.write("\t".join((r["record_id"], r.get("pilot", ""),
                                r.get("source_kind", ""), r.get("date", ""),
                                r.get("status", ""), t, rule,
                                r.get("class_auto", ""))) + "\n")
            scope = "open" if r.get("pilot", "") in opened else "closed"
            for typ in t.split(","):
                summary[("all", "all", "all", typ)] += 1
                summary[(scope, "all", "all", typ)] += 1
                summary[("all", r.get("source_kind", ""), "all", typ)] += 1
                for c in (r.get("class_auto") or "").split(","):
                    if c:
                        summary[("all", "all", c, typ)] += 1
    with open(args.summary_out, "w", encoding="utf-8") as fh:
        fh.write("scope\tsource_kind\tclass_id\tregression_type\trecords\n")
        for (sc, sk, c, typ), n in sorted(summary.items()):
            fh.write(f"{sc}\t{sk}\t{c}\t{typ}\t{n}\n")
    print(f"regressions: records={len(found)} "
          f"REPEAT={summary[('all','all','all','REPEAT_AFTER_FIX')]} "
          f"NEW={summary[('all','all','all','FIX_CAUSED_NEW')]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
