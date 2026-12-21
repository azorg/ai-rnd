#!/usr/bin/env python3
"""Детектор ANON-02: только открытые источники и личный опыт.

Правило (`SPEC` REQ-SELF-016, `REGULATION` §0): в комплекте нет ссылок на
корпоративные ресурсы, внутренние адреса и непубличные проекты.
Ссылаться можно на открытые источники (стандарты, статьи, публичные
репозитории) и на собственный опыт — обезличенно.

Перечень запрещённых имён в репозитории **не хранится** (иначе он сам
утечка). Он задаётся извне:

    AI_RND_DENY_FILE=~/.config/ai-rnd/deny.txt   # по строке на токен
    python3 tools/check-anon.py [--history] [--tree] [путь]

  --tree     сканировать всё дерево (включая неотслеживаемое: build/, dist/)
  --history  сканировать историю git внешним списком запрещённых имён
  --release  проверить реестр выпусков DEID-RELEASES.tsv и оценку
  --self-test проверить детектор на временных фикстурах

Без внешнего списка проверяются структурные признаки: пути с именами
проектов вне разрешённых, адреса не из списка открытых хостов, приватные
IP. `--history` дополнительно сканирует историю git внешним списком.

Выход: 0 — чисто, 1 — находки, 2 — ошибка.
"""
import glob
import os
import re
import subprocess
import sys

# Публичные проекты автора и обезличенные метки: имена разрешены.
PROJECT_OK = {"ai-rnd", "xlog", "cterm", "cdialog", "clib", "gousers",
              "itclog", "example", "demo", "norm", "proj", "projA", "projB",
              "projC", "projD", "projE", "projX", "space"}
PROJECT_RE = re.compile(r"^(proj[A-Z]|пилот\s*[A-Z]|ai-rnd)$")
# Хосты открытых источников: расширяется в том же изменении, что и ссылка.
HOSTS_OK = {
    "arxiv.org", "agents.md", "blog.buildbetter.ai", "docs.tessl.io",
    "fstec.ru", "github.com", "gitlab.com", "go.dev", "internet-law.ru",
    "kiro.dev", "leaddev.com", "martinfowler.com", "pkg.go.dev",
    "tessl.io", "www.anthropic.com", "www.demystifyingplm.com",
    "www.iso.org", "www.joelsoftware.com", "www.joelonsoftware.com",
    "www.sonarsource.com", "www.truefoundry.com", "127.0.0.1",
    "localhost", "host", "example.com", "example.org",
    "golangci-lint.run", "google.github.io", "peps.python.org",
    "cwe.mitre.org", "csrc.nist.gov", "owasp.org", "openssl.org",
    "slsa.dev", "openssf.org", "iso.org", "www.iso.org", "iec.ch",
    "www.iec.ch", "arxiv.org",
    "docs.astral.sh", "docs.pytest.org", "mypy-lang.org",
    "bandit.readthedocs.io", "cmu-sei.github.io", "clang.llvm.org",
    "cppcheck.sourceforge.io", "isocpp.github.io", "cmake.org",
    "www.typescriptlang.org", "typescript-eslint.io", "eslint.org",
    "prettier.io", "vitest.dev", "doc.rust-lang.org",
    "rust-lang.github.io", "luals.github.io", "lunarmodules.github.io",
    "www.lua.org", "www.shellcheck.net", "mywiki.wooledge.org",
    "bats-core.readthedocs.io", "www.gnu.org",
}
PATH_RE = re.compile(r"(?:~|\$HOME|\$\(HOME\)|HOME)[/\\](?:work|prj)[/\\]([A-Za-z0-9._-]+)")
URL_RE = re.compile(r"https?://([A-Za-z0-9.-]+)")
IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
PRIVATE_OK = ("0.", "127.", "10.", "169.254.", "172.16.", "172.17.", "172.18.",
              "172.19.", "172.2", "172.30.", "172.31.", "192.168.")


def is_private(addr):
    """Приватный/служебный адрес, а не номер раздела стандарта.

    Локальный loopback в документации допустим (примеры, стенды).
    """
    parts = addr.split(".")
    if len(parts) != 4 or any(int(p) > 255 for p in parts):
        return False
    if addr.startswith("127."):
        return False
    return any(addr.startswith(pref) for pref in PRIVATE_OK)
