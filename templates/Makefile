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
SECDEV    ?= ./scripts/secdev-check.py
SAFEGO    ?= ./scripts/safe-go-scan.py
SBOM      ?= ./scripts/sbom.py
REGRESSIONS ?= doc/ai/quality/KNOWN-REGRESSIONS.tsv
SAFEGO_BASE ?= doc/ai/quality/SAFE-GO-BASELINE.tsv
MODULE    ?= example.com/<project>
GIT_HASH  := $(shell git rev-parse --short=7 HEAD 2>/dev/null)
DIRTY     := $(shell git diff --quiet 2>/dev/null || echo .dirty)
LDFLAGS   := -X $(MODULE)/version.Version=$(VERSION) \
             -X $(MODULE)/version.GitHash=$(GIT_HASH)$(DIRTY)

# Комплект ai-rnd: генераторы README пакетов (REGULATION §2.8).
AI_RND    ?= $(HOME)/work/ai-rnd

PHONY_OK=1
.PHONY: help brief check gates gates-fast gates-full gates-night test build fmt-check fmt simplify vet lint test-race index index-check docs hooks clean readme readme-check check-external arch-check itest sast-gate sast-update contracts contracts-check metrics checksums sbom sbom-check release-check regressions-check code-docrefs idea-check idea-pdf debt-check backlog-check lessons-check tool-registry-check doc-ids-check doc-ids-fix doc-ids-suggest glossary-check norm-map-check secdev-check safe-go-scan audit-check agent-review-check platform-check skills-check quality-gates

help: ## эта справка
	@grep -E '^[a-z0-9_-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/\t/' | column -t -s "$$(printf '\t')"

brief: ## справка: TODO, долг, планы, аудиты, дефекты, ADR (§5.1)
	@bash scripts/brief.sh .

.PHONY: ai-docs-check
ai-docs-check: ## verify numbered work documents and closure evidence
	@python3 "$(AI_RND)/tools/ai_docs_check.py" --root .

# Порядок проверок: prerequisite слева блокирует правые при провале —
# диагностический провал prerequisite скрывает рецепт. Длительные цели
# (cve-scan, itest, mutation) в check не входят, а запускаются отдельно.
check: ai-docs-check audit-check agent-review-check fmt-check vet lint test index-check readme-check plan-check change-check evidence-check debt-check backlog-check lessons-check tool-registry-check doc-ids-check idea-check code-docrefs glossary-check norm-map-check secdev-check safe-go-scan ## L0+L1, без записи
	@echo "check: ok ($(PROJECT) $(VERSION))"

audit-check: ## согласованность карточек аудита и закрытия (шаблон)
	@if [ -f scripts/audit-check.py ]; then \
		$(PY) scripts/audit-check.py --self-test; \
		$(PY) scripts/audit-check.py --check --root .; \
	else echo "audit-check: SKIP (no scripts/audit-check.py)"; fi

agent-review-check: ## записи ревью и ссылки на них (REGULATION §7.13)
	@if [ -f scripts/check-agent-review.py ]; then \
		$(PY) scripts/check-agent-review.py --self-test; \
		if [ -f doc/ai/quality/AGENT-REVIEW-BASELINE.tsv ]; then \
			$(PY) scripts/check-agent-review.py --records --require --root . \
				--baseline doc/ai/quality/AGENT-REVIEW-BASELINE.tsv; \
		else \
			$(PY) scripts/check-agent-review.py --records --require --root .; \
		fi; \
	else echo "agent-review-check: SKIP (no scripts/check-agent-review.py)"; fi

platform-check: ## кросс-платформенный контроль: сборки, тесты, теги
	@if [ -f scripts/platform-check.sh ]; then \
		bash scripts/platform-check.sh --root .; \
	else echo "platform-check: SKIP (no scripts/platform-check.sh)"; fi

skills-check: ## скилы: frontmatter, ссылки REQ, самотест
	@if [ -d skills ] && [ -f "$(AI_RND)/tools/check-skills.py" ]; then \
		$(PY) "$(AI_RND)/tools/check-skills.py" skills; \
		$(PY) "$(AI_RND)/tools/check-skills.py" --self-test; \
	else echo "skills-check: SKIP (no skills or tool)"; fi

