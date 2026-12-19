#!/usr/bin/env python3
"""Кластеризация RG-01/RG-02 случаев research 0018 (обезличенно).

  python3 tools/research/0018-errors/cluster_regressions.py \
      --raw /path/raw-errors.enriched.tsv --detail /path/regressions-detail.tsv \
      --regressions doc/ai/research/artifacts/0018/regressions.tsv \
      --cases-out doc/ai/research/artifacts/0018/regression-cases.tsv \
      --map-out doc/ai/research/artifacts/0018/regression-cluster-map.tsv

Одинаковые события (баг + finding + отчёт + запись журнала) сливаются по
лексическому сходству текста (внешнее сырьё); в git — только агрегаты
кластеров и map record_id→cluster_id, без текста.
"""
import argparse
import collections
import csv
import re
import sys

STOP = set("""и в во не что он на я с со как а то все она так его но да ты к у
же вы за бы по только ее мне было вот от меня еще нет о из ему теперь
когда даже ну вдруг ли если уже или ни быть был него до вас нибудь опять
уж вам ведь там потом себя ничего ей может они тут где есть надо ней для
мы те их чем была сам чтоб без будто чего раз тоже себе под будет ж тогда
кто этот того потому этого какой совсем ним здесь эту сказать всех никогда
сегодня можно при наконец два об другой хоть после над больше тот через
эти нас про всего них какая много разве три эту моя впрочем хорошо свою
этой перед иногда лучше чуть том нельзя такой им более всегда конечно всю
между это россия однако кстати кроме значит наверное однажды теперь
doc ai audit findings bugs plan plans date статус исправлено defect bug
record id tbd file note регрессия регрессии регрессию регрессией регрессий
finding findings баг бага багу багом дефект дефекта дефекты high medium low
critical info status severity аудит находка находки находок план плана плане
файл файлы файла тема автор сессия external internal fixed report отчёт отчет
проект issue code версия коммит регресс тест тесты tests regression
regressions bugfix исправить исправление исправления исправлено исправлены
обнаружено отмечено также после перед через только всего итого раздел
глава часть пункт строки строки было были будет могут может нужно надо
данные данный данная данное которые который которая которых этом этой
этого этому этим этом более менее очень также тогда теперь здесь там
url http https align err error ошибка ошибки ошибок ошибке errors
failed fail pass warning warn""".split())
TOK = re.compile(r"[A-Za-zА-Яа-яЁё0-9][A-Za-zА-Яа-яЁё0-9_-]{3,}")


def tokens(text):
    return {t.lower() for t in TOK.findall(text or "") if t.lower() not in STOP}


def jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--detail", default="")
    ap.add_argument("--regressions", required=True)
    ap.add_argument("--cases-out", required=True)
    ap.add_argument("--map-out", required=True)
    ap.add_argument("--threshold", type=float, default=0.2)
    args = ap.parse_args()
    raw = {r["record_id"]: r for r in csv.DictReader(
        open(args.raw, encoding="utf-8"), delimiter="\t")}
    regs = list(csv.DictReader(open(args.regressions, encoding="utf-8"),
                               delimiter="\t"))
    items = []
    for r in regs:
        rid = r["record_id"]
        x = raw.get(rid, {})
        # только заголовок: меньше шума от общих слов отчёта/сниппета
        items.append((rid, tokens(x.get("title", "")), r))
    clusters = []
    for rid, toks, r in items:
        best, best_s = None, 0.0
        for i, c in enumerate(clusters):
            s = jaccard(toks, c["tokens"])
            if s > best_s:
                best, best_s = i, s
        if best is not None and best_s >= args.threshold:
            c = clusters[best]
            c["members"].append((rid, r))
            c["tokens"] |= toks
        else:
            clusters.append({"tokens": set(toks),
                             "members": [(rid, r)]})
    with open(args.cases_out, "w", encoding="utf-8") as fh:
        fh.write("cluster_id\trecords\tregression_types\tclasses\t"
                 "source_kinds\tpilots\n")
        for i, c in enumerate(clusters, 1):
            cid = f"RC-{i:03d}"
            mem = c["members"]
            types = sorted({t for _, r in mem
                            for t in (r.get("regression_type") or "").split(",") if t})
            classes = sorted({x for _, r in mem
                              for x in (r.get("class_auto") or "").split(",") if x})
            kinds = sorted({r.get("source_kind", "") for _, r in mem})
            pilots = sorted({r.get("pilot", "") for _, r in mem})
            fh.write("\t".join((cid, str(len(mem)), ",".join(types),
                                ",".join(classes), ",".join(kinds),
                                ",".join(pilots))) + "\n")
    with open(args.map_out, "w", encoding="utf-8") as fh:
        fh.write("record_id\tcluster_id\tpilot\tsource_kind\t"
                 "regression_type\tclass_auto\n")
        for i, c in enumerate(clusters, 1):
            cid = f"RC-{i:03d}"
            for rid, r in c["members"]:
                fh.write("\t".join((rid, cid, r.get("pilot", ""),
                                    r.get("source_kind", ""),
                                    r.get("regression_type", ""),
                                    r.get("class_auto", ""))) + "\n")
    print(f"clusters: records={len(items)} clusters={len(clusters)} "
          f"threshold={args.threshold}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
