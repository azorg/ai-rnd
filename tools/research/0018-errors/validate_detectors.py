#!/usr/bin/env python3
"""Проверка детекторов/гейтов research 0018 на пилоте (read-only).

  python3 tools/research/0018-errors/validate_detectors.py \
      --root /path/pilot --label P1 \
      --out doc/ai/research/artifacts/0018/detector-validation.tsv

Сканирует исходники Go/CI/тесты регулярными пробами (без изменения
пилота и без вывода текста кода); фиксирует только счётчики/вердикт.
Это проверка применимости паттерна на реальном коде, а не замена SAST.
"""
import argparse
import csv
import os
import re
import subprocess
import sys

SKIP = {".git", "vendor", "node_modules", "dist", "build", "bin",
        "forked", "tests/pilot"}
PROBES = [
 ("D-001", "C-01", "go", r"os\.Create\(|os\.OpenFile\(|MkdirTemp\(|"
  r"TempDir\(|filepath\.Join\(|EvalSymlinks\(|O_NOFOLLOW|Chmod\(0?[0-7]{3}"),
 ("D-004", "C-02", "go", r"make\(\[\][A-Za-z0-9_*]+\s*,\s*[A-Za-z_]|"
  r"\[[A-Za-z_][A-Za-z0-9_]*\s*:|math\.MaxInt|int32\(|uint32\("),
 ("D-006", "C-03", "go", r"InsecureSkipVerify|VerifyHostname|"
  r"ParseCertificate|KeyUsage|NameConstraints|@revoked|VerifyConnection|"
  r"CommonName"),
 ("D-008", "C-04", "go", r"math/rand|\brand\.(?:Int|Intn|Read|Float)|"
  r"crypto/rand|hmac\.|aes\.New|NewGCM|NewCipher"),
 ("D-010", "C-05", "go", r"unsafe\.|runtime\.KeepAlive|SetFinalizer|"
  r"uintptr|Sizeof|Offsetof"),
 ("D-012", "C-06", "go", r"go func|sync\.Mutex|sync\.RWMutex|"
  r"context\.Context|context\.With|time\.After|time\.NewTicker"),
 ("D-014", "C-07", "go", r"exec\.Command|sh -c|osc|OSC|CSI|paste|"
  r"Bidi|url\.Parse|http\.Get|http\.NewRequest"),
 ("D-020", "C-10", "ci", r"allow_failure|@latest|curl\s|wget\s|"
  r"SAST_REQUIRE|xargs\s"),
 ("D-022", "C-11", "go", r"_\s*=\s*err|err\s*:=\s*.*_|if\s+err\s*==\s*nil|"
  r"os\.Getenv|LookupEnv|fail-open|fail open"),
 ("D-024", "C-12", "go", r"for\s*\{|make\(chan|time\.Sleep|append\(|"
  r"sync\.WaitGroup|NewTicker|time\.NewTimer"),
]


def walk(root, exts, include_ci=False):
    out = []
    for base, dirs, files in os.walk(root):
        rel = os.path.relpath(base, root).replace(os.sep, "/")
        dirs[:] = [d for d in dirs if d not in SKIP
                   and not os.path.join(rel, d).replace(os.sep, "/")
                   .startswith(("vendor/", "tests/pilot/"))]
        for fn in files:
            p = os.path.join(base, fn)
            if include_ci and (fn in ("Makefile", ".gitlab-ci.yml", "go.mod")
                               or "/scripts/" in p.replace(os.sep, "/")
                               or fn.endswith(".sh")):
                out.append(p)
            elif not include_ci and fn.endswith(exts):
                out.append(p)
    return sorted(set(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    root = args.root
    go_files = walk(root, (".go",))
    test_files = [p for p in go_files if p.endswith("_test.go")]
    src_files = [p for p in go_files if not p.endswith("_test.go")]
    ci_files = walk(root, (), include_ci=True)
    rows = []
    for did, cid, scope, rx in PROBES:
        files = ci_files if scope == "ci" else src_files
        pat = re.compile(rx)
        hit_files, matches = 0, 0
        for p in files:
            try:
                t = open(p, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            n = len(pat.findall(t))
            if n:
                hit_files += 1
                matches += n
        verdict = "PATTERN_ACTIVE" if matches else "NO_HITS"
        rows.append((did, cid, args.label, scope, len(files), hit_files,
                     matches, verdict,
                     "регулярная проба; нужен SAST/ручной разбор"))
    # D-016: gitleaks, если доступен
    gl_bin = subprocess.run(["bash", "-lc", "command -v gitleaks"],
                            capture_output=True, text=True).stdout.strip()
    if gl_bin:
        import json
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tf:
            jf = tf.name
        res = subprocess.run([gl_bin, "detect", "--no-git", "--redact",
                              "--source", root, "-f", "json", "-r", jf],
                             capture_output=True, text=True, timeout=120)
        findings = 0
        try:
            data = json.load(open(jf, encoding="utf-8"))
            findings = len(data) if isinstance(data, list) else 0
        except Exception:
            pass
        rows.append(("D-016", "C-08", args.label, "go+ci", len(go_files),
                     0, findings, "GITLEAKS",
                     f"rc={res.returncode}; findings={findings}"))
    else:
        rows.append(("D-016", "C-08", args.label, "go+ci", len(go_files),
                     0, 0, "NEEDS_TOOL", "gitleaks не установлен"))
    # D-026/D-028: гейты/тесты
    mk = ""
    try:
        mk = open(os.path.join(root, "Makefile"), encoding="utf-8",
                  errors="ignore").read()
    except OSError:
        pass
    sast = ("sast-gate" in mk) or any("sast-gate" in open(
        p, encoding="utf-8", errors="ignore").read() for p in ci_files)
    rows.append(("D-026", "all", args.label, "ci", len(ci_files),
                 1 if sast else 0, 1 if sast else 0,
                 "GATE_PRESENT" if sast else "NO_HITS",
                 "make sast-gate/SAST_REQUIRE" if sast else "нет цели/скрипта"))
    rows.append(("D-028", "all", args.label, "tests", len(test_files),
                 len(test_files), len(test_files),
                 "TESTS_PRESENT" if test_files else "NO_HITS",
                 "go test ./... и регресс-тесты"))
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write("detector_id\tclass_id\tpilot\tscope\tfiles_scanned\t"
                 "files_hit\tmatches\tverdict\tnote\n")
        for r in rows:
            fh.write("\t".join(str(x).replace("\t", " ") for x in r) + "\n")
    print(f"validate: {args.label} detectors={len(rows)} "
          f"go_files={len(go_files)} src={len(src_files)} tests={len(test_files)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