quality-gates: ## обязательные процессные гейты перед тяжёлыми стадиями
	@$(MAKE) -f $(lastword $(MAKEFILE_LIST)) audit-check agent-review-check \
		doc-ids-check plan-check secdev-check change-check \
		glossary-check skills-check platform-check
	@echo "quality-gates: ok"

plan-check: ## DoR, волны и findings планов (если есть каталог)
	@if [ -d doc/ai/plans ] && [ -f "$(AI_RND)/tools/plan_check.py" ]; then \
		python3 "$(AI_RND)/tools/plan_check.py" --check --root .; \
	else echo "plan-check: SKIP"; fi

change-archive: ## архив пакета: make change-archive ID=CHG-0001
	@test -n "$(ID)" || { echo "change-archive: set ID=CHG-NNNN" >&2; exit 2; }
	@python3 "$(AI_RND)/tools/change_check.py" --archive "$(ID)" --root .

change-check: ## пакеты изменения SPEC (если есть каталог)
	@if [ -d doc/ai/changes ] && [ -f "$(AI_RND)/tools/change_check.py" ]; then \
		python3 "$(AI_RND)/tools/change_check.py" --check --root .; \
	else echo "change-check: SKIP"; fi

decisions: ## очередь решений класса B
	@if [ -f doc/ai/quality/DECISION-QUEUE.tsv ] && [ -f "$(AI_RND)/tools/decision_queue.py" ]; then \
		python3 "$(AI_RND)/tools/decision_queue.py" --brief --root .; \
	else echo "decisions: SKIP"; fi

evidence-check: ## доказательства и STALE
	@if [ -f doc/ai/quality/EVIDENCE.tsv ] && [ -f "$(AI_RND)/tools/evidence.py" ]; then \
		python3 "$(AI_RND)/tools/evidence.py" check --root .; \
	else echo "evidence-check: SKIP"; fi

changelog-check: ## CHANGELOG.md: новые записи сверху (CL-01)
	@if [ -f CHANGELOG.md ] && [ -f "$(AI_RND)/tools/check_changelog_order.py" ]; then \
		python3 "$(AI_RND)/tools/check_changelog_order.py" --check CHANGELOG.md; \
	else echo "changelog-check: SKIP"; fi

qa-check: ## протоколы qa/: обязательные поля (QA-01)
	@if [ -d doc/ai/qa ] && [ -f "$(AI_RND)/tools/protocol_check.py" ]; then \
		python3 "$(AI_RND)/tools/protocol_check.py" --check --root .; \
	else echo "qa-check: SKIP"; fi

debt-check: ## реестр техдолга: поля, статусы, сводка, красный флаг (§5.7)
	@if [ -f doc/ai/debt/TECH-DEBT.md ] && [ -f "$(AI_RND)/tools/debt_check.py" ]; then \
		python3 "$(AI_RND)/tools/debt_check.py" --check --root .; \
	elif [ -f doc/ai/debt/TECH-DEBT.md ]; then echo "debt-check: SKIP (no ai-rnd tool)"; fi

backlog-check: ## реестр backlog: поля, статусы, сводка, индекс (§5.14c)
	@if [ -d doc/ai/backlog ]; then \
		if [ -f "$(AI_RND)/tools/backlog_check.py" ]; then \
			$(PY) "$(AI_RND)/tools/backlog_check.py" --check --root .; \
		else echo "backlog-check: SKIP (no ai-rnd tool)"; fi; \
	else echo "backlog-check: SKIP (no doc/ai/backlog)"; fi

lessons-check: ## реестр уроков doc/ai/lessons: поля, статусы, сводка, индекс (§8.1)
	@if [ -d doc/ai/lessons ]; then \
		if [ -f "$(AI_RND)/tools/lessons_check.py" ]; then \
			$(PY) "$(AI_RND)/tools/lessons_check.py" --check --root .; \
		else echo "lessons-check: SKIP (no ai-rnd tool)"; fi; \
	else echo "lessons-check: SKIP (no doc/ai/lessons)"; fi

tool-registry-check: ## advisory check of appendix R
	@if [ -f "$(AI_RND)/tools/check_tool_registry.py" ]; then \
		$(PY) "$(AI_RND)/tools/check_tool_registry.py"; \
	else echo "tool-registry: SKIP (no ai-rnd tool)"; fi

