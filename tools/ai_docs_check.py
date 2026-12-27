#!/usr/bin/env python3
"""Check numbered work documents against the kit templates."""
import argparse
import re
import sys
from collections import Counter
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[1] / 'templates'
KINDS = {'bugs': 'bug', 'plans': 'plan', 'audit': 'audit-report', 'qa': 'protocol',
         'adr': 'adr', 'research': None, 'debt': 'debt'}
SECTION = re.compile(r'^## (\d+[a-z]?)\. +(.+)$', re.M)
DATE = re.compile(r'\b\d{4}-\d\d-\d\d\b')
PROOF = re.compile(r'\b[0-9a-f]{7,40}\b|протокол\s+\d+|]\([^)]+\)|build/\S+|go test|make |Test\w+|регресс|коммит|commit', re.I)


def fields(text):
    result = {}
    for line in text.splitlines()[:20]:
        if line.startswith('## '):
            break
        line = line.replace('**', '').strip()
        if line.startswith('|'):
            parts = line.strip('|').split('|', 1)
            if len(parts) == 2 and parts[0].strip() not in ('Поле', '---'):
                result[parts[0].strip()] = parts[1].strip()
        elif ':' in line and not line.startswith('#'):
            key, value = line.lstrip('- ').split(':', 1)
            result[key.strip()] = value.strip()
    return result


def modern_header(text):
    head = '\n'.join(text.splitlines()[:28])
    m = re.search(r'\b(20\d\d-\d\d-\d\d)\b', head)
    return ''.join(m.groups()) >= '2026-12-24' if m else False


def inspect(text, kind, template):
    errors = set()
    meta = fields(text)
    head = '\n'.join(text.splitlines()[:28])
    modern = modern_header(text)
    if kind == 'bugs' and modern:
        required = set(fields(template.partition('\n\n')[2].partition('\n\n')[0]))
        required -= {'Закрытие', 'Заменяет', 'Заменён', 'Заменяет/снимает', 'Находки'}
        for key in required:
            val = meta.get(key, '')
            if val in ('', '—', '-', 'ГГГГ-ММ-ДД') or re.fullmatch('<[^>]+>', val):
                errors.add('field:' + key)
        sections = SECTION.findall(text)
        for number, count in Counter(k for k, _ in sections).items():
            if count > 1:
                errors.add('duplicate:' + number)
        actual = dict(sections)
        for number, title in SECTION.findall(template):
            if '(если' in title:
                continue
            if number not in actual or not actual[number].startswith(title.split(' (')[0]):
                errors.add('section:' + number)
        status = meta.get('Статус', '').upper()
        if not re.match(r'^(ОТКРЫТ|В РАБОТЕ|ЗАБЛОКИРОВАН|ИСПРАВЛЕН[АО]?|ЗАКРЫТ[АО]?|ОТМЕНЁН|НЕ ВОСПРОИЗВЕД[ЕЁ]Н)\b', status):
            errors.add('status')
        for key in ('Класс/CWE', 'Происхождение', 'Мера предотвращения класса', 'Повтор класса?', 'Sweep класса', 'Валидация меры'):
            if not re.search(r'^\| '+re.escape(key)+r' \| [^|\s].*\|', text, re.M):
                errors.add('classification:' + key)
        if status.startswith(('ИСПРАВЛЕН', 'ЗАКРЫТ')):
            close = meta.get('Закрытие', '')
            if not (DATE.search(close) and PROOF.search(close)):
                errors.add('closure')
            blocks = re.split(r'^## ', text, flags=re.M)
            for num, pattern in [('6', r'Test\w+|make \S+|tests/|go test'), ('9', r'остатка нет|D-\d+')]:
                if not any(b.startswith(num+'. ') and re.search(pattern, b, re.I) for b in blocks):
                    errors.add('evidence:' + num)
        return errors
    # Legacy reports predate the full table template. Keep their history, but
    # require an explicit status, date and a regression/proof term on closure.
    status = meta.get('Статус', '').strip()
    if not status:
        m = re.search(r'\b(?:ИСПРАВЛЕН[АО]?|ИСПРАВЛЕНО|ЗАКРЫТ[АО]?|ОТКРЫТ|В РАБОТЕ|PASS|ВЫПОЛНЕНО|ЗАВЕРШЕНО|ПРИНЯТО|ПРИНЯТ|РЕАЛИЗОВАН|ПРОЕКТ РЕАЛИЗОВАН|ПРЕДЛОЖЕНО|DRAFT|ПРОВЕДЕН|ПРОВЕДЁН)\b', head, re.I)
        if m:
            status = m.group(0)
    if kind == 'findings':
        return errors
    if not status:
        errors.add('status')
    if not DATE.search(head):
        errors.add('date')
    if kind != 'research' and status and re.search(r'ИСПРАВЛЕН|ЗАКРЫТ|ИСПРАВЛЕНО|ЗАВЕРШЕНО|PASS|ВЫПОЛНЕНО', status, re.I):
        if not re.search(r'Test\w+|Test_|go test|make |тест|регресс|проверен|коммит|commit|протокол|evidence|build/|PASS', text, re.I):
            errors.add('evidence')
    return errors


