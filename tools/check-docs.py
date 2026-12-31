#!/usr/bin/env python3
"""Проверка учтённости/актуальности документов ai-rnd."""
import os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
need = [
 'README.md','FEATURES.md','FEATURES.pdf','AGENTS.md','REGULATION.md','COMPARISON.md','TODO.md','PLAN.md',
 'VERSION.txt','AGENT-LOG.md','doc/SPEC/SPEC.md','IDEA.md','IDEA.pdf','doc/SPEC/README.md',
 'doc/ai/README.md','doc/ai/STATE.md','doc/ai/DOCS-INVENTORY.txt','doc/ai/debt/README.md','tools/debt_check.py','templates/debt.md','templates/TECH-DEBT.md','doc/ai/plans/0005.plan-analog-adoption.md','doc/ai/plans/0005.findings.md','doc/ai/changes/README.md','doc/ai/quality/DECISION-QUEUE.tsv','doc/ai/quality/EVIDENCE.tsv',
 'doc/ai/plans/README.md','doc/ai/plans/0001.plan-dogfooding.md',
 'doc/ai/plans/0002.plan-txt-to-md.md','doc/ai/adr/README.md',
 'doc/ai/quality/DOC-WIDTH.tsv','playbooks/D-txt-to-md.md',
 'templates/tracker-export.md','pilot/2026-12-13-txt-migration.md',
 'patterns/agent-loop.md','templates/loop-prompt.md','checklists/agent-loop.md',
 'playbooks/F-audit-and-harvest.md','templates/audit-report.md','checklists/audit.md',
 'doc/ai/research/0003.agent-loop-failures.md','doc/ai/research/0004.pilot-a-borrowings.md',
 'templates/qa-report.md',
 'doc/ai/bugs/README.md','doc/ai/debt/TECH-DEBT.md',
 'doc/ai/quality/DECISIONS.md','doc/history/README.md',
 'eval/README.md','eval/SCORING.md','eval/TASKS.tsv','eval/NOTES.md',
 'playbooks/G-eval-effectiveness.md','templates/eval-task.md',
 'templates/eval-eval.md','templates/eval-report.md',
 'templates/eval-note.md',
 'templates/NORM-MAP.tsv','templates/scripts/check-norm-map.py',
 'templates/SECURITY-ADVISORY.md','templates/scripts/sbom.py',
 'templates/DEIDENTIFICATION.md','checklists/deidentification.md',
 'templates/DEID-RELEASES.tsv',
 'templates/AGENT-REVIEW.md','checklists/agent-development.md',
 'templates/doc/ai/quality/AGENT-REVIEW-BASELINE.tsv',
 'doc/ai/quality/LESSONS.md','templates/LESSONS.md',
 'patterns/navigation.md','patterns/ai-review.md','checklists/ai-review.md',
 'templates/KNOWN-REGRESSIONS.tsv','templates/scripts/check-regressions.py',
 'templates/backlog.md','templates/backlog-README.md','tools/backlog_check.py',
 'templates/lesson.md','templates/lessons-README.md','tools/lessons_check.py',
 'templates/scripts/pin-tools.py',
 'templates/doc/ai/quality/AI-DOCS.tsv',
 'templates/TOOL-REGISTRY.md',
 'tools/check-template-refs.py',
 'doc/ai/lessons/README.md',
 'templates/DOC-IDS.tsv','tools/doc_ids.py',
 'templates/AUDIT-FINDINGS.tsv','templates/audit-finding.md',
 'templates/scripts/audit-check.py','templates/scripts/platform-check.sh',
 'templates/pilot-lessons.md',
 'doc/ai/lessons/0039.audit-quality-gates.md',
 'pilot/2026-12-30-closed-pilot-audit-quality-lessons.md',
]
bad=[]
for f in need:
    if not os.path.isfile(f) or os.path.getsize(f)==0:
        bad.append(f'missing: {f}')
inv = open('doc/ai/DOCS-INVENTORY.txt', encoding='utf-8').read()
for f in need:
    if f not in inv:
        bad.append(f'inventory: no {f}')