template-refs: ## ссылки шаблонов на поставляемые скрипты/цели (§5.13)
	@if [ -f "$(AI_RND)/tools/check-template-refs.py" ]; then \
		$(PY) "$(AI_RND)/tools/check-template-refs.py" --root .; \
	else echo "template-refs: SKIP (no ai-rnd tool)"; fi

section-refs: ## ссылки §N.M внутри документа на его разделы (§4.8)
	@if [ -f "$(AI_RND)/tools/check-section-refs.py" ]; then \
		$(PY) "$(AI_RND)/tools/check-section-refs.py" --root .; \
	else echo "section-refs: SKIP (no ai-rnd tool)"; fi

doc-ids-check: ## строгие ID документов doc/ai (§4.2.1)
	@if [ -d doc/ai ]; then \
		if [ -f "$(AI_RND)/tools/doc_ids.py" ]; then \
			$(PY) "$(AI_RND)/tools/doc_ids.py" --check --root .; \
		else echo "doc-ids-check: SKIP (no ai-rnd tool)"; fi; \
	else echo "doc-ids-check: SKIP (no doc/ai)"; fi

doc-ids-fix: ## автофикс однозначных ссылок ID (ручная)
	@if [ -d doc/ai ] && [ -f "$(AI_RND)/tools/doc_ids.py" ]; then \
		$(PY) "$(AI_RND)/tools/doc_ids.py" --fix --root .; \
	else echo "doc-ids-fix: SKIP"; fi

doc-ids-suggest: ## подозрительные голые номера
	@if [ -d doc/ai ] && [ -f "$(AI_RND)/tools/doc_ids.py" ]; then \
		$(PY) "$(AI_RND)/tools/doc_ids.py" --suggest --root .; \
	else echo "doc-ids-suggest: SKIP"; fi

idea-check: ## IDEA↔SPEC: принципы, карта, отпечаток PDF
	@if [ -f IDEA.md ]; then \
		if [ -f "$(AI_RND)/tools/idea_check.py" ]; then \
			python3 "$(AI_RND)/tools/idea_check.py" --check --root .; \
		else echo "idea-check: FAIL: нет $(AI_RND)/tools/idea_check.py"; exit 1; fi; \
	else echo "idea-check: SKIP (no root IDEA.md)"; fi

idea-pdf: ## IDEA.md -> IDEA.pdf (производный артефакт)
	@if [ -f IDEA.md ]; then \
		python3 "$(AI_RND)/tools/build_features.py" --profile idea \
			--src IDEA.md --out IDEA.pdf; \
	else echo "idea-pdf: SKIP (no root IDEA.md)"; fi

norm-map-check: ## матрица применимости норм (SPEC-J, NORM-MAP.tsv)
	@if [ -f scripts/check-norm-map.py ]; then \
		$(PY) scripts/check-norm-map.py --self-test; \
		$(PY) scripts/check-norm-map.py --root .; \
	else echo "norm-map-check: SKIP (no scripts/check-norm-map.py)"; fi

glossary-check: ## глоссарий RU/EN: гейт жаргонизмов + негативный самотест
	@if [ -f scripts/check-glossary.py ] && { [ -f doc/SPEC/SPEC-P-glossary.md ] || [ -f doc/SPEC/P.glossary.md ]; }; then \
		python3 scripts/check-glossary.py --root . --self-test; \
	elif [ -f doc/SPEC/SPEC-P-glossary.md ] || [ -f doc/SPEC/P.glossary.md ]; then \
		echo "glossary-check: FAIL: нет scripts/check-glossary.py (взять templates/scripts/check-glossary.py)" >&2; exit 1; \
	else echo "glossary-check: SKIP (глоссарий ещё не создан)"; fi

secdev-check: ## требования безопасной разработки (SPEC-F/J, чек-лист, скилы)
	@if [ -f "$(SECDEV)" ]; then $(PY) "$(SECDEV)" --root .; \
	else echo "secdev-check: SKIP (no $(SECDEV))"; fi

