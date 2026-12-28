"""Advisory check of the agent tool table in SPEC appendix R."""
import argparse
import datetime
from pathlib import Path
import re


FIELDS = ['ID', 'Что', 'Источник', 'Версия', 'Назначение', 'Обяз.', 'Лицензия', 'Владелец', 'Пересмотр']


def inspect(text):
    lines = text.splitlines()
    for i, line in enumerate(lines):
        header = cells(line)
        if 'ID' not in header or not {'Что', 'Пересмотр', 'Обяз.'}.intersection(header):
            continue
        missing = [key for key in FIELDS if key not in header]
        if missing:
            return ['missing columns: ' + ', '.join(missing)]
        issues = []
        rows = 0
        for n, line in enumerate(lines[i + 1:], i + 2):
            if not line.lstrip().startswith('|'):
                break
            values = cells(line)
            if all(re.fullmatch(r':?-+:?', v) for v in values):
                continue
            rows += 1
            if len(values) != len(header):
                issues.append(f'{n}: wrong column count')
            row = dict(zip(header, values))
            for key in FIELDS:
                value = row.get(key, '')
                if value in ('', '-', '—', 'TBD') or re.search(r'<[^>]+>', value):
                    issues.append(f'{n}: missing {key}')
            try:
                datetime.date.fromisoformat(row.get('Пересмотр', ''))
            except ValueError:
                issues.append(f'{n}: invalid review date')
            if row.get('Версия', '').startswith('не раскрыта'):
                purpose = row.get('Назначение', '')
                if not (re.match(r'не раскрыта:\s*\S', row['Версия']) and
                        re.search(r'\d{4}-\d\d-\d\d', purpose) and 'ограничение:' in purpose.lower()):
                    issues.append(f'{n}: hidden revision needs service ID, date and limitation')
        return issues if rows else ['empty registry']
    return ['registry table not found']


def cells(line):
    return [v.strip() for v in line.strip().strip("|").split("|")]


def self_test():
    head = '| ' + ' | '.join(FIELDS) + ' |\n'
    row = '| TOOL-01 | CLI | docs | v1 | build | да | MIT | QA | 2026-12-31 |'
    assert not inspect(head + row)
    assert inspect('') and inspect(head) and inspect(head + row.replace('QA', ''))
    assert inspect(head.replace('Источник', 'X') + row)
    assert inspect(head + row.replace('v1', '<версия>'))
    hidden = row.replace('v1', 'не раскрыта: svc')
    assert inspect(head + hidden)
    assert not inspect(head + hidden.replace('build', 'build 2026-12-01 ограничение: без повтора'))
    print('tool-registry self-test: ok')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('file', nargs='?', type=Path)
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        path = args.file or Path('doc/SPEC/SPEC-R-tools.md')
        if not args.file and not path.exists():
            path = Path('doc/SPEC/R.tools.md')
        issues = inspect(path.read_text(encoding='utf-8')) if path.is_file() else ['file missing']
        for issue in issues:
            print(f'tool-registry: WARN {path}: {issue}')
        print(f'tool-registry: warnings={len(issues)}')