version = open('VERSION.txt', encoding='utf-8').read().strip()
readme = open('README.md', encoding='utf-8').read()
if version not in readme:
    bad.append(f'README: no version {version}')
spec = open('doc/SPEC/SPEC.md', encoding='utf-8').read()
if version not in spec:
    bad.append(f'SPEC: no version {version}')
for legacy_idea in ('doc/SPEC/IDEA.md','doc/SPEC/IDEA.pdf'):
    if os.path.exists(legacy_idea):
        bad.append(f'stale IDEA location: {legacy_idea} (use root IDEA.md/IDEA.pdf)')
for root_file in ('SPEC.txt','IDEA.txt'):
    if os.path.exists(root_file):
        bad.append(f'stale root: {root_file}')
reg = open('REGULATION.md', encoding='utf-8').read()
tpl = open('templates/SPEC-N-doc-tree.md', encoding='utf-8').read()
if 'Все файлы — артефакты SPEC' not in reg:
    bad.append('REGULATION: missing norm all-files-artifacts')
if '5b. Исключения фантомных файлов' not in tpl or 'REQ-DOC-013' not in tpl:
    bad.append('templates/SPEC-N: missing phantom-exceptions/REQ-DOC-013')
pa = open('playbooks/A-legacy-to-ai.md', encoding='utf-8').read()
if 'A3.0. Восстановление SPEC из исторических артефактов и go doc' not in pa:
    bad.append('playbook A: missing A3.0 spec recovery')
if not os.path.isfile('templates/CONTRADICTIONS.md'):
    bad.append('templates/CONTRADICTIONS.md missing')
if 'реестр противоречий' not in reg:
    bad.append('REGULATION: missing contradiction register rule')
if 'Инвентарь ВСЕХ артефактов репозитория' not in pa:
    bad.append('playbook A: missing all-artifacts inventory step')
if 'инвентарь ВСЕХ артефактов репозитория' not in reg:
    bad.append('REGULATION: missing all-artifacts inventory rule')
if 'Остаток» в любом документе' not in open('REGULATION.md', encoding='utf-8').read():
    bad.append('REGULATION: missing residual-only-unattainable rule')
if 'Остаток допустим ТОЛЬКО' not in open('templates/bug.md', encoding='utf-8').read():
    bad.append('templates/bug.md: missing residual-only-unattainable rule')
if 'Остаток допустим только' not in open('templates/external-audit-report.md', encoding='utf-8').read():
    bad.append('templates/external-audit-report.md: missing residual-only-unattainable rule')
if 'Внутренний аудит всех ошибок' not in open('REGULATION.md', encoding='utf-8').read():
    bad.append('REGULATION: missing internal-audit-all-errors rule')
if 'Внутренний аудит всех найденных ошибок' not in open('templates/SPEC-F-security.md', encoding='utf-8').read():
    bad.append('templates/SPEC-F: missing internal audit section')
if 'Мера предотвращения класса' not in open('templates/bug.md', encoding='utf-8').read():
    bad.append('templates/bug.md: missing error-class prevention field')
if not os.path.isfile('checklists/secure-development.md'):
    bad.append('missing checklists/secure-development.md')
if 'Doxygen' not in pa or 'rustdoc' not in pa or 'docstrings' not in pa or 'JSDoc' not in pa:
    bad.append('playbook A: missing language doc notations table')
for kw in ('Расширения стандартов (RFC+)', 'Граница research/SPEC', 'TODO.md вместо last-plan'):
    if kw not in pa:
        bad.append(f'playbook A: missing rule {kw!r}')
if 'RFC+' not in reg or 'Производные требования ОКР/research' not in reg:
    bad.append('REGULATION: missing RFC+/research boundary rules')
sd = open('templates/SPEC-D-interfaces.md', encoding='utf-8').read()
if 'Расширения протоколов (RFC+)' not in sd:
    bad.append('templates/SPEC-D: missing RFC+ extensions section')
if '`TODO.md` (корень и подпроекты)' not in tpl:
    bad.append('templates/SPEC-N: missing TODO.md root/subproject row')
if 'Doxygen' not in reg:
    bad.append('REGULATION: missing language doc notations rule')
