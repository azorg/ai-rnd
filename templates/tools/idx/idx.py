#!/usr/bin/env python3
"""idx.py — поисковый индекс по репозиторию (FTS5 + опционально векторы).

DEPRECATED 2026-12-22: замена — статические карты doc/ai/index/* и
индекс поставки we idx (REGULATION §7.5, patterns/navigation.md).

Заготовка для проекта: один файл SQLite вне git, быстрый поиск по коду и
документам, чтобы агент читал диапазон, а не весь файл.

Команды:
  index [--embed-cmd CMD] [--max-file-kb N]   пересобрать индекс
  search QUERY [-n N]                        полнотекстовый поиск
  vsearch QUERY [-n N]                       поиск по векторам (если есть)
  sym NAME                                   объявления/заголовки
  refs NAME                                  точные упоминания
  file PATH                                  чанки одного файла
  map [PREFIX]                               карта каталогов/пакетов
  stats                                      статистика и свежесть
  check                                      exit 1, если индекс устарел

Среда: текущая — Linux; Windows — через WSL/Git Bash (python3 + FTS5).
Векторы — через внешнюю
команду эмбеддинга (локальная модель), без обязательных зависимостей.
"""

import argparse
import array
import hashlib
import json
import math
import os
import re
import shlex
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time

SKIP_DIRS = {
    ".git", ".hg", ".svn", "vendor", "node_modules", "dist", "build",
    "target", "bin", "obj", "logs", "log", ".venv", "venv", "__pycache__",
    ".cache", ".idea", ".vscode", "coverage", "test-cover",
}
SKIP_EXT = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico", ".pdf",
    ".zip", ".gz", ".bz2", ".xz", ".7z", ".tar", ".rar", ".so", ".a",
    ".o", ".obj", ".exe", ".dll", ".dylib", ".class", ".jar", ".war",
    ".woff", ".woff2", ".ttf", ".otf", ".mp3", ".wav", ".mp4", ".mkv",
    ".db", ".sqlite", ".sqlite3", ".bin", ".dat", ".pyc", ".lock",
}
KIND = {
    ".go": "go", ".rs": "rust", ".c": "c", ".h": "c", ".cc": "cpp",
    ".cpp": "cpp", ".hpp": "cpp", ".py": "python", ".sh": "shell",
    ".bash": "shell", ".kt": "kotlin", ".java": "java", ".js": "js",
    ".ts": "ts", ".md": "doc", ".txt": "doc", ".yaml": "yaml",
    ".yml": "yaml", ".json": "json", ".toml": "toml", ".ini": "ini",
    ".vhd": "vhdl", ".vhdl": "vhdl", ".v": "verilog", ".sv": "verilog",
    ".kicad_pcb": "pcb", ".kicad_sch": "pcb", ".sql": "sql",
}
CHUNK_LINES = 40
OVERLAP = 5
MAX_DEFAULT_KB = 512

SECRET_PATTERNS = [
    (re.compile(r"-----BEGIN [^-]+-----.*?-----END [^-]+-----", re.S),
     "[redacted private key]"),
    (re.compile(r"\bsk-[A-Za-z0-9]{16,}\b"), "[redacted]"),
    (re.compile(r"(?i)\b(password|passwd|secret|token|api[_-]?key)\b"
                r"(\s*[:=]\s*)(\S+)"), r"\1\2[redacted]"),
]
SYMBOL_RE = re.compile(
    r"^\s*(?:func|type|const|var|class|def|struct|enum|module|package)\s+"
    r"(?:\([^)]*\)\s*)?([A-Za-z_][A-Za-z0-9_]*)"
)
HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*$")


def redact(text: str) -> str:
    for rx, repl in SECRET_PATTERNS:
        text = rx.sub(repl, text)
    return text


def kind_of(path: str) -> str:
    return KIND.get(os.path.splitext(path)[1].lower(), "text")


def is_binary(data: bytes) -> bool:
    return b"\x00" in data[:8192]