def inventory(root):
    issues = {}
    counts = Counter()
    ids = set()
    for category, name in KINDS.items():
        for f in sorted((root/'doc/ai'/category).glob('[0-9]*.*')):
            if not f.is_file() or f.suffix not in ('.md', '.txt'):
                continue
            kind = 'findings' if category == 'plans' and '.findings.' in f.name else category
            source = 'findings' if kind == 'findings' else name
            template = (TEMPLATES/(source+'.md')).read_text() if source else ''
            counts[category] += 1
            problems = inspect(f.read_text(), kind, template)
            key = (category, f.name[:4])
            shared = kind == 'findings'
            if not re.match(r'^\d{4}[.-]', f.name) or (not shared and key in ids):
                problems.add('number')
            if not shared:
                ids.add(key)
            if problems:
                issues[f.relative_to(root).as_posix()] = problems
    return issues, counts


def self_test():
    bug = (TEMPLATES/'bug.md').read_text()
    assert not any(k.startswith('duplicate:') for k in inspect(bug, 'bugs', bug))
    sample = '# Report\n| Поле | Значение |\n| Дата | 2026-12-24 |\n| Статус | ИСПРАВЛЕН |\n| Назначен | QA |\n## 7. Risk\n## 7. More\n'
    assert {'closure', 'evidence:6', 'evidence:9', 'duplicate:7', 'field:Автор'} <= inspect(sample, 'bugs', bug)
    assert 'status' in inspect('# Report\nИсправление проверено', 'bugs', bug)
    assert 'closure' not in inspect(sample.replace('ИСПРАВЛЕН', 'ОТКРЫТ'), 'bugs', bug)
    assert 'status' in inspect('# Report', 'qa', '')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=Path('.'))
    parser.add_argument('--strict', action='store_true')
    parser.add_argument('--inventory', action='store_true')
    args = parser.parse_args()
    self_test()
    if not (args.root/'doc/ai').is_dir():
        parser.error('missing doc/ai')
    issues, counts = inventory(args.root)
    print('ai-docs:', dict(counts), 'documents with findings:', len(issues), file=sys.stderr)
    if args.inventory:
        for path, problems in sorted(issues.items()):
            print(path, ','.join(sorted(problems)), sep='\t')
        return 0
    known = {}
    baseline = args.root/'doc/ai/quality/AI-DOCS.tsv'
    if baseline.exists() and not args.strict:
        for line in baseline.read_text().splitlines():
            if not line.strip() or line.startswith('#'):
                continue
            if '\t' not in line:
                continue
            path, problems = line.split('\t', 1)
            known[path] = set(problems.split(','))
    failed = False
    for path in sorted(set(issues) | set(known)):
        now, old = issues.get(path, set()), known.get(path, set())
        if now != old:
            print(path, 'new:', sorted(now-old), 'resolved:', sorted(old-now), file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == '__main__':
    sys.exit(main())