# req/validation/security/skills/base (research 0018)
spec = open('doc/SPEC/SPEC.md', encoding='utf-8').read()
for req in ('REQ-SELF-018', 'REQ-SELF-019', 'REQ-SELF-020',
            'REQ-SELF-021', 'REQ-SELF-022', 'REQ-SELF-023', 'REQ-SELF-024', 'AC-SELF-7'):
    if req not in spec:
        bad.append(f'SPEC: missing {req}')
sf = open('templates/SPEC-F-security.md', encoding='utf-8').read()
for kw in ('Safety, security', 'Go-профиль', 'class-sweep',
           'Валидация требования', 'Аудит соответствия'):
    if kw not in sf:
        bad.append(f'SPEC-F: missing {kw!r}')
if 'safety' not in reg or 'security' not in reg:
    bad.append('REGULATION glossary: missing safety/security')
faq = open('FAQ.md', encoding='utf-8').read()
for kw in ('Safety', 'Security', 'Класс ошибки', 'Мера класса'):
    if kw not in faq:
        bad.append(f'FAQ: missing {kw!r}')
cd = open('checklists/secure-development.md', encoding='utf-8').read()
for kw in ('Safety, security', 'class-sweep', 'Go-профиль', 'валидация'):
    if kw not in cd:
        bad.append(f'checklists/secure-development: missing {kw!r}')
for f in ('skills/safe-go/SKILL.md', 'skills/security-audit/SKILL.md',
          'doc/ai/research/0018.secure-go.md',
          'doc/ai/research/0018.external-sources.md',
          'doc/ai/research/0018.final-report.md',
          'doc/ai/research/0018.final-report.pdf',
          'doc/ai/research/artifacts/0018/README.md',
          'doc/ai/research/artifacts/0018/classes.tsv',
          'doc/ai/research/artifacts/0018/practices.tsv',
          'doc/ai/research/artifacts/0018/sources.tsv',
          'doc/ai/research/artifacts/0018/inventory-pilots.tsv',
          'doc/ai/research/artifacts/0018/s1-verification.tsv',
          'doc/ai/research/artifacts/0018/recurrence.tsv',
          'doc/ai/research/artifacts/0018/recurrence-by-pilot.tsv',
          'doc/ai/research/artifacts/0018/processed-base.tsv',
          'doc/ai/research/artifacts/0018/root-causes.tsv',
          'doc/ai/research/artifacts/0018/raw-errors.tsv',
          'doc/ai/research/artifacts/0018/classification-audit.tsv',
          'doc/ai/research/artifacts/0018/classify-stats.tsv',
          'doc/ai/research/artifacts/0018/regressions.tsv',
          'doc/ai/research/artifacts/0018/regressions-summary.tsv',
          'doc/ai/research/artifacts/0018/regression-cases.tsv',
          'doc/ai/research/artifacts/0018/regression-cluster-map.tsv',
          'doc/ai/research/artifacts/0018/regression-types.tsv',
          'doc/ai/research/artifacts/0018/detector-validation.tsv',
          'doc/ai/research/artifacts/0018/detector-validation-summary.tsv',
          'doc/ai/research/artifacts/0018/safe-go-scan-validation.tsv',
          'doc/ai/research/artifacts/0018/detectors.tsv'):
    if not os.path.isfile(f):
        bad.append(f'missing research/skill artifact: {f}')
if 'class-sweep' not in open('templates/bug.md', encoding='utf-8').read() \
        and 'Sweep класса' not in open('templates/bug.md', encoding='utf-8').read():
    bad.append('templates/bug.md: missing class sweep field')
# Имя файла в шапке research/README совпадает с файлом на диске.
import glob
for rf in sorted(glob.glob('doc/ai/research/*.md') +
                 glob.glob('doc/ai/research/artifacts/*/README.md')):
    rt = open(rf, encoding='utf-8').read()
    mh = re.search(r'^\|\s*Файл\s*\|\s*`?([^|`]+?)`?\s*\|', rt, re.M)
    if not mh:
        continue
    val = mh.group(1).strip()
    if val.endswith('.md') and os.path.basename(val) != os.path.basename(rf):
        bad.append(f'{rf}: header Файл={val!r} != {os.path.basename(rf)!r}')
