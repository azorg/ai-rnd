#!/usr/bin/env python3
"""Check agent review records: fields, snapshots, identities and links.

Режимы:
  --author ... --reviewer ... --reviewed ... --candidate ... \
      --decision ... --evidence ... — проверка полей одного решения;
  --file PATH [--task ID] — проверка сохранённой записи (файла);
  --records [--root PATH] [--require] [--baseline PATH] — гейт записей
      ревью: поля и решение всех записей, ссылки на записи из задач и
      пакетов изменений; с --require — запись обязательна для
      применённого CHG и выполненного плана (исторические объекты —
      в baseline, храповик);
  --self-test — негативные фикстуры.

Конвенция (REGULATION §7.13, templates/AGENT-REVIEW.md):
  * канон — реестр `doc/ai/quality/AGENT-REVIEW.md`, раздел
    `## <ID> — <краткое имя>`;
  * допустимо отдельным файлом
    `doc/ai/quality/AGENT-REVIEW-<YYYY-MM-DD>-<id>.md`;
  * ссылка `doc/ai/quality/AGENT-REVIEW.md` из карточки/плана/QA-отчёта
    разрешается в запись с тем же ID;
  * два уровня доказательности: дефект закрывается полем `Перепроверка`
    карточки, CHG/приёмка плана/security-аудит — записью `AGENT-REVIEW`.

Скрипт не проверяет подлинность идентификаторов, снимка или свидетельств —
это часть ревью (REGULATION §7.13).
"""
import argparse
import os
import re
import sys
import tempfile

REQUIRED_FIELDS = ('Задача/ID', 'Роль агента', 'Модель/версия',
                   'Инструменты/MCP', 'Скилы/правила', 'Дата/снимок',
                   'Режим ревью', 'Rubric/скрипт')
PLACEHOLDERS = ('', '-', '—')
DATE_RE = re.compile(r'\d{4}-\d{2}-\d{2}')
ID_RE = re.compile(r'(?:BUG|CHG|PLAN|QA|AUDIT|D|ADR|TD|RS|BL)-\d+')
RECORD_HEAD = re.compile(
    r'^(?:[A-Z]{1,8}-\d+|[a-z][a-z0-9._-]*)\s*(?:[—–-]|$)')
REF_REGISTRY = re.compile(r'doc/ai/quality/AGENT-REVIEW\.md')
REF_FILE = re.compile(r'(?:doc/ai/quality/)?(AGENT-REVIEW-[A-Za-z0-9_.-]+\.md)')
SCAN_DIRS = ('bugs', 'plans', 'changes', 'qa')
SKIP_DIRS = ('archive',)


def is_placeholder(value):
    value = (value or '').strip()
    return value in PLACEHOLDERS or value.startswith('<')


def parse_fields(text):
    """Поля первой таблицы записи с ключом `Задача/ID`."""
    filled = {}
    for line in text.splitlines():
        if not line.strip().startswith('|'):
            continue
        parts = [p.strip() for p in line.strip().strip('|').split('|')]
        if len(parts) != 2:
            continue
        key, value = parts
        if key in ('Поле', '---') or set(key) <= {'-', ':', ' '}:
            continue
        filled.setdefault(key.replace('**', '').strip(), value)
    return filled


def identity(text, word):
    """Идентификатор из строки «Автор: `...`» / «Ревьюер: `...`»."""
    if word == 'автор':
        pattern = r'(?:автор\w*|author)'
    else:
        pattern = r'(?:ревьюер\w*|reviewer)'
    m = re.search(r'(?i)' + pattern + r'\s*[:=]\s*([^\n]+)', text)
    if not m:
        return ''
    value = m.group(1).strip()
    backtick = re.match(r'`([^`]+)`', value)
    if backtick:
        return backtick.group(1).strip()
    return re.split(r'[.,;(]', value, 1)[0].strip().strip('`* ')


def decision(text):
    """Решение из поля `Решение` или фразы «решение — PASS»."""
    m = re.search(r'(?m)^\|\s*Решение\s*\|\s*([^|]+?)\s*\|', text)
    if m:
        return m.group(1).strip().strip('`* ')
    clean = text.replace('*', '').replace('`', '')
    m = re.search(r'(?i)(?:решение|decision)\s*[:\-—=]?\s*(PASS|FAIL)\b', clean)
    return m.group(1) if m else ''


def record_ids(text, heading='', filename=''):
    ids = set(ID_RE.findall(text))
    if heading:
        ids.update(ID_RE.findall(heading))
        head = heading.split()[0] if heading.split() else ''
        if head and not ID_RE.match(head):
            ids.add(head.lower())
    if filename:
        m = re.search(r'chg-(\d+)', filename)
        if m:
            ids.add('CHG-' + m.group(1))
    return {i.upper() if '-' in i else i for i in ids}


