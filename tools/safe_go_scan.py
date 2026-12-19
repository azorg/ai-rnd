#!/usr/bin/env python3
"""Детекторы безопасной разработки Go (research 0018, D-001..D-024).

  python3 tools/safe_go_scan.py --root . [--gate] [--json]
  python3 tools/safe_go_scan.py --self-test

Сканирует Go-исходники и CI/скрипты регулярными правилами. Это
облегчённый детектор (не замена SAST/gosec): `--gate` возвращает 1
только при находках уровня error; warning — кандидаты на ревью.
Исключения: vendor/, forked/, testdata/, templates/, build/, dist/,
bin/, tests/pilot/, *_test.go.
"""
import argparse
import fnmatch
import json
import os
import re
import sys
import tempfile

SKIP_DIRS = {".git", "vendor", "node_modules", "dist", "build", "bin",
             "forked", "testdata", "templates", "tests/pilot"}
GO_EXT = (".go",)
CI_NAMES = {"Makefile", "makefile", ".gitlab-ci.yml", "go.mod", "go.sum"}

# (id, class, severity, extensions/mode, regex, message)
RULES = [
 ("D-001", "C-01", "error", "go",
  r"os\.OpenFile\([^\n]*O_(?:CREATE|WRONLY|RDWR)(?![^\n]*O_NOFOLLOW)",
  "OpenFile с O_CREATE без O_NOFOLLOW (пути/симлинки)"),
 ("D-001w", "C-01", "warn", "go",
  r"\bos\.Create\(|Chmod\(0?[0-7]*(?:644|755)\)",
  "создание файла/права без явной проверки (ревью)"),
 ("D-004", "C-02", "warn", "go",
  r"make\(\[\][^,\n]+,\s*[A-Za-z_][A-Za-z0-9_]*\)|"
  r"\bint32\(|\buint32\(",
  "размер/приведение по переменной (проверить границы до аллокации)"),
 ("D-006", "C-03", "error", "go",
  r"InsecureSkipVerify\s*:\s*true",
  "InsecureSkipVerify=true (проверка TLS отключена)"),
 ("D-006w", "C-03", "warn", "go",
  r"CommonName\s*==|VerifyHostname\s*\(",
  "сравнение субъекта/имени (проверить цепочку/NameConstraints)"),
 ("D-008", "C-04", "error", "go",
  r'"math/rand"|\bmath/rand\b',
  "math/rand в продуктовом коде (для секретов нужен crypto/rand)"),
 ("D-008w", "C-04", "warn", "go",
  r'"crypto/(?:md5|sha1|des)"|\bmd5\.|\bsha1\.|\bdes\.New',
  "устаревший криптоалгоритм (проверить соответствие SPEC)"),
 ("D-010", "C-05", "warn", "go",
  r"\bunsafe\.|\buintptr\(|runtime\.SetFinalizer|runtime\.KeepAlive",
  "unsafe/uintptr/finalizer/KeepAlive — проверить ABI/GC"),
 ("D-012", "C-06", "warn", "go",
  r"\bgo func\(|time\.Sleep\(|sync\.(?:RW)?Mutex",
  "конкурентность/сон/замок — проверить владельца/таймаут"),
 ("D-014", "C-07", "error", "go",
  r"exec\.Command\(",
  "exec.Command без Context (нужен CommandContext/без shell)"),
 ("D-014w", "C-07", "warn", "go",
  r'"sh"\s*,\s*"-c"|/bin/sh|/bin/bash|\bosc\b|\bbidi\b',
  "shell/escape/терминальные последовательности — проверить санитайзинг"),
 ("D-020", "C-10", "error", "ci",
  r"@latest|curl[^\n]*\|\s*(?:sh|bash)|wget[^\n]*\|\s*(?:sh|bash)|"
  r"allow_failure\s*:\s*true",
  "CI/поставка: @latest, curl|sh, allow_failure=true"),
 ("D-020w", "C-10", "warn", "ci",
  r"\bxargs\b(?![^\n]*(?:-0|-d))|SAST_REQUIRE",
  "xargs без -0/-d или SAST_REQUIRE (проверить)"),
 ("D-022", "C-11", "error", "go",
  r"\b_\s*=\s*err\b|\b_\s*,\s*_\s*=",
  "игнорирование error (fail-open/проглатывание)"),
 ("D-022w", "C-11", "warn", "go",
  r"\bos\.Getenv\(|\bLookupEnv\(|if\s+err\s*==\s*nil\b",
  "конфигурация/обработка ошибок — проверить fail-closed"),
 ("D-024", "C-12", "warn", "go",
  r"for\s*\{\s*$|make\(chan\b|time\.NewTicker\(|sync\.WaitGroup",
  "ресурсы/очереди/горутины — проверить лимиты/таймаут/очистку"),
]
COMPILED = [(rid, cid, sev, mode, re.compile(rx, re.M), msg)
            for rid, cid, sev, mode, rx, msg in RULES]