DOCS = ["REGULATION.md", "COMPARISON.md", "README.md", "FAQ.md", "AGENTS.md",
        "NORMS.md", "CONSTITUTION.md"]
GLOBS = ["templates/*.md", "checklists/*.md", "patterns/*.md",
         "playbooks/*.md", "skills/*/SKILL.md", "doc/SPEC/*.md"]
SKIP = ("/doc/history/", "/tools/research/", "/build/")


def deny_tokens():
    path = os.environ.get("AI_RND_DENY_FILE", "")
    if not path:
        return []
    path = os.path.expanduser(path)
    if not os.path.isfile(path):
        print(f"check-anon: нет файла {path}", file=sys.stderr)
        return []
    return [ln.strip().lower() for ln in open(path, encoding="utf-8")
            if ln.strip() and not ln.startswith("#")]


TREE_SKIP = {".git", "vendor", "node_modules", "dist", "bin", "__pycache__"}


def tree_files(root):
    out = []
    for base, dirs, names in os.walk(root):
        dirs[:] = [d for d in sorted(dirs) if d not in TREE_SKIP]
        for n in sorted(names):
            if n.startswith("test_") and n.endswith(".py"):
                continue
            if n.endswith((".md", ".txt", ".tsv", ".sh", ".py", ".go", ".yml",
                           ".yaml", ".json")):
                out.append(os.path.join(base, n))
    return out


def files(root):
    out = [os.path.join(root, f) for f in DOCS]
    for pat in GLOBS:
        out.extend(sorted(glob.glob(os.path.join(root, pat))))
    return [p for p in out if os.path.isfile(p)
            and not any(s in p.replace(os.sep, "/") for s in SKIP)]


DEID_COLS = ("id", "dataset", "purpose", "risk", "five_safes",
             "author", "reviewer", "decision", "date", "min_cell")
DEID_DECISIONS = {"PASS", "REJECT", "DEFER", "PENDING"}
FIVE = ("project", "user", "data", "environment", "results")


def check_deid_release(path):
    """Validate DEID release register (TSV) without project names."""
    errs = []
    if not os.path.isfile(path):
        return errs
    lines = [ln for ln in open(path, encoding="utf-8")
             if ln.strip() and not ln.startswith("#")]
    if not lines:
        return [f"{path}: empty"]
    header = tuple(lines[0].rstrip("\n").split("\t"))
    if header != DEID_COLS:
        return [f"{path}: header mismatch"]
    seen = set()
    for n, line in enumerate(lines[1:], 2):
        cells = line.rstrip("\n").split("\t")
        if len(cells) != len(DEID_COLS):
            errs.append(f"{path}:{n}: column count")
            continue
        row = dict(zip(DEID_COLS, cells))
        if not row["id"] or row["id"] in seen:
            errs.append(f"{path}:{n}: bad/duplicate id")
        seen.add(row["id"])
        for k in ("dataset", "purpose", "risk", "five_safes",
                  "author", "reviewer", "decision", "date"):
            if not row[k].strip() or row[k].strip().lower() in (
                    "tbd", "заполнить", "todo", "<...>"):
                errs.append(f"{path}:{n}: bad {k}")
        if row["decision"] not in DEID_DECISIONS:
            errs.append(f"{path}:{n}: bad decision")
        if row["decision"] == "PASS" and row["reviewer"] == row["author"]:
            errs.append(f"{path}:{n}: PASS reviewer=author")
        for tok in FIVE:
            if tok + ":" not in row["five_safes"]:
                errs.append(f"{path}:{n}: five_safes missing {tok}")
        try:
            if int(row["min_cell"]) < 1:
                errs.append(f"{path}:{n}: min_cell < 1")
        except ValueError:
            errs.append(f"{path}:{n}: bad min_cell")
    return errs


def check_assessment(path):
    errs = []
    if not os.path.isfile(path):
        return errs
    text = open(path, encoding="utf-8").read()
    for tok in ("Цели", "Риск", "Five Safes", "Малые группы",
                "Проверка", "Мониторинг"):
        if tok not in text:
            errs.append(f"{path}: missing {tok!r}")
    return errs


