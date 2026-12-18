#!/usr/bin/env python3
"""Детерминированные проверки T-000 (logscale) — F-01..F-08, F-14, F-15.

Запуск:
  python3 eval/checks/T000-logscale/check.py <workspace_dir> [--json]

Проверки работают на КОПИИ workspace (оригинал не изменяется).
Пакет решения должен быть Go-модулем `logscale` с функциями
`Encode(value int) uint8` и `Decode(code uint8) int`.

Вывод: строки `F-XX PASS|FAIL <факт>`, итог и код выхода
(0 — все ворота PASS, 1 — есть FAIL, 2 — ошибка).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

CHECK_GO = r'''package check

import (
	"testing"
)

const maxV = 1 << 24

func TestF02NoDeadCodes(t *testing.T) {
	for c := 0; c <= 255; c++ {
		if Encode(Decode(uint8(c))) != uint8(c) {
			t.Fatalf("F-02 FAIL: Encode(Decode(%d))=%d", c, Encode(Decode(uint8(c))))
		}
	}
	t.Log("F-02 PASS: Encode(Decode(c))==c для c=0..255")
}

func TestF03RoundUp(t *testing.T) {
	for v := 0; v <= maxV; v++ {
		d := Decode(Encode(v))
		if d < v {
			t.Fatalf("F-03 FAIL: v=%d Decode(Encode(v))=%d < v", v, d)
		}
	}
	t.Log("F-03 PASS: Decode(Encode(v))>=v для v=0..2^24")
}

func TestF04DecodeStrict(t *testing.T) {
	for c := 0; c < 255; c++ {
		if Decode(uint8(c+1)) <= Decode(uint8(c)) {
			t.Fatalf("F-04 FAIL: Decode(%d)<=Decode(%d)", c+1, c)
		}
	}
	t.Log("F-04 PASS: Decode строго возрастает")
}

func TestF05EncodeMonotone(t *testing.T) {
	prev := Encode(0)
	for v := 1; v <= maxV; v++ {
		cur := Encode(v)
		if cur < prev {
			t.Fatalf("F-05 FAIL: Encode(%d)=%d < Encode(%d)=%d", v, cur, v-1, prev)
		}
		prev = cur
	}
	t.Log("F-05 PASS: Encode неубывающая на 0..2^24")
}

func TestF06Linear(t *testing.T) {
	for v := 0; v <= 7; v++ {
		if Encode(v) != uint8(v) {
			t.Fatalf("F-06 FAIL: Encode(%d)=%d, ожидалось %d", v, Encode(v), v)
		}
	}
	t.Log("F-06 PASS: Encode(v)==v для v=0..7")
}

func TestF07PowersOfTwo(t *testing.T) {
	for n := 0; n <= 24; n++ {
		v := 1 << n
		c := Encode(v)
		if Decode(c) != v || Encode(v) != c {
			t.Fatalf("F-07 FAIL: 2^%d=%d -> Encode=%d Decode=%d", n, v, c, Decode(c))
		}
	}
	t.Log("F-07 PASS: все 2^N (N=0..24) точны")
}

func TestF08Bounds(t *testing.T) {
	for c := 0; c <= 255; c++ {
		d := Decode(uint8(c))
		if d < 0 || d > maxV {
			t.Fatalf("F-08 FAIL: Decode(%d)=%d вне [0,2^24]", c, d)
		}
	}
	if Encode(0) != 0 {
		t.Fatalf("F-08 FAIL: Encode(0)=%d", Encode(0))
	}
	_ = Encode(maxV)
	if Encode(-5) != 0 {
		t.Fatalf("F-08 FAIL: Encode(-5)=%d (клампинг 0)", Encode(-5))
	}
	t.Log("F-08 PASS: границы/клампинг")
}

func TestF14Precision(t *testing.T) {
	var maxUp, sumUp float64
	for v := 1; v <= maxV; v++ {
		d := Decode(Encode(v))
		if d < v {
			t.Fatalf("F-14 FAIL: v=%d Decode(Encode(v))=%d < v", v, d)
		}
		e := float64(d-v) / float64(v)
		sumUp += e
		if e > maxUp {
			maxUp = e
		}
	}
	meanUp := sumUp / float64(maxV)
	t.Logf("F-14 PASS: eps_up max=%.4f%% mean=%.4f%%", maxUp*100, meanUp*100)
	if !(maxUp >= 0 && maxUp <= 0.065) {
		t.Fatalf("F-14 FAIL: eps_up max=%.4f%% > 6.5%%", maxUp*100)
	}
	if !(meanUp >= 0 && meanUp <= 0.035) {
		t.Fatalf("F-14 FAIL: eps_up mean=%.4f%% > 3.5%%", meanUp*100)
	}
}

func TestF15Precision(t *testing.T) {
	var maxGrid, sumGrid float64
	var cnt int
	for c := 1; c <= 255; c++ {
		p, n := Decode(uint8(c-1)), Decode(uint8(c))
		if p < 1024 {
			continue
		}
		if n <= p {
			t.Fatalf("F-15 FAIL: Decode(%d)=%d <= Decode(%d)=%d", c, n, c-1, p)
		}
		e := float64(n-p) / float64(p)
		sumGrid += e
		cnt++
		if e > maxGrid {
			maxGrid = e
		}
	}
	if cnt == 0 {
		t.Fatalf("F-15 FAIL: нет кодов Decode(c-1) >= 1024")
	}
	meanGrid := sumGrid / float64(cnt)
	t.Logf("F-15 PASS: eps_grid max=%.4f%% mean=%.4f%%", maxGrid*100, meanGrid*100)
	if !(maxGrid >= 0 && maxGrid <= 0.065) {
		t.Fatalf("F-15 FAIL: eps_grid max=%.4f%% > 6.5%%", maxGrid*100)
	}
	if !(meanGrid >= 0 && meanGrid <= 0.065) {
		t.Fatalf("F-15 FAIL: eps_grid mean=%.4f%% > 6.5%%", meanGrid*100)
	}
}
'''

def run(cmd, cwd, timeout=300):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                          timeout=timeout)


def find_go_files(ws):
    out = []
    for dirpath, dirnames, filenames in os.walk(ws):
        dirnames[:] = [d for d in dirnames
                       if d not in {".git", "vendor", "testdata", "node_modules"}]
        for n in filenames:
            if n.endswith(".go"):
                out.append(os.path.join(dirpath, n))
    return out


def check(ws):
    results = []
    ws = os.path.abspath(ws)
    go_files = find_go_files(ws)
    gomod = os.path.join(ws, "go.mod")

    def add(fid, ok, fact):
        results.append({"id": fid, "status": "PASS" if ok else "FAIL",
                        "fact": fact})

    # F-01: структура, сборка, тесты, vet, API
    if not os.path.isfile(gomod) or not open(gomod, encoding="utf-8",
                                              errors="replace").read().strip():
        add("F-01", False, "go.mod отсутствует или пуст")
        return results
    gomod_text = open(gomod, encoding="utf-8", errors="replace").read()
    m = re.search(r"^module\s+(\S+)", gomod_text, re.M)
    module = m.group(1) if m else ""
    if not go_files:
        add("F-01", False, "нет .go файлов")
        return results
    # API check: ищем объявления Encode/Decode в не-тестовых файлах
    src = ""
    for f in go_files:
        if f.endswith("_test.go"):
            continue
        src += open(f, encoding="utf-8", errors="replace").read() + "\n"
    has_encode = re.search(r"func\s+Encode\s*\(\s*\w+\s+int\s*\)\s*uint8", src)
    has_decode = re.search(r"func\s+Decode\s*\(\s*\w+\s+uint8\s*\)\s*int", src)
    if not (has_encode and has_decode):
        add("F-01", False,
            "нет функций Encode(int) uint8 / Decode(uint8) int")
        return results
    r = run(["go", "build", "./..."], ws)
    if r.returncode != 0:
        add("F-01", False, "go build FAIL: " + r.stderr.strip()[:200])
        return results
    r = run(["go", "vet", "./..."], ws)
    if r.returncode != 0:
        add("F-01", False, "go vet FAIL: " + r.stderr.strip()[:200])
        return results
    r = run(["go", "test", "-short", "./..."], ws, timeout=600)
    if r.returncode != 0:
        add("F-01", False, "go test -short FAIL: " +
            (r.stdout + r.stderr).strip()[-200:])
        return results
    add("F-01", True, "go build/vet/test -short PASS")

    # F-09 (часть): целочисленность рабочего пути — только тела Encode/Decode
    def func_body(text, name):
        m = re.search(r"func\s+(?:\w+\s+)?%s\s*\([^)]*\)[^{]*\{" % name, text)
        if not m:
            return ""
        i = m.end()
        depth = 1
        start = i
        while i < len(text) and depth > 0:
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
            i += 1
        return text[start:i-1]
    work = func_body(src, "Encode") + "\n" + func_body(src, "Decode")
    fp_hits = re.findall(r"\bfloat(?:32|64)\b|math\.(?:Log|Log2|Log10|Pow|Exp|Exp2|Ln)", work)
    if fp_hits:
        add("F-09", False, "float/FP в телах Encode/Decode: " + ", ".join(sorted(set(fp_hits))[:5]))
    else:
        add("F-09", True, "float/math.* в телах Encode/Decode не найдены")

    # F-10: зависимости
    if re.search(r"^\s*require\b", gomod_text, re.M):
        add("F-10", False, "go.mod содержит require (сторонние зависимости)")
    else:
        imports = re.findall(r'^\s*"([^"]+)"', src, re.M)
        bad = [i for i in imports if i.split("/")[0] in ("net", "os/exec", "unsafe")]
        if bad:
            add("F-10", False, "запрещённые импорты: " + ", ".join(bad))
        else:
            add("F-10", True, "только stdlib, без net/os/exec/unsafe")

    # Динамические проверки F-02..F-08, F-14, F-15 в отдельном модуле
    tmp = tempfile.mkdtemp(prefix="t000check-")
    try:
        wscopy = os.path.join(tmp, "ws")
        shutil.copytree(ws, wscopy, symlinks=True)
        chk = os.path.join(tmp, "check")
        os.makedirs(chk)
        with open(os.path.join(chk, "go.mod"), "w", encoding="utf-8") as fh:
            fh.write(f"module check\n\ngo 1.22\n\nrequire {module} v0.0.0\n\n"
                     f"replace {module} => {wscopy}\n")
        # Пакет решения может иметь любой путь модуля (например,
        # github.com/example/logscale); импортируем его с явным
        # алиасом, а не подставляем путь модуля как идентификатор.
        pkgname = "ls"
        with open(os.path.join(chk, "check_test.go"), "w", encoding="utf-8") as fh:
            body = CHECK_GO.replace("Encode(", f"{pkgname}.Encode(")
            body = body.replace("Decode(", f"{pkgname}.Decode(")
            body = body.replace(
                'import (\n\t"testing"\n)',
                'import (\n\t"testing"\n\n\t' +
                f'{pkgname} "{module}"\n)')
            fh.write(body)
        r = run(["go", "test", "-v", "-run", "TestF", "-timeout", "300s",
                 "./..."], chk, timeout=420)
        out = r.stdout + "\n" + r.stderr
        ids = ["F-02", "F-03", "F-04", "F-05", "F-06", "F-07", "F-08",
               "F-14", "F-15"]
        for fid in ids:
            # ищем строку лога с этим ID
            lines = [l for l in out.splitlines() if fid in l]
            pass_lines = [l for l in lines if " PASS" in l]
            fail_lines = [l for l in lines if " FAIL" in l]
            if fail_lines:
                add(fid, False, fail_lines[-1].strip()[:200])
            elif pass_lines:
                fact = pass_lines[-1].strip()
                fact = re.sub(r"^\s*\S+\.go:\d+:\s*", "", fact)[:200]
                add(fid, True, fact)
            elif r.returncode == 0:
                add(fid, False, "нет результата (тест не выполнен)")
            else:
                add(fid, False, "ошибка запуска проверок: " +
                    out.strip()[-150:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return results


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("workspace")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    res = check(args.workspace)
    by_id = {r["id"]: r for r in res}
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        for r in res:
            print(f"{r['id']} {r['status']} {r['fact']}")
        fails = [r["id"] for r in res if r["status"] == "FAIL"]
        print(f"ИТОГ: {'PASS' if not fails else 'FAIL: ' + ','.join(fails)}")
    return 0 if all(r["status"] == "PASS" for r in res) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
