import argparse
import json
import sys
from typing import Optional, Callable
from . import AlgorithmDisagreementError, Checker, InputError, check_digit_luhn, load_file, load_orgids


def main(argv: Optional[list[str]] = None, verifier: Callable[[str], tuple[int, int]] = check_digit_luhn) -> int:
    parser = argparse.ArgumentParser(prog='min-check')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--orgids')
    parser.add_argument('--flat-file', action='store_true')
    parser.add_argument('files', nargs='+', metavar='FILE')
    args = parser.parse_args(argv)
    try:
        orgids = load_orgids(args.orgids) if args.orgids is not None else None
        checker = Checker(args.flat_file, orgids, verifier)
        for file in args.files:
            for row, value in enumerate(load_file(file), 1):
                checker.check_row(file, row, value)
        result = checker.result(args.files)
    except (InputError, AlgorithmDisagreementError) as exc:
        print(f'min-check: {exc}', file=sys.stderr)
        return 3 if isinstance(exc, AlgorithmDisagreementError) else 2
    if args.json:
        print(json.dumps(result))
    else:
        for finding in result['findings']:
            print(f"{finding['file']}:{finding['row']} {finding['check_id']} {finding['severity']}: {finding['message']}")
        summary = result['summary']
        print(f"Summary: files={summary['files']} rows={summary['rows']} checked={summary['checked']} errors={summary['errors']} warnings={summary['warnings']} info={summary['info']} org-id={result['org_id_check']}")
    return result['summary']['exit_code']


if __name__ == '__main__':
    sys.exit(main())
