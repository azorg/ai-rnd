#!/usr/bin/env python3
"""Check required fields of a review record against the candidate snapshot."""
import argparse


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('author', 'reviewer', 'reviewed', 'candidate', 'decision', 'evidence'):
        parser.add_argument(f'--{key}', required=True)
    record = {key: value.strip() for key, value in vars(parser.parse_args()).items()}
    if any(not value or value in {'-', '—'} or value.startswith('<')
           for value in record.values()):
        parser.exit(1, 'agent-review: missing record data\n')
    if record['author'] == record['reviewer']:
        parser.exit(1, 'agent-review: self-approval\n')
    if record['reviewed'] != record['candidate']:
        parser.exit(1, 'agent-review: snapshot mismatch\n')
    if record['decision'] != 'PASS':
        parser.exit(1, 'agent-review: decision is not PASS\n')
    print('agent-review: fields OK; verify identities and evidence separately')


if __name__ == '__main__':
    main()