def walk(root):
    out = []
    for base, dirs, files in os.walk(root):
        rel = os.path.relpath(base, root).replace(os.sep, "/")
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fn in files:
            p = os.path.join(base, fn)
            if fn.endswith(GO_EXT) and not fn.endswith("_test.go"):
                out.append((p, "go"))
            elif fn in CI_NAMES or fn.endswith(".sh"):
                out.append((p, "ci"))
    return sorted(out)


def scan_file(path, kind):
    try:
        text = open(path, encoding="utf-8", errors="ignore").read()
    except OSError:
        return []
    lines = text.splitlines()
    hits = []
    for rid, cid, sev, mode, rx, msg in COMPILED:
        if mode != kind:
            continue
        for i, line in enumerate(lines, 1):
            if rx.search(line):
                hits.append({"rule": rid, "class": cid, "severity": sev,
                             "file": path, "line": i, "message": msg})
    return hits


def scan(root):
    hits = []
    for path, kind in walk(root):
        hits.extend(scan_file(path, kind))
    return hits


def self_test():
    good = [
        "package x\nimport \"crypto/rand\"\nvar _ = rand.Reader\n",
        "package x\n// exec.Command in comment\n",
    ]
    bad = [
        "package x\nimport \"math/rand\"\nvar _ = rand.Int\n",
        "package x\nfunc f() { exec.Command(\"ls\") }\n",
        "package x\nimport \"crypto/tls\"\nvar c = tls.Config{InsecureSkipVerify: true}\n",
        "package x\nfunc f(err error) { _ = err }\n",
    ]
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "pkg"))
        for i, src in enumerate(good, 1):
            open(os.path.join(td, "pkg", f"good{i}.go"), "w").write(src)
        h = scan(td)
        assert not h, f"good flagged: {h}"
        for i, src in enumerate(bad, 1):
            open(os.path.join(td, "pkg", f"bad{i}.go"), "w").write(src)
        h = scan(td)
        ids = {x["rule"] for x in h}
        for need in ("D-008", "D-014", "D-006", "D-022"):
            assert need in ids, f"missing {need}: {ids}"
    print("safe-go-scan: self-test ok")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--gate", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    if not os.path.isdir(args.root):
        print(f"safe-go-scan: no directory {args.root}", file=sys.stderr)
        return 2
    hits = scan(args.root)
    if args.json:
        print(json.dumps(hits, ensure_ascii=False, indent=1))
    else:
        for x in hits:
            print(f"{x['file']}:{x['line']}: {x['rule']} "
                  f"[{x['class']}/{x['severity']}] {x['message']}")
        errs = sum(1 for x in hits if x["severity"] == "error")
        warns = len(hits) - errs
        print(f"safe-go-scan: findings={len(hits)} errors={errs} "
              f"warnings={warns}")
    if args.gate and any(x["severity"] == "error" for x in hits):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
