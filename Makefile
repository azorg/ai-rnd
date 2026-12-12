# ai-rnd — проверки комплекта (Linux: bash, python3, make).
.PHONY: check links docs skills audit-projects list

gates: check
	@echo "gates: ok (ai-rnd)"

check: links skills docs ## синтаксис скриптов + файлы + ссылки + скилы + документы
	@for f in tools/*.sh templates/scripts/*.sh; do bash -n "$$f" && echo "ok: $$f"; done
	@for f in README.md AGENTS.md REGULATION.md COMPARISON.md \
	          playbooks/A-legacy-to-ai.md playbooks/B-improve-existing.md playbooks/C-greenfield.md \
	          templates/AGENTS.md templates/CODING-STANDARD.md templates/SPEC.txt \
	          templates/IDEA.txt templates/scripts/build-docs.sh; do \
		[ -s "$$f" ] || { echo "missing: $$f" >&2; exit 1; }; done; echo "ok: files"
	@! grep -rInE 'BEGIN [A-Z ]*PRIVATE KEY|sk-[A-Za-z0-9]{16,}' \
		--exclude-dir=.git --exclude='*.enc' . && echo "ok: no plaintext secrets"
	@echo "check passed"

docs: ## проверить учтённость/актуальность документов
	@python3 tools/check-docs.py

skills: ## проверить frontmatter/размер скилов
	@python3 tools/check-skills.py skills

links: ## проверить относительные ссылки в Markdown
	@python3 tools/check-links.py .

audit-projects: ## аудит четырёх проектов (эвристика)
	@for p in "$(HOME)/work/пилот A-develop" "$(HOME)/work/пилот B" \
	          "$(HOME)/work/пилот C" "$(HOME)/work/cterm"; do \
		echo "=== $$p"; ./tools/ai-rnd-check.sh "$$p" || true; done

list: ## состав комплекта
	@find . -type f -not -path './.git/*' | sort
