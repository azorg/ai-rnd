# ai-rnd — проверки комплекта (Linux: bash, python3, make).
.PHONY: brief anon deid-check safe-go-scan check links docs skills doc-metrics tools-check godocmd readme-gen readme-check readme-all audit-projects list hooks pre-check terms abbr change-check change-archive plan-check decisions evidence-check debt-check idea-check idea-pdf features-pdf md-list-check changelog-check qa-check code-docrefs eval-check pilot pilot-init pilot-eval pilot-status glossary-check norm-map-check backlog-check lessons-check tool-registry-check doc-ids-check doc-ids-fix doc-ids-suggest template-refs section-refs agent-review-check

gates: check
	@echo "gates: ok (ai-rnd)"

ci: check ## то же, что в CI: гейт + самоаудит (--strict)
	@./tools/ai-rnd-check.sh --strict .
	@echo "ci: ok"

hooks: ## git-хуки комплекта: commit-msg (§5.12.1) и размер (§5.11)
	@chmod +x templates/githooks/*
	@git config core.hooksPath templates/githooks
	@echo "hooks: core.hooksPath=templates/githooks"

.PHONY: ai-docs-check
ai-docs-check: ## verify numbered work documents and closure evidence
	@python3 tools/ai_docs_check.py --root .

check: ai-docs-check links skills docs terms abbr anon deid-check pre-check md-list-check changelog-check qa-check change-check plan-check decisions evidence-check debt-check backlog-check lessons-check tool-registry-check doc-ids-check idea-check doc-metrics trace-check tools-check glossary-check norm-map-check template-refs section-refs readme-check code-docrefs eval-check agent-review-check ## синтаксис скриптов + файлы + ссылки + скилы + документы + термины + README
	@for f in tools/*.sh templates/scripts/*.sh templates/githooks/*; do bash -n "$$f" && echo "ok: $$f"; done
	@for f in README.md FEATURES.md FEATURES.pdf AGENTS.md REGULATION.md COMPARISON.md \
	          playbooks/A-legacy-to-ai.md playbooks/B-improve-existing.md playbooks/C-greenfield.md \
	          playbooks/D-txt-to-md.md playbooks/E-changelog-migration.md \
	          playbooks/F-audit-and-harvest.md templates/audit-report.md \
	          templates/test-plan.md templates/CODEOWNERS \
	          checklists/audit.md \
	          templates/AGENTS.md templates/CODING-STANDARD.md templates/SPEC.md \
	          templates/IDEA.md templates/scripts/build-docs.sh \
          IDEA.md IDEA.pdf tools/idea_check.py tools/eval_check.py \
          eval/TASKS.tsv eval/README.md eval/SCORING.md eval/NOTES.md \
          tools/eval_pilot.py \
          playbooks/G-eval-effectiveness.md templates/eval-task.md \
          templates/eval-eval.md templates/eval-report.md templates/eval-note.md \
	          tools/doc-metrics.py tools/txt2md.py tools/md2txt.py \
	          tools/journal2md.py tools/trace.py \
	          templates/tracker-export.md templates/loop-prompt.md templates/qa-report.md templates/debt.md templates/TECH-DEBT.md tools/debt_check.py \
	          patterns/agent-loop.md patterns/adoption.md patterns/navigation.md \
	          agents/coord.sh templates/agents/README.md \
	          templates/scripts/gates.sh templates/scripts/arch-check.sh \
	          templates/scripts/itest.sh templates/scripts/sast-gate.sh \
	          templates/scripts/api-snapshot.sh templates/scripts/api-packages.txt \
	          templates/scripts/coverage-gate.sh templates/scripts/flake-probe.sh \
	          templates/scripts/quality-metrics.sh templates/scripts/checksums.sh \
	          templates/gitlab-ci.yml templates/acceptance.md \
	          templates/load-report.md \
	          templates/doc/ai/quality/SAST-EXCEPTIONS.tsv \
	          templates/TOOLS.md templates/GLOSSARY.md templates/NAVIGATION.md \
	          templates/SPEC-P-glossary.md templates/scripts/check-glossary.py \
	          templates/NORM-MAP.tsv templates/scripts/check-norm-map.py \
	          templates/SECURITY-ADVISORY.md templates/scripts/sbom.py \
	          templates/DEIDENTIFICATION.md templates/LESSONS.md checklists/deidentification.md \
	          templates/DEID-RELEASES.tsv templates/AGENT-REVIEW.md \
	          templates/doc/ai/quality/AGENT-REVIEW-BASELINE.tsv \
	          checklists/agent-development.md templates/scripts/index.sh templates/tools/idx/idx.py \
	          templates/scripts/secdev-check.py templates/scripts/safe-go-scan.py \
	          templates/doc/ai/quality/SAFE-GO-BASELINE.tsv \
	          checklists/agent-loop.md checklists/secure-development.md \
	          templates/githooks/commit-msg \
	          doc/ai/quality/DOC-WIDTH.tsv; do \
		[ -s "$$f" ] || { echo "missing: $$f" >&2; exit 1; }; done; echo "ok: files"
	@! grep -rInE 'BEGIN [A-Z ]*PRIVATE KEY|sk-[A-Za-z0-9]{16,}' \
		--exclude-dir=.git --exclude='*.enc' . && echo "ok: no plaintext secrets"
	@echo "check passed"

docs: ## проверить учтённость/актуальность документов
	@python3 tools/check-docs.py

skills: ## проверить frontmatter/размер/ссылки REQ в скилах
	@python3 tools/check-skills.py skills
	@python3 tools/check-skills.py --self-test

doc-export: ## экспорт рабочих документов в трекер (FILE=..., STYLE=jira|rfc|plain)
	@python3 tools/md2txt.py --style=$(or $(STYLE),jira) --verify --outdir=dist/tracker $(FILE)

doc-metrics: ## метрики документов: токены на 100 слов, ширина строк/ячеек (храповик)
	@python3 tools/doc-metrics.py --baseline=doc/ai/quality/DOC-WIDTH.tsv .

trace: ## перегенерировать матрицу трассировки (doc/ai/index/TRACE.txt)
	@python3 tools/trace.py --write

trace-check: ## гейт: матрица трассировки соответствует тегам spec:/origin:
	@python3 tools/trace.py

terms: ## терминология: запрещённые синонимы (§13.F.2, P-18)
	@python3 tools/check-terms.py .

abbr: ## сокращения: перечень ABBREVIATIONS.md полон (ABBR-01, P-18)
	@python3 tools/check-abbr.py .

brief: ## справка для первой реплики: TODO, долг, планы, аудиты, дефекты, ADR (§5.1)
	@bash templates/scripts/brief.sh .

anon: ## обезличивание комплекта: только открытые источники (ANON-02)
	@python3 tools/check-anon.py .

deid-check: ## обезличивание данных: self-test, реестр выпусков, оценка
	@python3 tools/check-anon.py --self-test
	@python3 tools/check-anon.py --release

safe-go-scan: ## детекторы безопасной разработки Go (research 0018; --gate)
	@python3 tools/safe_go_scan.py --root . --gate

pre-check: ## предкодовый контроль: AC -> тест-план -> тест (§5.3 Э3)
	@python3 tools/pre-check.py --check .

change-check: ## пакет изменения SPEC: proposal + delta + tasks
	@python3 tools/change_check.py --check

change-archive: ## архив пакета: make change-archive ID=CHG-0001
	@test -n "$(ID)" || { echo "change-archive: set ID=CHG-NNNN" >&2; exit 2; }
	@python3 tools/change_check.py --archive $(ID)

plan-check: ## DoR, волны и findings новых планов (0005+)
	@python3 tools/plan_check.py --check

decisions: ## открытые решения класса B по влиянию
	@python3 tools/decision_queue.py --brief

evidence-check: ## пакет доказательств: отпечатки и STALE
	@python3 tools/evidence.py check

debt-check: ## реестр техдолга: поля, статусы, сводка, красный флаг (§5.7)
	@python3 tools/debt_check.py --check --root .

md-list-check: ## список после абзаца без пустой строки (MD-01)
	@python3 tools/check-md-lists.py --check FEATURES.md IDEA.md

changelog-check: ## CHANGELOG.md: новые записи сверху (CL-01)
	@python3 tools/check_changelog_order.py --check CHANGELOG.md

qa-check: ## протоколы qa/: обязательные поля (QA-01)
	@python3 tools/protocol_check.py --check

idea-check: ## гейт: IDEA↔SPEC (структура, карта, отпечаток PDF)
	@python3 tools/idea_check.py --check --root .

eval-check: ## реестр eval: задачи, карточки, оценки, реестр
	@python3 tools/eval_check.py --check --root .

backlog-check: ## реестр backlog: поля, статусы, сводка, индекс (§5.14c)
	@python3 tools/backlog_check.py --check --root .

lessons-check: ## реестр уроков doc/ai/lessons: поля, статусы, сводка, индекс (§8.1)
	@python3 tools/lessons_check.py --check --root .
	@python3 tools/lessons_check.py --self-test

agent-review-check: ## записи ревью и ссылки на них (REGULATION §7.13)
	@python3 templates/scripts/check-agent-review.py --self-test
	@python3 templates/scripts/check-agent-review.py --records --root .

tool-registry-check: ## advisory check of appendix R
	@python3 tools/check_tool_registry.py --self-test
	@python3 tools/check_tool_registry.py

template-refs: ## ссылки шаблонов/чек-листов на поставляемые скрипты и цели make
	@python3 tools/check-template-refs.py --self-test
	@python3 tools/check-template-refs.py --root .

section-refs: ## ссылки §N.M внутри документа на его собственные разделы
	@python3 tools/check-section-refs.py --self-test
	@python3 tools/check-section-refs.py --root .

doc-ids-check: ## строгие ID документов doc/ai: реестр префиксов и ссылки (§4.2.1)
	@python3 tools/doc_ids.py --check --root . --baseline doc/ai/quality/DOC-IDS.tsv

doc-ids-fix: ## автофикс однозначных ссылок ID (ручная, не в check)
	@python3 tools/doc_ids.py --fix --root .

doc-ids-suggest: ## подозрительные голые номера без префикса
	@python3 tools/doc_ids.py --suggest --root .

TASK ?= T-001
MODE ?= treatment
RUN_ID ?= pilot1
STAGES ?= all
THINKING ?=

pilot: ## тестовый проект: make pilot TASK=T-001 [MODE=treatment] [RUN_ID=pilot1]
	@python3 tools/eval_pilot.py run --task $(TASK) --mode $(MODE) --run-id $(RUN_ID) --stages $(STAGES) $(if $(THINKING),--thinking $(THINKING),)

pilot-init: ## только создать игнорируемое рабочее место tests/pilot/<TASK>/<RUN_ID>
	@python3 tools/eval_pilot.py init --task $(TASK) --mode $(MODE) --run-id $(RUN_ID) $(if $(THINKING),--thinking $(THINKING),)

pilot-eval: ## независимая оценка прогона: STAGES=eval
	@python3 tools/eval_pilot.py run --task $(TASK) --mode $(MODE) --run-id $(RUN_ID) --stages eval $(if $(THINKING),--thinking $(THINKING),)

pilot-status: ## статус прогонов tests/pilot
	@python3 tools/eval_pilot.py status --task $(TASK)

idea-pdf: md-list-check ## IDEA.md -> IDEA.pdf (производный артефакт)
	@python3 tools/build_features.py --profile idea --src IDEA.md --out IDEA.pdf

features-pdf: md-list-check ## презентация: FEATURES.md -> FEATURES.pdf
	@python3 tools/build_features.py

norm-map-check: ## матрица применимости норм (шаблон + doc/SPEC)
	@python3 templates/scripts/check-norm-map.py --self-test
	@python3 templates/scripts/check-norm-map.py --file templates/NORM-MAP.tsv
	@python3 templates/scripts/check-norm-map.py --root .

glossary-check: ## заготовка глоссария: негативный self-test и машинный блок
	@python3 templates/scripts/check-glossary.py --self-test
	@python3 templates/scripts/check-glossary.py --validate templates/SPEC-P-glossary.md

tools-check: ## регрессионные тесты инструментов
	@python3 tools/test_md2txt.py
	@python3 tools/test_txt2md.py
	@python3 tools/test_gates.py
	@python3 templates/scripts/check-agent-review.py --self-test
	@python3 templates/scripts/check-regressions.py --self-test
	@python3 templates/scripts/check-regressions.py --check templates/KNOWN-REGRESSIONS.tsv
	@python3 tools/test_journal2md.py
	@python3 tools/trace.py --write >/dev/null
	@bash templates/scripts/check-external.sh --self-test
	@bash templates/scripts/code-docrefs.sh --self-test

code-docrefs: ## гейт: в коде комплекта нет ссылок на doc/ai (§6.12; conf — code-docrefs.conf)
	@bash templates/scripts/code-docrefs.sh --root .
	@bash tools/research/0011-precode-gate/run.sh --quiet
	@if command -v go >/dev/null 2>&1; then \
		( cd tools/godocmd && go vet ./... && go test ./... ); \
	else echo "skip: go not found (tools/godocmd)"; fi

godocmd: ## собрать генератор README (Go-пакеты) в bin/godocmd
	@mkdir -p bin
	@( cd tools/godocmd && go build -o ../../bin/godocmd . )
	@echo "built: bin/godocmd"

# README Go-пакетов: README.md — tools/godocmd, README.txt — go doc -all
# (REGULATION §2.8, CODING-STANDARD 10.6). В ai-rnd один Go-пакет —
# tools/godocmd (testdata — фикстуры, README не требуют).
readme-gen: ## перегенерировать README.md/README.txt Go-пакетов ai-rnd
	@$(MAKE) --no-print-directory godocmd
	@( cd tools/godocmd && ../../bin/godocmd -o README.md && go doc -all . >README.txt )
	@echo "readme: tools/godocmd (README.md, README.txt)"

readme-check: ## гейт: README.md/README.txt Go-пакетов соответствуют коду
	@test -x ./bin/godocmd || $(MAKE) --no-print-directory godocmd
	@( cd tools/godocmd && ../../bin/godocmd -o README.md -check )
	@( cd tools/godocmd && go doc -all . | cmp -s - README.txt ) || \
		{ echo "readme-check: tools/godocmd/README.txt устарел (make readme-gen)" >&2; exit 1; }
	@echo "readme-check: ok (tools/godocmd)"

links: ## проверить относительные ссылки в Markdown
	@python3 tools/check-links.py .

# Проекты-пилоты задаются снаружи: PUBLIC-комплект не знает чужих имён и
# путей. Пример: make audit-projects PROJECTS="$HOME/work/a $HOME/work/b"
PROJECTS ?=

audit-projects: ## аудит проектов-пилотов: PROJECTS="путь ..." (обязательно)
	@[ -n "$(PROJECTS)" ] || { \
		echo 'PROJECTS не задан. Пример:'; \
		echo '  make audit-projects PROJECTS="$$HOME/work/a $$HOME/work/b"'; exit 2; }
	@for p in $(PROJECTS); do \
		echo "=== $$p"; ./tools/ai-rnd-check.sh "$$p" || true; done

readme-all: ## гейт README.md/README.txt во всех проектах (PROJECTS=...)
	@for p in $(PROJECTS); do \
		[ -f "$$p/Makefile" ] || continue; \
		grep -q '^readme-check:' "$$p/Makefile" || { \
			echo "=== $$p: нет цели readme-check (пропущен)"; continue; }; \
		echo "=== $$p"; $(MAKE) --no-print-directory -C "$$p" readme-check || exit 1; done

list: ## состав комплекта
	@find . -type f -not -path './.git/*' | sort