# PDF итогового отчёта: отпечаток REPORT-SHA256 исходного MD.
rf_md = 'doc/ai/research/0018.final-report.md'
rf_pdf = 'doc/ai/research/0018.final-report.pdf'
if os.path.isfile(rf_md) and os.path.isfile(rf_pdf):
    import hashlib, shutil, subprocess
    pt = shutil.which('pdftotext')
    if pt:
        pr = subprocess.run([pt, rf_pdf, '-'], capture_output=True, text=True)
        if pr.returncode != 0:
            bad.append('final-report.pdf: pdftotext failed')
        else:
            digest = hashlib.sha256(open(rf_md, 'rb').read()).hexdigest()
            if f'REPORT-SHA256:{digest}' not in pr.stdout:
                bad.append('final-report.pdf: REPORT-SHA256 != md (stale PDF)')
# lessons register, navigation pattern, deprecated index fallbacks
lessons = open('doc/ai/quality/LESSONS.md', encoding='utf-8').read()
for kw in ('L-01', 'ЗАКРЫТ', 'Где исправлено'):
    if kw not in lessons:
        bad.append(f'LESSONS.md: missing {kw!r}')
nav = open('patterns/navigation.md', encoding='utf-8').read()
for kw in ('we idx', 'NAVIGATION', 'DEPRECATED', 'Критерии приёмки'):
    if kw not in nav:
        bad.append(f'patterns/navigation.md: missing {kw!r}')
ci = open('skills/context-index/SKILL.md', encoding='utf-8').read()
if 'we idx' not in ci:
    bad.append('skills/context-index: missing we idx')
if 'DEPRECATED' not in open('templates/tools/idx/README.md', encoding='utf-8').read():
    bad.append('templates/tools/idx/README.md: missing DEPRECATED')
if 'DEPRECATED' not in open('templates/scripts/index.sh', encoding='utf-8').read():
    bad.append('templates/scripts/index.sh: missing DEPRECATED')
reg2 = open('REGULATION.md', encoding='utf-8').read()
for kw in ('Гейт свежести обязателен', 'patterns/navigation.md', 'we idx',
           'digest-only', 'docs-i18n-check', 'DEPRECATED'):
    if kw not in reg2:
        bad.append(f'REGULATION: missing {kw!r}')
sf2 = open('templates/SPEC-F-security.md', encoding='utf-8').read()
for kw in ('12.6.', 'DACL', 'fchmodat2', 'digest-only', 'Keystore'):
    if kw not in sf2:
        bad.append(f'SPEC-F: missing {kw!r}')
cd2 = open('checklists/secure-development.md', encoding='utf-8').read()
for kw in ('DACL', 'AceSize', 'fchmodat2', 'escapesRoot', 'pdftotext'):
    if kw not in cd2:
        bad.append(f'checklists/secure-development: missing {kw!r}')
if 'CURDIR' not in open('templates/Makefile', encoding='utf-8').read():
    bad.append('templates/Makefile: missing CURDIR note')
if 'трассировки' not in open('templates/plan.md', encoding='utf-8').read():
    bad.append('templates/plan.md: missing trace row requirement')
if 'we idx' not in open('templates/AGENTS.md', encoding='utf-8').read():
    bad.append('templates/AGENTS.md: missing we idx')
reg3 = open('REGULATION.md', encoding='utf-8').read()
for kw in ('### 5.14c. Бэклог', 'ДОКУМЕНТА', 'tools/doc_ids.py',
           'templates/DOC-IDS.tsv', 'BL-NNNN', 'BL-01'):
    if kw != 'ДОКУМЕНТА' and kw not in reg3:
        bad.append(f'REGULATION: missing {kw!r}')
spec3 = open('doc/SPEC/SPEC.md', encoding='utf-8').read()
for kw in ('REQ-DOC-015', 'REQ-DOC-016', 'AC-DOC-10', 'AC-DOC-11'):
    if kw not in spec3:
        bad.append(f'SPEC: missing {kw!r}')
for line in bad:
    print(line, file=sys.stderr)
print(f'docs: checked={len(need)}, bad={len(bad)}, version={version}')
sys.exit(1 if bad else 0)