safe-go-scan: ## детекторы безопасного Go с базой-храповиком
	@if [ -f "$(SAFEGO)" ]; then \
		$(PY) "$(SAFEGO)" --self-test; \
		$(PY) "$(SAFEGO)" --root . --gate --baseline="$(SAFEGO_BASE)"; \
	else echo "safe-go-scan: SKIP (no $(SAFEGO))"; fi

gates: check sbom-check ## полный локальный гейт (быстрый; см. gates-full/night)
	@echo "gates: ok"

# Уровни гейта (REGULATION §6.3): состав целей один, время разное.
gates-fast: ## секунды: формат, статика, unit
	@bash scripts/gates.sh fast

gates-full: ## минуты: статика + race + интеграция + SAST + границы
	@bash scripts/gates.sh full

gates-night: ## часы: полный набор, fuzz/mutation/нагрузка
	@bash scripts/gates.sh night

# Архитектурные границы (REGULATION §6.2): правила в ARCH-RULES.tsv.
arch-check: ## гейт архитектурных границ
	@bash scripts/arch-check.sh

# Интеграционные наборы (REGULATION §6.5): tests/itest/<suite>.sh
itest: ## интеграционный набор (SUITE=smoke)
	@bash scripts/itest.sh $(or $(SUITE),smoke)

# Секреты и SAST (REGULATION §6.4, §6.9): база в doc/ai/quality.
sast-gate: ## скан секретов + SAST против базы
	@bash scripts/sast-gate.sh

sast-update: ## осознанно обновить базу SAST (отдельный коммит)
	@bash scripts/sast-gate.sh --update

# Снимок контрактов (REGULATION §4.6): публичный API под гейтом.
contracts:
	@bash scripts/api-snapshot.sh --write

contracts-check:
	@bash scripts/api-snapshot.sh

# Покрытие и флейки (REGULATION §6.4, §6.5).
mutation: ## мутационный прогон (L4), база — doc/ai/quality
	@scripts/mutation.sh

ui-inventory: ## инвентарь UI: есть файл и колонки (PR-23)
	@test -f UI-INVENTORY.tsv || { echo "ui-inventory: нет UI-INVENTORY.tsv"; exit 1; }
	@awk -F'\t' '!/^#/ && NF && NF!=6 {print "ui-inventory: ожидается 6 колонок: " NR; bad=1} END{exit bad}' UI-INVENTORY.tsv
	@echo "ui-inventory: ok"

confdocs-check: ## реестр настроек: ключ есть в коде (PR-26)
	@test -f CONFIGS.tsv || { echo "confdocs-check: нет CONFIGS.tsv"; exit 1; }
	@awk -F'\t' '!/^#/ && NF && NF!=4 {print "confdocs-check: ожидается 4 колонки: " NR; bad=1} END{exit bad}' CONFIGS.tsv
	@echo "confdocs-check: ok"

coverage:
	@bash scripts/coverage-gate.sh

coverage-update:
	@bash scripts/coverage-gate.sh --update

flakes:
	@bash scripts/flake-probe.sh 3

# SDD-гейт одной целью (REGULATION §4.6): границы + контракты + трассировка.
sdd-check: arch-check contracts-check trace-check

# Метрики и артефакты (REGULATION §10, §5.9).
metrics: ## дописать строку метрик в историю
	@bash scripts/quality-metrics.sh

checksums: ## суммы и подпись артефактов dist/
	@bash scripts/checksums.sh sign $(or $(DIST),dist)

sbom: ## сформировать SBOM (CycloneDX-like JSON)
	@if [ -f "$(SBOM)" ]; then $(PY) "$(SBOM)" --root . --out $(or $(SBOM_OUT),dist/sbom.json); \
	else echo "sbom: SKIP (no $(SBOM))"; fi

sbom-check: ## проверить актуальность SBOM
	@if [ -f "$(SBOM)" ]; then $(PY) "$(SBOM)" --root . --out $(or $(SBOM_OUT),dist/sbom.json) --check; \
	else echo "sbom-check: SKIP (no $(SBOM))"; fi

