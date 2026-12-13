# Шаблон Makefile: единые цели для человека и агента.
# Заменить <...>, лишнее удалить. Текущая среда: Linux (bash, git, make,
# python3, go); Windows — WSL/Git Bash или аналоги.
# Цели не должны переписывать исходники: check только проверяет.

PROJECT   ?= <project>
VERSION   := $(shell cat VERSION.txt 2>/dev/null)
GO        ?= go
PY        ?= python3
IDX       ?= ./scripts/index.sh
DOCS      ?= ./scripts/build-docs.sh
MODULE    ?= example.com/<project>
GIT_HASH  := $(shell git rev-parse --short=7 HEAD 2>/dev/null)
DIRTY     := $(shell git diff --quiet 2>/dev/null || echo .dirty)
LDFLAGS   := -X $(MODULE)/version.Version=$(VERSION) \
             -X $(MODULE)/version.GitHash=$(GIT_HASH)$(DIRTY)

.PHONY: help check gates test build fmt-check fmt simplify vet lint test-race index index-check docs hooks clean readme readme-check check-external

help: ## эта справка
	@grep -E '^[a-z0-9_-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/\t/' | column -t -s "$$(printf '\t')"

check: fmt-check vet lint test index-check ## L0+L1, без записи
	@echo "check: ok ($(PROJECT) $(VERSION))"

gates: check ## полный локальный гейт (добавить L2/e2e)
	@echo "gates: ok"

test: ## unit-тесты + гейт реестра внешних модулей
	@$(GO) test ./...
	@$(MAKE) --no-print-directory check-external

# Реестр внешних модулей (REGULATION §2.10): pkg/EXTERNAL.md.
check-external: ## сверить go.mod с pkg/EXTERNAL.md
	@if [ -x scripts/check-external.sh ]; then scripts/check-external.sh; \
	elif [ -f go.mod ]; then echo "check-external: FAIL: no scripts/check-external.sh"; \
	  echo "  взять: <ai-rnd>/templates/scripts/check-external.sh"; exit 1; \
	else echo "check-external: SKIP (no go.mod)"; fi

build: ## сборка с версией и git hash (+<sha>)
	@mkdir -p bin
	@$(GO) build -trimpath -ldflags "$(LDFLAGS)" -o bin/$(PROJECT) ./cmd/$(PROJECT)

fmt-check: ## формат без перезаписи
	@test -z "$$(gofmt -l . 2>/dev/null)" || { echo "gofmt needed"; exit 1; }

fmt: ## формат с перезаписью (gofmt -w)
	@gofmt -l -w .

simplify: ## формат с упрощениями (gofmt -s -w)
	@gofmt -l -w -s .

vet: ## статический анализ
	@$(GO) vet ./...

lint: ## линтер Go (golangci-lint), если установлен
	@if command -v golangci-lint >/dev/null 2>&1; then \
		echo ">>> golangci-lint run ./..."; golangci-lint run ./...; \
	else echo "lint: SKIP (golangci-lint нет; обязателен прогон в CI)"; fi

test-race: ## тесты с детектором гонок
	@$(GO) test -race -count=1 ./...

index: ## пересобрать поисковый/векторный индекс
	@$(IDX) index

index-check: ## предупредить, если индекс устарел (не блокер)
	@[ -x "$(IDX)" ] && $(IDX) check || true

hooks: ## git-хуки: лимит размера commit/push (AI_RND_MAX_MB=16)
	@bash scripts/install-hooks.sh

# README пакетов из doc-комментариев (только stdlib, ai-rnd/tools/godocmd).
# Ссылки на исходники по умолчанию относительные (без хостинга).
# Пакетные флаги (-u, skip) — в godocmd.conf в корне проекта.
GODOCMD ?= godocmd
GODOCMD_LINKS ?= relative

readme: ## перегенерировать README.md всех пакетов
	@command -v $(GODOCMD) >/dev/null 2>&1 || { echo "no $(GODOCMD)"; exit 1; }
	@$(GODOCMD) -all -outdir . -only-existing -links $(GODOCMD_LINKS)

readme-check: ## гейт: README.md соответствует коду
	@command -v $(GODOCMD) >/dev/null 2>&1 || { echo "no $(GODOCMD)"; exit 1; }
	@$(GODOCMD) -all -outdir . -only-existing -links $(GODOCMD_LINKS) -check

docs: ## релизные документы TXT/ODT/PDF
	@[ -x "$(DOCS)" ] && $(DOCS) --formats txt,odt,pdf --book || \
		echo "docs: skip (no $(DOCS))"

clean: ## артефакты вне git
	@rm -rf bin dist .cache/idx