def git_commit(root: str) -> str:
    try:
        out = subprocess.run(["git", "-C", root, "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, check=True)
        return out.stdout.strip() or "no-git"
    except Exception:
        return "no-git"


def walk(root: str, exclude: set[str]):
    root_real = os.path.realpath(root)
    for dirpath, dirnames, filenames in os.walk(root):
        # Симлинки-каталоги не обходим и за пределы корня не выходим.
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in SKIP_DIRS and d not in exclude
            and not d.startswith(".cache")
            and not os.path.islink(os.path.join(dirpath, d)))
        for name in sorted(filenames):
            path = os.path.join(dirpath, name)
            if os.path.islink(path):
                continue
            real = os.path.realpath(path)
            try:
                if os.path.commonpath([root_real, real]) != root_real:
                    continue
            except ValueError:
                continue
            rel = os.path.relpath(path, root)
            ext = os.path.splitext(name)[1].lower()
            if ext in SKIP_EXT:
                continue
            yield path, rel


def chunks(lines: list[str]):
    n = len(lines)
    if n <= CHUNK_LINES:
        yield 1, n, lines
        return
    start = 0
    while start < n:
        end = min(start + CHUNK_LINES, n)
        yield start + 1, end, lines[start:end]
        if end >= n:
            break
        start = max(end - OVERLAP, start + 1)


def symbol_of(chunk: list[str]) -> str:
    for line in chunk:
        m = SYMBOL_RE.match(line)
        if m:
            return m.group(1)
    for line in chunk:
        m = HEADING_RE.match(line)
        if m:
            return m.group(1)[:80]
    return ""


def connect(db: str, create: bool = False) -> sqlite3.Connection:
    if create:
        os.makedirs(os.path.dirname(os.path.abspath(db)), exist_ok=True)
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    return con


SCHEMA = """
PRAGMA journal_mode=DELETE;
CREATE TABLE files(path TEXT PRIMARY KEY, kind TEXT, size INTEGER,
                   lines INTEGER, mtime REAL);
CREATE TABLE chunks(id INTEGER PRIMARY KEY, path TEXT, start INTEGER,
                    end INTEGER, kind TEXT, symbol TEXT, text TEXT);
CREATE VIRTUAL TABLE chunks_fts USING fts5(text, path, symbol,
                    tokenize='unicode61 remove_diacritics 2');
CREATE TABLE symbols(name TEXT, kind TEXT, path TEXT, line INTEGER,
                     signature TEXT);
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE vectors(chunk_id INTEGER PRIMARY KEY, dim INTEGER, vec BLOB);
"""


def read_regular_file(path: str, max_bytes: int) -> bytes | None:
    """Читает обычный файл через O_NOFOLLOW, не более max_bytes."""
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except OSError:
        return None
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size > max_bytes or st.st_size == 0:
            return None
        chunks_out = []
        left = max_bytes + 1
        while left > 0:
            chunk = os.read(fd, min(left, 1 << 20))
            if not chunk:
                break
            chunks_out.append(chunk)
            left -= len(chunk)
        data = b"".join(chunks_out)
        if len(data) > max_bytes:
            return None
        return data
    finally:
        os.close(fd)


def cmd_index(args) -> int:
    root = os.path.abspath(args.root)
    db = args.db
    if os.path.islink(db):
        print(f"index: refusing symlink db path: {db}", file=sys.stderr)
        return 2
    db_dir = os.path.dirname(os.path.abspath(db))
    os.makedirs(db_dir, mode=0o700, exist_ok=True)
    # Уникальный временный файл 0600: нет предсказуемого пути и гонки
    # (аналог исправлений локального индексатора).
    fd, tmp = tempfile.mkstemp(prefix=".idx-", suffix=".tmp", dir=db_dir)
    os.close(fd)
    os.chmod(tmp, 0o600)
    for suffix in ("", "-wal", "-shm", "-journal"):
        try:
            os.remove(db + suffix)
        except FileNotFoundError:
            pass
    try:
        con = connect(tmp, create=True)
    except Exception as exc:
        try:
            os.remove(tmp)
        except OSError:
            pass
        print(f"index: open temp db: {exc}", file=sys.stderr)
        return 2
    con.executescript(SCHEMA)
    max_kb = max(1, min(int(args.max_file_kb), 10240))
    max_bytes = max_kb * 1024
    files = chunks_n = symbols_n = skipped = vectors_n = 0
    emb = Embedder(args.embed_cmd) if args.embed_cmd else None
    for path, rel in walk(root, set(args.exclude or [])):
        try:
            st = os.lstat(path)
            if not stat.S_ISREG(st.st_mode) or st.st_size > max_bytes or st.st_size == 0:
                skipped += 1
                continue
            data = read_regular_file(path, max_bytes)
            if data is None:
                skipped += 1
                continue
        except OSError:
            skipped += 1
            continue
        if is_binary(data):
            skipped += 1
            continue
        try:
            text = data.decode("utf-8", errors="replace")
        except Exception:
            skipped += 1
            continue
        text = redact(text)
        lines = text.splitlines()
        con.execute("INSERT INTO files VALUES(?,?,?,?,?)",
                    (rel, kind_of(rel), len(data), len(lines), st.st_mtime))
        files += 1
        for start, end, chunk in chunks(lines):
            body = "\n".join(chunk)
            sym = symbol_of(chunk)
            cur = con.execute(
                "INSERT INTO chunks(path,start,end,kind,symbol,text) "
                "VALUES(?,?,?,?,?,?)",
                (rel, start, end, kind_of(rel), sym, body))
            cid = cur.lastrowid
            con.execute("INSERT INTO chunks_fts(rowid,text,path,symbol) "
                        "VALUES(?,?,?,?)", (cid, body, rel, sym))
            chunks_n += 1
            m = SYMBOL_RE.match(chunk[0]) if chunk else None
            if sym:
                con.execute("INSERT INTO symbols VALUES(?,?,?,?,?)",
                            (sym, kind_of(rel), rel, start, chunk[0][:200]))
                symbols_n += 1
            if emb:
                vec = emb.embed(body)
                if vec:
                    con.execute("INSERT INTO vectors VALUES(?,?,?)",
                                (cid, len(vec), array.array("f", vec).tobytes()))
                    vectors_n += 1
    meta = {
        "schema": "1", "root": root, "commit": git_commit(root),
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "files": str(files), "chunks": str(chunks_n), "symbols": str(symbols_n),
        "skipped": str(skipped), "vectors": str(vectors_n),
    }
    con.executemany("INSERT INTO meta VALUES(?,?)", meta.items())
    con.commit()
    con.close()
    os.chmod(tmp, 0o600)
    os.replace(tmp, db)
    os.chmod(db, 0o600)
    print(f"indexed: {files} files, {chunks_n} chunks, {symbols_n} symbols, "
          f"skipped {skipped} -> {db}")
    return 0


class Embedder:
    def __init__(self, cmd: str):
        self.cmd = cmd

    def embed(self, text: str):
        try:
            argv = shlex.split(self.cmd)
            if not argv:
                return None
            out = subprocess.run(argv, shell=False, input=text, text=True,
                                 capture_output=True, timeout=60)
            if out.returncode != 0 or len(out.stdout) > 4 << 20:
                return None
            raw = out.stdout.strip()
            data = json.loads(raw)
            if isinstance(data, dict):
                data = data.get("embedding") or data.get("vector")
            if not isinstance(data, list) or not data:
                return None
            return [float(x) for x in data]
        except Exception:
            return None


def fts_query(q: str) -> str:
    terms = [t for t in re.split(r"\s+", q.strip()) if t]
    terms = [t.replace('"', "") for t in terms]
    return " AND ".join(f'"{t}"*' for t in terms)


def cmd_search(args) -> int:
    con = connect(args.db)
    try:
        rows = con.execute(
            "SELECT c.path,c.start,c.end,c.kind,c.symbol,"
            " snippet(chunks_fts,0,'','','…',12) AS snip,"
            " bm25(chunks_fts,1.0,3.0,6.0) AS rank "
            "FROM chunks_fts JOIN chunks c ON c.id=chunks_fts.rowid "
            "WHERE chunks_fts MATCH ? ORDER BY rank LIMIT ?",
            (fts_query(args.query), clamp_n(args.n))).fetchall()
    except sqlite3.OperationalError:
        like = f"%{args.query}%"
        rows = con.execute(
            "SELECT path,start,end,kind,symbol,substr(text,1,160) AS snip,0 AS rank "
            "FROM chunks WHERE text LIKE ? OR path LIKE ? LIMIT ?",
            (like, like, clamp_n(args.n))).fetchall()
    return emit(rows, args)


def cmd_vsearch(args) -> int:
    con = connect(args.db)
    if not args.embed_cmd:
        print("vsearch: --embed-cmd is required", file=sys.stderr)
        return 2
    qv = Embedder(args.embed_cmd).embed(args.query)
    if not qv:
        print("vsearch: embedding failed", file=sys.stderr)
        return 2
    rows = []
    for r in con.execute(
            "SELECT c.path,c.start,c.end,c.kind,c.symbol,v.dim,v.vec "
            "FROM vectors v JOIN chunks c ON c.id=v.chunk_id"):
        vec = array.array("f")
        vec.frombytes(r["vec"])
        if len(vec) != len(qv):
            continue
        dot = sum(a * b for a, b in zip(qv, vec))
        na = math.sqrt(sum(a * a for a in qv))
        nb = math.sqrt(sum(b * b for b in vec))
        score = dot / (na * nb) if na and nb else 0.0
        rows.append((score, r["path"], r["start"], r["end"], r["kind"], r["symbol"]))
    rows.sort(reverse=True)
    out = rows[:args.n]
    if args.json:
        print(json.dumps([{"score": s, "path": p, "start": a, "end": b,
                           "kind": k, "symbol": y} for s, p, a, b, k, y in out],
                         ensure_ascii=False, indent=2))
    else:
        for s, p, a, b, k, y in out:
            print(f"{p}:{a}-{b}\t{y or '-'}\t{k}\t{s:.4f}")
    return 0


def cmd_sym(args) -> int:
    con = connect(args.db)
    rows = con.execute(
        "SELECT path,start,end,kind,symbol,substr(text,1,160) AS snip,0 AS rank "
        "FROM chunks WHERE symbol = ? OR symbol LIKE ? LIMIT ?",
        (args.name, args.name + "%", clamp_n(args.n))).fetchall()
    return emit(rows, args)


def cmd_refs(args) -> int:
    con = connect(args.db)
    rows = con.execute(
        "SELECT path,start,end,kind,symbol,substr(text,1,160) AS snip,0 AS rank "
        "FROM chunks WHERE text LIKE ? LIMIT ?",
        (f"%{args.name}%", clamp_n(args.n))).fetchall()
    return emit(rows, args)


def cmd_file(args) -> int:
    con = connect(args.db)
    rows = con.execute(
        "SELECT path,start,end,kind,symbol,substr(text,1,200) AS snip,0 AS rank "
        "FROM chunks WHERE path LIKE ? ORDER BY start LIMIT ?",
        (f"%{args.path}%", clamp_n(args.n))).fetchall()
    return emit(rows, args)


def cmd_map(args) -> int:
    con = connect(args.db)
    prefix = (args.prefix or "").strip("/")
    rows = con.execute(
        "SELECT path, COUNT(*) AS n, SUM(end-start+1) AS lines FROM chunks "
        "GROUP BY path ORDER BY path").fetchall()
    groups = {}
    for r in rows:
        p = r["path"]
        if prefix and not p.startswith(prefix):
            continue
        parts = p.split("/")
        key = "/".join(parts[:2]) if len(parts) > 1 else "(root)"
        if prefix:
            rel = p[len(prefix):].lstrip("/")
            key = rel.split("/")[0] if "/" in rel else "(root)"
        g = groups.setdefault(key, [0, 0])
        g[0] += 1
        g[1] += r["lines"] or 0
    for key in sorted(groups):
        n, lines = groups[key]
        print(f"{key:40s} {n:6d} files {lines:8d} lines")
    return 0


def cmd_stats(args) -> int:
    con = connect(args.db)
    meta = dict(con.execute("SELECT key,value FROM meta").fetchall())
    size = os.path.getsize(args.db)
    print(f"db: {args.db} ({size} bytes)")
    for k in ("root", "commit", "built_at", "files", "chunks", "symbols",
              "skipped", "vectors", "schema"):
        print(f"{k:10s} {meta.get(k, '-')}")
    return 0


def cmd_check(args) -> int:
    if not os.path.exists(args.db):
        print(f"index missing: {args.db}", file=sys.stderr)
        return 2
    con = connect(args.db)
    meta = dict(con.execute("SELECT key,value FROM meta").fetchall())
    cur = git_commit(args.root)
    built = meta.get("commit", "no-git")
    if cur != "no-git" and built != cur:
        print(f"index stale: built at {built}, HEAD {cur}", file=sys.stderr)
        return 1
    print(f"index ok: {built}")
    return 0


def clamp_n(v: int, default: int = 10) -> int:
    try:
        n = int(v)
    except (TypeError, ValueError):
        return default
    if n <= 0:
        return default
    return min(n, 100000)


def emit(rows, args) -> int:
    if args.json:
        print(json.dumps([dict(r) for r in rows], ensure_ascii=False, indent=2))
    else:
        for r in rows:
            sym = r["symbol"] or "-"
            print(f'{r["path"]}:{r["start"]}-{r["end"]}\t{sym}\t{r["kind"]}')
            snip = (r["snip"] or "").replace("\n", " ").strip()
            if snip:
                print(f"  {snip[:160]}")
    return 0


def add_common(sp):
    # SUPPRESS: не перетирать глобальные значения, если флаг не задан после команды
    sp.add_argument("--root", default=argparse.SUPPRESS)
    sp.add_argument("--db", default=argparse.SUPPRESS)
    sp.add_argument("--json", action="store_true", default=argparse.SUPPRESS)


def main() -> int:
    p = argparse.ArgumentParser(description="Репозиторный индекс (FTS5/векторы)")
    p.add_argument("--root", default=".")
    p.add_argument("--db", default=".cache/idx/index.db")
    p.add_argument("--json", action="store_true")
    sub = p.add_subparsers(dest="cmd", required=True)

    pi = sub.add_parser("index")
    add_common(pi)
    pi.add_argument("--embed-cmd")
    pi.add_argument("--max-file-kb", type=int, default=MAX_DEFAULT_KB)
    pi.add_argument("--exclude", action="append")
    pi.set_defaults(func=cmd_index)

    ps = sub.add_parser("search")
    add_common(ps)
    ps.add_argument("query")
    ps.add_argument("-n", type=int, default=10)
    ps.set_defaults(func=cmd_search)

    pv = sub.add_parser("vsearch")
    add_common(pv)
    pv.add_argument("query")
    pv.add_argument("-n", type=int, default=10)
    pv.add_argument("--embed-cmd")
    pv.set_defaults(func=cmd_vsearch)

    py = sub.add_parser("sym")
    add_common(py)
    py.add_argument("name")
    py.add_argument("-n", type=int, default=20)
    py.set_defaults(func=cmd_sym)

    pr = sub.add_parser("refs")
    add_common(pr)
    pr.add_argument("name")
    pr.add_argument("-n", type=int, default=20)
    pr.set_defaults(func=cmd_refs)

    pf = sub.add_parser("file")
    add_common(pf)
    pf.add_argument("path")
    pf.add_argument("-n", type=int, default=50)
    pf.set_defaults(func=cmd_file)

    pm = sub.add_parser("map")
    add_common(pm)
    pm.add_argument("prefix", nargs="?")
    pm.set_defaults(func=cmd_map)

    pst = sub.add_parser("stats")
    add_common(pst)
    pst.set_defaults(func=cmd_stats)
    pck = sub.add_parser("check")
    add_common(pck)
    pck.set_defaults(func=cmd_check)

    args = p.parse_args()
    args.root = os.path.abspath(args.root)
    if not os.path.isabs(args.db):
        args.db = os.path.join(args.root, args.db)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