def check_record(text, label, heading='', filename='', task_id=''):
    bad = []
    fields = parse_fields(text)
    for key in REQUIRED_FIELDS:
        value = fields.get(key, '')
        if is_placeholder(value):
            bad.append(f'{label}: field empty/missing: {key}')
    if not DATE_RE.search(fields.get('Дата/снимок', '')):
        bad.append(f'{label}: Дата/снимок without date')
    author, reviewer = identity(text, 'автор'), identity(text, 'ревьюер')
    if not author or not reviewer:
        bad.append(f'{label}: author/reviewer not stated in section 3.1')
    elif author.lower() == reviewer.lower():
        bad.append(f'{label}: self-approval ({author})')
    verdict = decision(text)
    if verdict != 'PASS':
        bad.append(f'{label}: decision is not PASS ({verdict or "missing"})')
    ids = record_ids(text, heading, filename)
    if task_id and task_id.upper() not in ids and task_id not in text:
        bad.append(f'{label}: task id not referenced: {task_id}')
    return bad, ids


def load_records(root):
    """Все записи: разделы реестра и отдельные файлы AGENT-REVIEW-*.md."""
    records = []
    bad = []
    quality = os.path.join(root, 'doc', 'ai', 'quality')
    registry = os.path.join(quality, 'AGENT-REVIEW.md')
    if os.path.isfile(registry):
        text = open(registry, encoding='utf-8').read()
        parts = re.split(r'(?m)^(##\s+.+)$', text)
        for n in range(1, len(parts), 2):
            heading = parts[n][3:].strip()
            if not RECORD_HEAD.match(heading):
                continue
            body = parts[n + 1] if n + 1 < len(parts) else ''
            problems, ids = check_record(
                heading + '\n' + body,
                'doc/ai/quality/AGENT-REVIEW.md#' + heading.split()[0],
                heading=heading)
            bad.extend(problems)
            records.append({'label': heading.split()[0], 'ids': ids})
    if os.path.isdir(quality):
        for name in sorted(os.listdir(quality)):
            if not re.match(r'^AGENT-REVIEW-[A-Za-z0-9_.-]+\.md$', name):
                continue
            path = os.path.join(quality, name)
            text = open(path, encoding='utf-8').read()
            problems, ids = check_record(
                text, 'doc/ai/quality/' + name, filename=name)
            bad.extend(problems)
            records.append({'label': name, 'ids': ids})
    return records, bad


def doc_id(rel):
    base = os.path.basename(rel)
    m = re.match(r'^(\d{4})[.-]', base)
    if not m:
        return ''
    num = m.group(1)
    if rel.startswith('doc/ai/bugs/'):
        return 'BUG-' + num
    if rel.startswith('doc/ai/plans/'):
        return 'PLAN-' + num
    if rel.startswith('doc/ai/qa/'):
        return 'QA-' + num
    if rel.startswith('doc/ai/changes/'):
        return 'CHG-' + num
    return ''


def scan_references(root, records):
    """Ссылки из задач/планов/QA/изменений разрешаются в записи."""
    known = set()
    for rec in records:
        known.update(rec['ids'])
    bad = []
    count = 0
    quality = os.path.join(root, 'doc', 'ai', 'quality')
    for sub in SCAN_DIRS:
        base = os.path.join(root, 'doc', 'ai', sub)
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for name in sorted(filenames):
                if not name.endswith('.md'):
                    continue
                path = os.path.join(dirpath, name)
                rel = os.path.relpath(path, root).replace(os.sep, '/')
                text = open(path, encoding='utf-8', errors='ignore').read()
                if REF_REGISTRY.search(text):
                    did = doc_id(rel)
                    if did:
                        count += 1
                        if did not in known:
                            bad.append(
                                f'{rel}: reference to AGENT-REVIEW.md has no '
                                f'record for {did}')
                for ref in sorted(set(REF_FILE.findall(text))):
                    count += 1
                    target = os.path.join(quality, ref)
                    if not os.path.isfile(target):
                        bad.append(f'{rel}: missing record file {ref}')
                        continue
                    problems, ids = check_record(
                        open(target, encoding='utf-8').read(),
                        'doc/ai/quality/' + ref, filename=ref)
                    bad.extend(problems)
    return count, bad


def field(text, name):
    m = re.search(r'^\|\s*' + re.escape(name) + r'\s*\|\s*([^|]*?)\s*\|',
                  text, re.M)
    return m.group(1).strip() if m else ''


