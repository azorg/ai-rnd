#!/usr/bin/env python3
"""Check required fields of a review record against the candidate snapshot."""
import argparse
import sys


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--self-test':
        return self_test()
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('author', 'reviewer', 'reviewed', 'candidate', 'decision', 'evidence'):
        parser.add_argument(f'--{key}', required=True)
    record = {key: value.strip() for key, value in vars(parser.parse_args()).items()}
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