regressions-check: ## реестр известных регрессий (если есть)
	@if [ -f "$(REGRESSIONS)" ] && [ -f scripts/check-regressions.py ]; then \
		$(PY) scripts/check-regressions.py --check "$(REGRESSIONS)"; \
	elif [ -f "$(REGRESSIONS)" ]; then \
		echo "regressions-check: FAIL: no scripts/check-regressions.py" >&2; exit 1; \
	else echo "regressions-check: SKIP (no $(REGRESSIONS))"; fi

release-check: check sbom-check regressions-check ## предполётная проверка выпуска
	@if [ -f scripts/checksums.sh ]; then \
		CHECKSUMS=$(or $(DIST),dist)/CHECKSUMS.txt bash scripts/checksums.sh check $(or $(DIST),dist); \
	else echo "release-check: SKIP (no checksums.sh)"; fi

test: ## unit-тесты + гейт реестра внешних модулей
	@$(GO) test ./...
	@$(MAKE) --no-print-directory check-external

# Цели e2e/PTY: путь к бинарнику и артефактам передавать абсолютным
# (`$(CURDIR)/...`) или резолвить от корня репозитория — `go test ./e2e`
# запускается с cwd пакета и относительный путь ищет не там.

# Реестр внешних модулей (REGULATION §2.10): pkg/EXTERNAL.md.
check-external: ## сверить go.mod с pkg/EXTERNAL.md
	@if [ -x scripts/check-external.sh ]; then scripts/check-external.sh; \
	elif [ -f go.mod ]; then echo "check-external: FAIL: no scripts/check-external.sh"; \
	  echo "  взять: <ai-rnd>/templates/scripts/check-external.sh"; exit 1; \
	else echo "check-external: SKIP (no go.mod)"; fi

code-docrefs: ## гейт: в коде продукта нет ссылок на doc/ai (REGULATION §6.12, КС 10.7)
	@if [ -x scripts/code-docrefs.sh ]; then scripts/code-docrefs.sh; \
	else echo "code-docrefs: FAIL: no scripts/code-docrefs.sh"; \
	  echo "  взять: <ai-rnd>/templates/scripts/code-docrefs.sh"; exit 1; fi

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

# DEPRECATED 2026-12-22: замена — `we idx` и статические карты
# (REGULATION §7.5, templates/NAVIGATION.md). Цели оставлены как fallback.
index: ## пересобрать поисковый/векторный индекс (DEPRECATED: we idx)
	@$(IDX) index

# `make index` перегенерирует карты и может обновить храповики
# (DOC-WIDTH/docs-baseline): просматривайте их отдельно от смысловых правок.
index-check: ## проверить свежесть индекса (DEPRECATED: we idx check)
	@[ -x "$(IDX)" ] && $(IDX) check || true

hooks: ## git-хуки: формат коммита (commit-msg), лимит размера
	@bash scripts/install-hooks.sh

# README пакетов из doc-комментариев (REGULATION §2.8, CODING-STANDARD 10.6).
# README.md — ai-rnd/tools/godocmd (только stdlib, без хостинга в ссылках),
# README.txt — `go doc -all` (tools/readme-txt.sh). Оба файла генерируемые:
# руками не правятся, свежесть проверяет `make readme-check`.
# Исключения (рукописные README, форки, архив) — godocmd.conf в корне.
GODOCMD ?= $(AI_RND)/bin/godocmd
GODOCMD_LINKS ?= relative
READMES ?= $(AI_RND)/tools/readme-txt.sh

readme: ## перегенерировать README.md и README.txt всех пакетов
	@test -x "$(GODOCMD)" || { echo "no $(GODOCMD): make -C $(AI_RND) godocmd"; exit 1; }
	@$(GODOCMD) -all -outdir . -links $(GODOCMD_LINKS)
	@bash "$(READMES)" .

readme-check: ## гейт: README.md/README.txt соответствуют коду
	@test -x "$(GODOCMD)" || { echo "no $(GODOCMD): make -C $(AI_RND) godocmd"; exit 1; }
	@$(GODOCMD) -all -outdir . -links $(GODOCMD_LINKS) -check
	@bash "$(READMES)" --check .

docs: ## релизные документы TXT/ODT/PDF
	@[ -x "$(DOCS)" ] && $(DOCS) --formats txt,odt,pdf --book || \
		echo "docs: skip (no $(DOCS))"

clean: ## артефакты вне git
	@rm -rf bin dist .cache/idx