def required_objects(root):
    out = []
    plans = os.path.join(root, 'doc', 'ai', 'plans')
    if os.path.isdir(plans):
        for name in sorted(os.listdir(plans)):
            m = re.match(r'^(\d{4})\.plan-.*\.md$', name)
            if not m:
                continue
            text = open(os.path.join(plans, name), encoding='utf-8',
                        errors='ignore').read()
            if 'ВЫПОЛНЕН' in field(text, 'Статус').upper():
                out.append(('PLAN-' + m.group(1), 'doc/ai/plans/' + name))
    changes = os.path.join(root, 'doc', 'ai', 'changes')
    if os.path.isdir(changes):
        for name in sorted(os.listdir(changes)):
            m = re.match(r'^(\d{4})-', name)
            proposal = os.path.join(changes, name, 'proposal.md')
            if not m or not os.path.isfile(proposal):
                continue
            text = open(proposal, encoding='utf-8', errors='ignore').read()
            cid = field(text, 'CHG') or ('CHG-' + m.group(1))
            status = field(text, 'Статус').upper()
            if 'APPLIED' in status or 'ПРИМЕНЕН' in status \
                    or 'ПРИМЕНЁН' in status:
                out.append((cid.upper(), 'doc/ai/changes/' + name))
    return out


def load_baseline(path):
    ids = set()
    if not path:
        return ids
    if not os.path.isfile(path):
        return None
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line.strip() or line.startswith('#'):
            continue
        first = line.split('\t', 1)[0].strip()
        if first and first.upper() != 'ID':
            ids.add(first.upper())
    return ids


def check_records(root, require=False, baseline_path=''):
    records, bad = load_records(root)
    refs, ref_bad = scan_references(root, records)
    bad.extend(ref_bad)
    required = 0
    if require:
        baseline = load_baseline(baseline_path)
        if baseline is None:
            print('agent-review: baseline file missing: ' + baseline_path,
                  file=sys.stderr)
            return 1
        known = set()
        for rec in records:
            known.update(rec['ids'])
        for oid, where in required_objects(root):
            required += 1
            if oid in known or oid in baseline:
                continue
            bad.append(f'{where}: {oid} has no AGENT-REVIEW record')
    for line in bad:
        print('agent-review: ' + line, file=sys.stderr)
    if not bad:
        print(f'agent-review: records={len(records)}, refs={refs}, '
              f'required={required}, findings=0')
    else:
        print(f'agent-review: findings={len(bad)}', file=sys.stderr)
    return 1 if bad else 0


def check_file(path, task_id=''):
    """Проверяет сохранённую запись ревью (файл по templates/AGENT-REVIEW.md)."""
    if not os.path.isfile(path):
        print('agent-review: record file missing: ' + path, file=sys.stderr)
        return 1
    text = open(path, encoding='utf-8').read()
    problems, _ids = check_record(text, path, task_id=task_id)
    for problem in problems:
        print('agent-review: ' + problem, file=sys.stderr)
    if not problems:
        print('agent-review: record OK: ' + path)
    return 1 if problems else 0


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


RECORD_HEADER = ('| Поле | Значение |\n|---|---|\n'
                 '| Задача/ID | {task} |\n'
                 '| Роль агента | AI-исполнитель |\n'
                 '| Модель/версия | model-x |\n'
                 '| Инструменты/MCP | bash; MCP — нет |\n'
                 '| Скилы/правила | AGENTS.md |\n'
                 '| Дата/снимок | 2026-12-31: HEAD abcdef1 |\n'
                 '| Режим ревью | агент (независимый субагент) |\n'
                 '| Rubric/скрипт | templates/AGENT-REVIEW.md |\n\n'
                 '3.1. Автор: `{author}`. Ревьюер: `{reviewer}`, '
                 '2026-12-31.\n3.2. Решение: {decision}.\n')


