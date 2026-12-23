#!/usr/bin/env python3
"""Эвристический линтер подмножества правил ASD-STE100 Issue 9.

Это НЕ сертификация STE и НЕ проверка всех 53 правил. Реализованы
измеримые правила, применимые к английскому тексту:
  3.4 сложные вспомогательные конструкции (have/has/had + V-ed);
  3.5 формы на -ing (кроме approved-исключений и технических терминов);
  3.6 пассивный залог (be + V-ed/V-en);
  4.2 сокращения (contractions) и пропуски;
  5.1/6.3 длина предложения: >20 (процедура) / >25 (описание);
  6.6 абзац >6 предложений;
  8.1 точка с запятой.
Остальные правила (термины, словарь, императив, списки, безопасность,
переносы и т. п.) требуют словаря/семантики и здесь не проверяются.

Запуск:
  python3 tools/research/0022-ste100/ste_lint.py --text-file FILE
  python3 tools/research/0022-ste100/ste_lint.py --self-test
"""
import argparse
import re
import sys

CONTRACTION_RE = re.compile(r"\b(?:[A-Za-z]+)['’](?:s|t|re|ve|ll|d|m)\b", re.I)
PASSIVE_RE = re.compile(
    r"\b(?:is|are|was|were|be|been|being)\s+(?:\w+ly\s+)?\w+(?:ed|en)\b", re.I)
PERFECT_RE = re.compile(r"\b(?:has|have|had)\s+(?:\w+ly\s+)?\w+(?:ed|en)\b", re.I)
ING_RE = re.compile(r"\b([A-Za-z]+ing)\b", re.I)
WORD_RE = re.compile(r"[A-Za-z0-9]+(?:[-/][A-Za-z0-9]+)*")
SENT_RE = re.compile(r"(?<=[.!?])\s+")
# Исключения из словаря/правил (не исчерпывающе; технические термины
# допускаются правилами 1.5/1.6, поэтому -ing — только сигнал).
ING_ALLOW = {
    "during", "opening", "remaining", "something", "anything", "nothing",
    "everything", "meeting", "ceiling", "bearing", "housing", "wiring",
    "tubing", "sealing", "coating", "lighting", "landing", "warning",
    "training", "testing", "engineering", "manufacturing", "planning",
    "setting", "setting", "spring", "string", "ring", "thing", "king",
    "bring", "during", "ceiling", "building", "coupling", "fitting",
    "stud", "grounding", "bonding", "plating", "painting", "marking",
    "labeling", "packing", "packaging", "shipping", "handling",
    "processing", "monitoring", "recording", "reporting", "logging",
}


def sentences(text):
    out = []
    for para in re.split(r"\n\s*\n", text.strip()):
        para = " ".join(para.split())
        if para:
            out.extend(p.strip() for p in SENT_RE.split(para) if p.strip())
    return out


def lint(text, mode="procedure"):
    findings = []
    for s in sentences(text):
        words = WORD_RE.findall(s)
        limit = 20 if mode == "procedure" else 25
        if len(words) > limit:
            findings.append(("5.1" if mode == "procedure" else "6.3",
                             f"length={len(words)}>{limit}", s))
        if ";" in s:
            findings.append(("8.1", "semicolon", s))
        m = CONTRACTION_RE.search(s)
        if m:
            findings.append(("4.2", f"contraction={m.group(0)}", s))
        m = PERFECT_RE.search(s)
        if m:
            findings.append(("3.4", f"auxiliary={m.group(0)}", s))
        m = PASSIVE_RE.search(s)
        if m:
            findings.append(("3.6", f"passive={m.group(0)}", s))
        for m in ING_RE.finditer(s):
            w = m.group(1).lower()
            if w not in ING_ALLOW:
                findings.append(("3.5", f"-ing={w}", s))
                break
    # абзацы >6 предложений
    for para in re.split(r"\n\s*\n", text.strip()):
        n = len([s for s in SENT_RE.split(" ".join(para.split())) if WORD_RE.search(s)])
        if n > 6:
            findings.append(("6.6", f"paragraph_sentences={n}>6", para[:120]))
    return findings


CASES = [
    ("clean-1", "Open the valve. Stop the pump.", "procedure", set()),
    ("contraction", "Don't start the pump before the test.", "procedure", {"4.2"}),
    ("semicolon", "Start the pump; stop the pump.", "procedure", {"8.1"}),
    ("passive", "The valve was opened by the operator.", "procedure", {"3.6"}),
    ("perfect", "The operator has completed the procedure.", "procedure", {"3.4"}),
    ("long", "The operator must examine the complete assembly carefully before the test and record all values in the specified table for the quality report.", "procedure", {"5.1"}),
    ("ing", "Removing the cover releases the pressure.", "procedure", {"3.5"}),
    ("para", "One. Two. Three. Four. Five. Six. Seven.", "procedure", {"6.6"}),
]


def self_test():
    ok = 0
    for name, text, mode, expected in CASES:
        got = {f[0] for f in lint(text, mode)}
        # длинные предложения могут дать 5.1; для проверки учитываем ожидаемые
        passed = expected.issubset(got) if expected else not got
        if passed:
            ok += 1
        print(f"{name}\t{'PASS' if passed else 'FAIL'}\texpected={sorted(expected)}; got={sorted(got)}")
    print(f"self-test\t{ok}/{len(CASES)}\tunit-test линтера, не сертификация STE")
    return 0 if ok == len(CASES) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text-file")
    ap.add_argument("--mode", choices=("procedure", "descriptive"), default="procedure")
    ap.add_argument("--text")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    text = args.text or (open(args.text_file, encoding="utf-8").read() if args.text_file else "")
    if not text:
        ap.error("нужен --text-file, --text или --self-test")
    for rule, detail, s in lint(text, args.mode):
        print(f"{rule}\t{detail}\t{s[:160]}")


if __name__ == "__main__":
    main()
