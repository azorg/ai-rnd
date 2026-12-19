#!/usr/bin/env python3
"""Text-only iterative loop for coders without native tool calling (CPU-модели).

Один шаг — один запрос к модели: на входе TASK.md, текущий logscale.go и
вывод дет-чекера (CHECK.txt), на выходе — полный Go-код в ```go-блоке.
Харнесс сам пишет файл и запускает check.py. Цикл до PASS или max-steps.

Запуск:
  python3 tools/eval_textloop.py --task T-000 --run-id textloop-ds-lite \
      --model deepseek-coder-v2-lite-instruct --max-steps 8 --timeout 900
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(os.path.dirname(ROOT), "ai-rnd-eval")
TASKS = os.path.join(ROOT, "eval", "TASKS.tsv")
COLS = ("id", "level", "domain", "stack", "title", "card", "eval",
        "status", "order")


def load_task(tid):
    for line in open(TASKS, encoding="utf-8"):
        if not line.strip() or line.startswith("#"):
            continue
        cells = line.rstrip("\n").split("\t")
        if len(cells) >= len(COLS) and cells[0] == tid:
            return dict(zip(COLS, cells[:len(COLS)]))
    raise SystemExit(f"textloop: no task {tid}")


def git(cwd, *args):
    return subprocess.run(["git", "-C", cwd] + list(args),
                          capture_output=True, text=True)


def init_workspace(run_dir, task):
    ws = os.path.join(run_dir, "workspace")
    if os.path.isdir(ws) and os.path.isfile(os.path.join(run_dir, "run.json")):
        return ws
    os.makedirs(ws, exist_ok=True)
    git(ws, "init", "-q", "-b", "main")
    git(ws, "config", "user.email", "eval-agent@example.local")
    git(ws, "config", "user.name", "eval-agent")
    os.makedirs(os.path.join(ws, "task"), exist_ok=True)
    shutil.copy2(os.path.join(ROOT, task["card"]),
                 os.path.join(ws, "task", "TASK.md"))
    open(os.path.join(ws, "go.mod"), "w", encoding="utf-8").write(
        "module logscale\n\ngo 1.22\n")
    open(os.path.join(ws, ".gitignore"), "w", encoding="utf-8").write(
        "/bin/\n/dist/\n*.out\nCHECK.txt\n")
    git(ws, "add", "-A")
    git(ws, "commit", "-qm", f"chore: init {task['id']} textloop baseline")
    return ws


def check_script(task):
    # eval/checks/<T000-logscale>/check.py — имя каталога из карточки
    d = os.path.basename(os.path.dirname(task["card"]))
    p = os.path.join(ROOT, "eval", "checks", d, "check.py")
    return p if os.path.isfile(p) else None


def run_check(task, ws, run_dir, n):
    script = check_script(task)
    if not script:
        return {"rc": 1, "out": "no checker"}
    p = subprocess.run([sys.executable, script, ws], capture_output=True,
                       text=True, timeout=900)
    out = (p.stdout or "") + (p.stderr or "")
    log = os.path.join(run_dir, "logs", f"check-{n}.txt")
    with open(log, "w", encoding="utf-8") as fh:
        fh.write(out)
    with open(os.path.join(ws, "CHECK.txt"), "w", encoding="utf-8") as fh:
        fh.write(out)
    return {"rc": p.returncode, "out": out, "log": log}


def extract_go(text):
    blocks = re.findall(r"```(?:go|golang)?\s*\n(.*?)```", text, re.S)
    cand = None
    for b in blocks:
        if "package logscale" in b:
            cand = b
            break
    if cand is None:
        m = re.search(r"(/[*][\s\S]*?\*/\s*|//[^\n]*\n)*package logscale\b[\s\S]*", text)
        if m:
            cand = m.group(0)
    if cand is None:
        return None
    # обрезать возможный хвост после закрывающей скобки пакета? оставить как есть
    return cand.strip() + "\n"


def ollama_chat(host, model, messages, num_ctx, timeout, temperature, think=None):
    body = {
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {
            "num_ctx": num_ctx,
            "temperature": temperature,
            "top_p": 0.95,
            "num_predict": 16384,
        },
    }
    if think is not None:
        body["think"] = think
    req = urllib.request.Request(
        host.rstrip("/") + "/api/chat",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_messages(task_text, code, check_out, step):
    sys_msg = (
        "You are an expert Go programmer. Return ONLY source code inside "
        "one ```go code block. No explanations, no markdown outside it."
    )
    parts = [
        "Implement the Go package `logscale` exactly per the contract below.",
        "",
        "=== TASK CONTRACT ===",
        task_text.strip(),
        "",
    ]
    if code:
        parts += [
            "=== CURRENT logscale.go ===", code.strip(), "",
        ]
    if check_out:
        parts += [
            "=== AUTOMATED CHECKER OUTPUT (F-lines) ===",
            check_out.strip(), "",
        ]
    parts += [
        f"Step {step}: output the COMPLETE corrected logscale.go source "
        "in one ```go block. Requirements: integer-only arithmetic in "
        "Encode/Decode, no math.Pow/math.Log2/float64 in Encode/Decode, "
        "all contract invariants, accurate gates "
        "eps_up <= 6.5% / mean <= 3.5%, eps_grid <= 6.5% / mean <= 6.5%, "
        "no external imports beyond stdlib, no new files. Fix every FAIL. "
        "Do NOT copy the current implementation if it fails the checks: "
        "redesign it from scratch so that the failing F-lines pass."
    ]
    return [{"role": "system", "content": sys_msg},
            {"role": "user", "content": "\n".join(parts)}]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", default="T-000")
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--max-steps", type=int, default=8)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--num-ctx", type=int, default=32768)
    ap.add_argument("--temperature", type=float, default=0.2)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--think-off", action="store_true")
    args = ap.parse_args(argv)
    task = load_task(args.task)
    run_dir = os.path.join(BASE, args.task, args.run_id)
    if os.path.isdir(run_dir) and args.force:
        shutil.rmtree(run_dir)
    os.makedirs(os.path.join(run_dir, "logs"), exist_ok=True)
    ws = init_workspace(run_dir, task)
    rj = os.path.join(run_dir, "run.json")
    if os.path.isfile(rj):
        run = json.load(open(rj, encoding="utf-8"))
    else:
        run = {"task": args.task, "mode": "baseline-textloop",
               "run_id": args.run_id, "provider": "ollama-text",
               "model": args.model, "created": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
               "totals": {"prompt_tokens": 0, "output_tokens": 0,
                          "wall_time_s": 0.0, "steps": 0},
               "stages": {}, "status": "initialized", "violations": []}
        json.dump(run, open(rj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    task_text = open(os.path.join(ws, "task", "TASK.md"), encoding="utf-8").read()
    max_steps = args.max_steps
    passed = False
    for step in range(1, max_steps + 1):
        n = len(run["stages"]) + 1
        chk = run_check(task, ws, run_dir, n)
        if chk["rc"] == 0:
            passed = True
            print(f"textloop: PASS (before step {step}): {chk['out'].strip().splitlines()[-1]}", flush=True)
            break
        code_path = os.path.join(ws, "logscale.go")
        code = open(code_path, encoding="utf-8").read() if os.path.isfile(code_path) else ""
        msgs = build_messages(task_text, code, chk["out"], step)
        with open(os.path.join(run_dir, "logs", f"step{n}.prompt.txt"), "w", encoding="utf-8") as fh:
            fh.write(msgs[-1]["content"])
        print(f"textloop: step{n} -> {args.model} ...", flush=True)
        t0 = time.time()
        err = ""
        resp = None
        try:
            resp = ollama_chat(args.host, args.model, msgs, args.num_ctx,
                               args.timeout, args.temperature,
                               False if args.think_off else None)
        except Exception as exc:  # noqa: BLE001
            err = f"{type(exc).__name__}: {exc}"
        elapsed = round(time.time() - t0, 1)
        text = (resp or {}).get("message", {}).get("content", "") or ""
        with open(os.path.join(run_dir, "logs", f"step{n}.response.txt"), "w", encoding="utf-8") as fh:
            fh.write(text)
        meta = {"step": step, "elapsed_s": elapsed, "error": err,
                "prompt_eval_count": (resp or {}).get("prompt_eval_count", 0),
                "eval_count": (resp or {}).get("eval_count", 0),
                "response_sha": hashlib.sha256(text.encode()).hexdigest()[:12],
                "done_reason": (resp or {}).get("done_reason", "")}
        if err or not text:
            meta["result"] = "error"
        else:
            go = extract_go(text)
            if go is None:
                meta["result"] = "no_code"
            else:
                old = open(code_path, encoding="utf-8").read() if os.path.isfile(code_path) else ""
                if go == old:
                    meta["result"] = "unchanged"
                else:
                    open(code_path, "w", encoding="utf-8").write(go)
                    meta["result"] = "written"
                    meta["code_sha"] = hashlib.sha256(go.encode()).hexdigest()[:12]
        run["totals"]["prompt_tokens"] += meta["prompt_eval_count"]
        run["totals"]["output_tokens"] += meta["eval_count"]
        run["totals"]["wall_time_s"] += elapsed
        run["totals"]["steps"] = n
        run["stages"][f"step{n:02d}"] = meta
        run["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        json.dump(run, open(rj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"  {meta['result']} elapsed={elapsed}s in={meta['prompt_eval_count']} out={meta['eval_count']} {err[:120]}", flush=True)
        if err and ("timed out" in err.lower() or "timeout" in err.lower()):
            run["status"] = "timeout"
            json.dump(run, open(rj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print("textloop: timeout; state saved", flush=True)
            return 1
    chk = run_check(task, ws, run_dir, len(run["stages"]) + 2)
    if chk["rc"] == 0:
        passed = True
    run["status"] = "done" if passed else "failed"
    run["final_check"] = chk["out"].strip().splitlines()[-1] if chk["out"].strip() else ""
    json.dump(run, open(rj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"textloop: {'PASS' if passed else 'FAIL'}: {run['final_check']}", flush=True)
    print(f"textloop: done {run_dir}", flush=True)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