def _record(task='BUG-0001', author='author-a', reviewer='reviewer-b',
            decision_value='PASS'):
    return RECORD_HEADER.format(task=task, author=author,
                                reviewer=reviewer,
                                decision=decision_value)


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(text)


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
            print(f'agent-review self-test: FAIL {record} rc={rc} '
                  f'expected={expected}', file=sys.stderr)
            return 1
    with tempfile.TemporaryDirectory() as tmp:
        quality = os.path.join(tmp, 'doc', 'ai', 'quality')
        # Шаблон без записей: нумерованные разделы не считаются записями.
        _write(os.path.join(quality, 'AGENT-REVIEW.md'),
               '# Шаблон\n\n## 1. Вход\n\n## 2. Действия\n')
        if check_records(tmp) != 0:
            print('agent-review self-test: FAIL empty template rejected',
                  file=sys.stderr)
            return 1
        # Валидная запись в реестре и ссылка из задачи.
        _write(os.path.join(quality, 'AGENT-REVIEW.md'),
               '# Реестр\n\n## BUG-0001 — пример\n\n' + _record())
        _write(os.path.join(tmp, 'doc', 'ai', 'bugs', '0001.example.md'),
               'Запись ревью: `doc/ai/quality/AGENT-REVIEW.md`.\n')
        if check_records(tmp) != 0:
            print('agent-review self-test: FAIL valid record rejected',
                  file=sys.stderr)
            return 1
        # Ссылка на реестр без записи с этим ID — FAIL.
        _write(os.path.join(tmp, 'doc', 'ai', 'bugs', '0002.other.md'),
               'Запись ревью: `doc/ai/quality/AGENT-REVIEW.md`.\n')
        if check_records(tmp) != 1:
            print('agent-review self-test: FAIL missing record accepted',
                  file=sys.stderr)
            return 1
        os.remove(os.path.join(tmp, 'doc', 'ai', 'bugs', '0002.other.md'))
        # Отдельный файл записи; ссылка на несуществующий файл — FAIL.
        name = 'AGENT-REVIEW-2026-12-31-chg-0001.md'
        _write(os.path.join(quality, name),
               '# Запись CHG-0001\n\n' + _record(task='CHG-0001'))
        _write(os.path.join(tmp, 'doc', 'ai', 'changes', '0001-demo',
                            'proposal.md'),
               '| Поле | Значение |\n|---|---|\n| CHG | CHG-0001 |\n'
               '| Статус | APPLIED |\n\nЗапись: `doc/ai/quality/'
               + name + '`.\n')
        if check_records(tmp, require=True,
                         baseline_path=os.path.join(quality,
                                                    'BASELINE.tsv')) != 1:
            print('agent-review self-test: FAIL missing baseline accepted',
                  file=sys.stderr)
            return 1
        _write(os.path.join(quality, 'BASELINE.tsv'), '# ID\tдата\tпричина\n')
        if check_records(tmp, require=True,
                         baseline_path=os.path.join(quality,
                                                    'BASELINE.tsv')) != 0:
            print('agent-review self-test: FAIL applied CHG without record',
                  file=sys.stderr)
            return 1
        # Новый выполненный план без записи и без baseline — FAIL.
        _write(os.path.join(tmp, 'doc', 'ai', 'plans', '0008.plan-demo.md'),
               '| Поле | Значение |\n|---|---|\n| Статус | ВЫПОЛНЕН |\n')
        if check_records(tmp, require=True,
                         baseline_path=os.path.join(quality,
                                                    'BASELINE.tsv')) != 1:
            print('agent-review self-test: FAIL plan record required',
                  file=sys.stderr)
            return 1
        _write(os.path.join(quality, 'BASELINE.tsv'),
               '# ID\tдата\tпричина\nPLAN-0008\t2026-12-31\tисторический\n')
        if check_records(tmp, require=True,
                         baseline_path=os.path.join(quality,
                                                    'BASELINE.tsv')) != 0:
            print('agent-review self-test: FAIL baseline ignored',
                  file=sys.stderr)
            return 1
        # Негативы: placeholder, самоодобрение, решение FAIL.
        for bad_text, label in (
                (_record().replace('model-x', '<модель>'), 'placeholder'),
                (_record(author='same', reviewer='same'), 'self-approval'),
                (_record(decision_value='FAIL'), 'decision FAIL')):
            _write(os.path.join(quality, 'AGENT-REVIEW.md'),
                   '# Реестр\n\n## BUG-0001 — пример\n\n' + bad_text)
            if check_records(tmp) != 1:
                print('agent-review self-test: FAIL negative accepted: '
                      + label, file=sys.stderr)
                return 1
    print('agent-review self-test: ok')
    return 0


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--self-test':
        return self_test()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file', help='проверить сохранённую запись ревью')
    parser.add_argument('--task', default='', help='ожидаемый ID задачи/CR/плана')
    parser.add_argument('--records', action='store_true',
                        help='гейт записей и ссылок (REGULATION §7.13)')
    parser.add_argument('--root', default='.', help='корень проекта')
    parser.add_argument('--require', action='store_true',
                        help='требовать запись у CHG/плана (с baseline)')
    parser.add_argument('--baseline', default='',
                        help='TSV исторических ID без записей (храповик)')
    for key in ('author', 'reviewer', 'reviewed', 'candidate', 'decision',
                'evidence'):
        parser.add_argument(f'--{key}')
    args = vars(parser.parse_args())
    if args.get('records'):
        return check_records(args['root'], args['require'],
                             args['baseline'])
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


if __name__ == '__main__':
    sys.exit(main())
