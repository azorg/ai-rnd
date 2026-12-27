#!/usr/bin/env python3
"""Check required fields of a review record against the candidate snapshot."""
import argparse
import sys


def check_file(path, task_id=''):
    """Проверяет сохранённую запись ревью (файл по templates/AGENT-REVIEW.md)."""
    import os
    import re
    if not os.path.isfile(path):
        print('agent-review: record file missing: ' + path, file=sys.stderr)
        return 1
    text = open(path, encoding='utf-8').read()
    filled = {}
    for line in text.splitlines():
        m = re.match(r'^\|\s*([^|]+?)\s*\|\s*([^|]*?)\s*\|\s*$', line)
        if m:
            filled[m.group(1).strip()] = m.group(2).strip()
    required = ('Задача/ID', 'Роль агента', 'Модель/версия', 'Дата/снимок',
                'Режим ревью', 'Rubric/скрипт')
    bad = []
    for key in required:
        val = filled.get(key, '')
        if not val or val in ('-', '—') or val.startswith('<'):
            bad.append('field empty/missing: ' + key)
    if task_id and task_id not in text:
        bad.append('task id not referenced: ' + task_id)
    # независимое ревью: автор != ревьюер (секция 3.1)
    m = re.search(r'Автор и ревьюер[^\n]*\n[^\n]*', text)
    if not re.search(r'(?i)автор\s*[:=]\s*\S+', text) or not re.search(
            r'(?i)ревьюер\s*[:=]\s*\S+', text):
        bad.append('author/reviewer not stated in section 3.1')
    if bad:
        for b in bad:
            print('agent-review: ' + b, file=sys.stderr)
        return 1
    print('agent-review: record OK: ' + path)
    return 0


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--self-test':
        return self_test()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file', help='проверить сохранённую запись ревью')
    parser.add_argument('--task', default='', help='ожидаемый ID задачи/CR/плана')
    for key in ('author', 'reviewer', 'reviewed', 'candidate', 'decision', 'evidence'):
        parser.add_argument(f'--{key}')
    args = vars(parser.parse_args())
    if args.get('file'):
        task = args.pop('task') or ''
        return check_file(args.pop('file'), task)
    keys = ('author', 'reviewer', 'reviewed', 'candidate',
            'decision', 'evidence')
    if any(args.get(k) is None for k in keys):
        parser.error('the following arguments are required: '
                     + ', '.join('--' + k for k in keys if args.get(k) is None))
    record = {k: (args.get(k) or '').strip() for k in keys}
    return validate(record)


def validate(record):
    if any(not value or value in {'-', '—'} or value.startswith('<')
           for value in record.values()):
        print('agent-review: missing record data', file=sys.stderr)
        return 1
    if record['author'] == record['reviewer']:
        print('agent-review: self-approval', file=sys.stderr)
        return 1
    if record['reviewed'] != record['candidate']:
        print('agent-review: snapshot mismatch', file=sys.stderr)
        return 1
    if record['decision'] != 'PASS':
        print('agent-review: decision is not PASS', file=sys.stderr)
        return 1
    print('agent-review: fields OK; verify identities and evidence separately')
    return 0


def self_test():
    valid = dict(author='author-a', reviewer='reviewer-b', reviewed='snap-1',
                 candidate='snap-1', decision='PASS', evidence='EV-001')
    cases = [
        (valid, 0),
        ({**valid, 'reviewer': 'author-a'}, 1),
        ({**valid, 'reviewed': 'snap-2'}, 1),
        ({**valid, 'decision': 'FAIL'}, 1),
        ({**valid, 'evidence': ''}, 1),
        ({**valid, 'candidate': '<id>'}, 1),
    ]
    for record, expected in cases:
        try:
            rc = validate(record)
        except SystemExit as exc:
            rc = exc.code
        if rc != expected:
            print(f'agent-review self-test: FAIL {record} rc={rc} expected={expected}',
                  file=sys.stderr)
            return 1
    print('agent-review self-test: ok')
    return 0


if __name__ == '__main__':
    sys.exit(main())