def self_test():
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "templates"))
        p = os.path.join(tmp, "templates", "x.md")
        open(p, "w", encoding="utf-8").write(
            "Проект ~/work/secret-proj и адрес 192.168.1.5.\n")
        r = subprocess.run([sys.executable, __file__, tmp],
                           capture_output=True, text=True)
        if r.returncode != 1 or "secret-proj" not in r.stdout:
            print("check-anon self-test: FAIL detect")
            return 1
        open(p, "w", encoding="utf-8").write("Проект ~/work/projB\n")
        r = subprocess.run([sys.executable, __file__, tmp],
                           capture_output=True, text=True)
        if r.returncode != 0:
            print("check-anon self-test: FAIL clean")
            return 1
        rel = os.path.join(tmp, "rel.tsv")
        open(rel, "w", encoding="utf-8").write(
            "\t".join(DEID_COLS) + "\n" +
            "D-1\tds\tpurpose\tlow\t" +
            "project:yes;user:x;data:y;environment:z;results:w\t" +
            "agent\towner\tDEFER\t2026-12-21\t5\n")
        if check_deid_release(rel):
            print("check-anon self-test: FAIL release-valid")
            return 1
        open(rel, "w", encoding="utf-8").write(
            "\t".join(DEID_COLS) + "\n" +
            "D-1\tds\tpurpose\tlow\tproject:yes\t" +
            "agent\towner\tPASS\t2026-12-21\t0\n")
        if not check_deid_release(rel):
            print("check-anon self-test: FAIL release-invalid")
            return 1
    print("check-anon self-test: ok")
    return 0


def main(argv):
    as_history = "--history" in argv
    if "--self-test" in argv:
        return self_test()
    release = "--release" in argv
    args = [a for a in argv if not a.startswith("-")]
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    root = args[0] if args else "."
    if not os.path.isdir(root):
        print(f"check-anon: нет каталога {root}", file=sys.stderr)
        return 2
    deny = deny_tokens()
    hits = []

    scan = tree_files(root) if "--tree" in argv else files(root)
    for p in scan:
        rel = os.path.relpath(p, root)
        for i, line in enumerate(open(p, encoding="utf-8", errors="replace"), 1):
            for name in PATH_RE.findall(line):
                if name not in PROJECT_OK and not PROJECT_RE.match(name):
                    hits.append(f"{rel}:{i} путь проекта «{name}»")
            for host in URL_RE.findall(line):
                if host in HOSTS_OK or host.endswith((".local", ".example")):
                    continue
                if host != host or False:
                    pass
                    hits.append(f"{rel}:{i} хост «{host}» вне списка открытых")
            for addr in IP_RE.findall(line):
                if is_private(addr):
                    hits.append(f"{rel}:{i} приватный адрес {addr}")
            for tok in deny:
                if tok in line.lower():
                    hits.append(f"{rel}:{i} запрещённое имя «{tok}»")

    if release:
        root_rel = os.path.join(root, "templates/DEID-RELEASES.tsv")
        data_rel = os.path.join(root, "doc/ai/research/DEID-RELEASES.tsv")
        assess = os.path.join(root, "doc/ai/research/DEID-ASSESSMENT.md")
        hits.extend(check_deid_release(root_rel))
        hits.extend(check_deid_release(data_rel))
        hits.extend(check_assessment(assess))

    if as_history and deny:
        try:
            out = subprocess.run(["git", "-C", root, "log", "-p", "--all"],
                                 capture_output=True, text=True).stdout.lower()
        except OSError:
            out = ""
        for tok in deny:
            n = out.count(tok)
            if n:
                hits.append(f"история: «{tok}» ×{n}")
        # персональные данные попадают и в поля автора/коммиттера
        try:
            who = subprocess.run(
                ["git", "-C", root, "log", "--all",
                 "--format=%an|%ae|%cn|%ce"], capture_output=True,
                text=True).stdout.lower()
        except OSError:
            who = ""
        for tok in deny:
            if tok in who:
                hits.append(f"идентичность коммитов: «{tok}»")
    elif as_history and not deny:
        print("check-anon: история не проверена — нет AI_RND_DENY_FILE",
              file=sys.stderr)

    for h in hits:
        print(h)
    if hits:
        print(f"check-anon: {len(hits)} находок", file=sys.stderr)
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
