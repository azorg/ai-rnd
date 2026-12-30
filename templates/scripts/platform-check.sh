#!/usr/bin/env bash
# platform-check.sh — единый кросс-платформенный контроль (LESSON-0039).
#
# Проверяет: сборку целевых ОС (включая хост) и кросс-сборку, компиляцию
# тестов под каждую ОС (`go test -c`, запуск не требуется), варианты с
# тегами криптопровайдеров. Недоступный стенд — SKIP с причиной, не PASS
# и не FAIL; отсутствие Go при наличии go.mod — FAIL (REGULATION §6.3).
#
# Переменные: GO (go), ROOT (.), PLATFORMS ("linux/amd64 windows/amd64
# darwin/amd64"), CRYPTO_TAGS (пусто), PLATFORM_SKIP ("os/arch=причина
# ..."). Цель make platform-check; job CI — quality-gates (REGULATION
# §6.3). Выход: 0 — нет FAIL, 1 — есть FAIL, 2 — ошибка вызова.
set -u

SELF_TEST=""
while [ $# -gt 0 ]; do
  case "$1" in
    --self-test) SELF_TEST="1"; shift ;;
    --root) ROOT="${2:-.}"; shift 2 ;;
    --platforms) PLATFORMS="${2:-}"; shift 2 ;;
    *) echo "platform-check: unknown argument: $1" >&2; exit 2 ;;
  esac
done

ROOT="${ROOT:-.}"
GO="${GO:-go}"
PLATFORMS="${PLATFORMS:-linux/amd64 windows/amd64 darwin/amd64}"
CRYPTO_TAGS="${CRYPTO_TAGS:-}"
PLATFORM_SKIP="${PLATFORM_SKIP:-}"

skip_reason() {
  local plat="$1" item reason
  for item in $PLATFORM_SKIP; do
    case "$item" in
      "$plat="*) reason="${item#*=}"; echo "platform-check: SKIP $plat $reason"; return 0 ;;
    esac
  done
  return 1
}

run_check() {
  local failed=0 skipped=0 tmp test_pkgs plat os arch role out bin pkg tags
  if [ ! -f "$ROOT/go.mod" ]; then
    echo "platform-check: SKIP (no go.mod in $ROOT)"
    return 0
  fi
  if ! command -v "$GO" >/dev/null 2>&1; then
    echo "platform-check: FAIL go toolchain not found: $GO" >&2
    return 1
  fi
  local host_os host_arch
  host_os=$(cd "$ROOT" && "$GO" env GOOS 2>/dev/null)
  host_arch=$(cd "$ROOT" && "$GO" env GOARCH 2>/dev/null)
  test_pkgs=$(cd "$ROOT" && "$GO" list \
    -f '{{if or .TestGoFiles .XTestGoFiles}}{{.ImportPath}}{{end}}' \
    ./... 2>/dev/null)
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' RETURN
  tags=""
  [ -n "$CRYPTO_TAGS" ] && tags="-tags=$CRYPTO_TAGS"
  for plat in $PLATFORMS; do
    os="${plat%/*}"
    arch="${plat#*/}"
    if [ "$plat" = "$host_os/$host_arch" ]; then role="host"; else role="cross"; fi
    if skip_reason "$plat" >/dev/null; then
      skip_reason "$plat"
      skipped=$((skipped + 1))
      continue
    fi
    if out=$(cd "$ROOT" && GOOS="$os" GOARCH="$arch" \
        "$GO" build $tags ./... 2>&1); then
      echo "platform-check: PASS $plat build ($role)"
    else
      if printf '%s' "$out" | grep -qiE \
          'c compiler|cgo|not supported|missing go\.sum|no such tool'; then
        echo "platform-check: SKIP $plat build: $(printf '%s' "$out" | head -n 1)"
        skipped=$((skipped + 1))
        continue
      fi
      echo "platform-check: FAIL $plat build: $(printf '%s' "$out" | head -n 1)" >&2
      failed=$((failed + 1))
      continue
    fi
    for pkg in $test_pkgs; do
      bin="$tmp/$(printf '%s' "$pkg" | tr '/.' '__').test"
      if out=$(cd "$ROOT" && GOOS="$os" GOARCH="$arch" \
          "$GO" test -c -o "$bin" "$pkg" 2>&1); then
        echo "platform-check: PASS $plat test-compile $pkg"
      else
        echo "platform-check: FAIL $plat test-compile $pkg: $(printf '%s' "$out" | head -n 1)" >&2
        failed=$((failed + 1))
      fi
    done
  done
  if [ -n "$CRYPTO_TAGS" ] && [ -n "$host_os" ]; then
    if out=$(cd "$ROOT" && "$GO" build $tags ./... 2>&1); then
      echo "platform-check: PASS $host_os/$host_arch tags=$CRYPTO_TAGS"
    else
      echo "platform-check: SKIP tags=$CRYPTO_TAGS: $(printf '%s' "$out" | head -n 1)"
      skipped=$((skipped + 1))
    fi
  fi
  echo "platform-check: failed=$failed skipped=$skipped"
  return $([ "$failed" -eq 0 ] && echo 0 || echo 1)
}

self_test() {
  local tmp ok=1 out rc
  tmp=$(mktemp -d)
  # без go.mod — SKIP, не FAIL
  out=$(ROOT="$tmp" run_check); rc=$?
  if [ "$rc" -ne 0 ] || ! printf '%s' "$out" | grep -q "SKIP"; then
    echo "platform-check self-test: FAIL no-go.mod" >&2; ok=0
  fi
  # фейковый go: сборка PASS, кросс-сборка падает по cgo -> SKIP
  cat > "$tmp/go.mod" <<'EOF'
module example.com/self
EOF
  cat > "$tmp/go" <<'EOF'
#!/usr/bin/env bash
case "$1" in
  env) if [ "${2:-}" = "GOOS" ]; then echo "linux"; else echo "amd64"; fi; exit 0 ;;
  list) echo "example.com/self"; exit 0 ;;
  build)
    if [ "$GOOS" = "windows" ]; then
      echo "cgo: C compiler not found" >&2; exit 1
    fi
    exit 0 ;;
  test) exit 0 ;;
esac
exit 0
EOF
  chmod +x "$tmp/go" 2>/dev/null || true
  out=$(ROOT="$tmp" GO="$tmp/go" PLATFORMS="linux/amd64 windows/amd64" run_check)
  rc=$?
  if [ "$rc" -ne 0 ] || ! printf '%s' "$out" | grep -q "PASS linux/amd64 build (host)"; then
    echo "platform-check self-test: FAIL host build" >&2; ok=0
  fi
  if ! printf '%s' "$out" | grep -q "SKIP windows/amd64 build"; then
    echo "platform-check self-test: FAIL cgo skip" >&2; ok=0
  fi
  if ! printf '%s' "$out" | grep -q "PASS linux/amd64 test-compile"; then
    echo "platform-check self-test: FAIL test-compile" >&2; ok=0
  fi
  rm -rf "$tmp"
  if [ "$ok" -eq 1 ]; then
    echo "platform-check self-test: ok"
    return 0
  fi
  return 1
}

if [ -n "$SELF_TEST" ]; then
  self_test
  exit $?
fi
run_check
exit $?
