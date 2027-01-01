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
        required -= {'Закрытие', 'Заменяет', 'Заменён', 'Заменяет/снимает',
                     'Находки', 'Перепроверка'}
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
        if re.search(r'ЧАСТИЧНО|ТРЕБУЕТ_ПЕРЕПРОВЕРКИ', status):
            errors.add('status:partial')
        if re.search(r'ЧАСТИЧНО|ТРЕБУЕТ_ПЕРЕПРОВЕРКИ', status):
            errors.add('status:partial')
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
            # LESSON-0039: доказательство закрытия — реальный тест,
            # FAIL-до/PASS-после либо честная граница, независимая
            # перепроверка; source-guard не заменяет поведенческий регресс.
            recheck_field = meta.get('Перепроверка', '')
            if (not DATE.search(recheck_field)
                    or re.fullmatch(r'<[^>]+>', recheck_field.strip())):
                errors.add('recheck')
            if not any(b.startswith('6a. ') for b in blocks):
                errors.add('recheck:6a')
            sec6 = next((b for b in blocks if b.startswith('6. ')), '')
            if sec6:
                if not re.search(r'Test\w+|_test\.go|\btests?/[\w./-]+|'
                                 r'\.(?:py|sh|go)\b', sec6):
                    errors.add('evidence:6-test')
                before = re.search(r'ДО\b|до\s+правк|FAIL', sec6)
                after = re.search(r'ПОСЛЕ\b|после\s+правк|PASS', sec6)
                boundary = re.search(r'границ|невозможн|недоступн|стенд',
                                     sec6, re.I)
                if not ((before and after) or boundary):
                    errors.add('evidence:6-before-after')
                # Match explicit source checks, not row counts or identifiers
                # such as TestResources. A reviewer still verifies behaviour.
                if re.search(r'исходник|\bисходн(?:ый|ого)\s+код|\bsource\b|'
                             r'source[-_]guard|strings\.Contains|'
                             r'строк\w*\s+(?:в\s+)?(?:файл\w*\s+)?кода\b',
                             sec6, re.I) and not boundary:
                    errors.add('evidence:6-source-guard')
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
    # LESSON-0039: доказательность закрытия современной карточки дефекта
    req = set(fields(bug.partition('\n\n')[2].partition('\n\n')[0]))
    req -= {'Закрытие', 'Заменяет', 'Заменён', 'Заменяет/снимает',
            'Находки', 'Перепроверка'}

    def card(status, recheck, sec6):
        vals = {'Статус': status, 'Дата': '2026-12-30',
                'Файл': 'doc/ai/bugs/0042.x.md'}
        out = ['# BUG-0042: t', '', '| Поле | Значение |', '|---|---|']
        out += [f'| {k} | {vals.get(k, "x")} |' for k in sorted(req)]
        out += [f'| Перепроверка | {recheck} |',
                '| Закрытие | 2026-12-30, коммит abcdef1 |', '']
        out += ['| Поле | Значение |', '|---|---|']
        for key in ('Класс/CWE', 'Происхождение',
                    'Мера предотвращения класса', 'Повтор класса?',
                    'Sweep класса', 'Валидация меры'):
            out.append(f'| {key} | x |')
        for num, title in SECTION.findall(bug):
            if num == '6':
                out += ['## 6. Регресс', '', sec6, '']
            elif num == '6a':
                out += ['## 6a. Независимая перепроверка', '', 'QA.', '']
            elif num == '9':
                out += ['## 9. Остаток', '', 'Остатка нет.', '']
            else:
                out += [f'## {num}. {title}', '']
        return '\n'.join(out)

    good6 = 'Тест TestX в foo_test.go: FAIL ДО, PASS ПОСЛЕ.'
    ok = card('ИСПРАВЛЕН', '2026-12-30, QA, повтор', good6)
    assert inspect(ok, 'bugs', bug) == set(), inspect(ok, 'bugs', bug)
    assert 'recheck' in inspect(
        card('ИСПРАВЛЕН', '<дата>', good6), 'bugs', bug)
    assert 'status:partial' in inspect(
        card('ИСПРАВЛЕН ЧАСТИЧНО', '2026-12-30, QA', good6),
        'bugs', bug)
    for detail in ('три строки таблицы', 'TestExtensionResources', 'номера строк',
                   'на исходном коде'):
        assert not inspect(card('ЗАКРЫТ', '2027-01-01, QA', good6 + detail), 'bugs', bug)
    for detail in ('source-guard', 'строки кода', 'исходный код', 'strings.Contains'):
        sample = card('ЗАКРЫТ', '2027-01-01, QA', good6 + ' ' + detail)
        assert 'evidence:6-source-guard' in inspect(sample, 'bugs', bug)
    src_only = 'Структурная проверка строк исходника (source-guard).'
    bad = inspect(card('ИСПРАВЛЕН', '2026-12-30, QA', src_only), 'bugs', bug)
    assert {'evidence:6-test', 'evidence:6-before-after',
            'evidence:6-source-guard'} <= bad, bad
    boundary = 'Тест TestX: поведенческий невозможен, граница — нет стенда.'
    assert not {'evidence:6-test', 'evidence:6-before-after',
                'evidence:6-source-guard'} & inspect(
        card('ИСПРАВЛЕН', '2026-12-30, QA', boundary), 'bugs', bug)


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
