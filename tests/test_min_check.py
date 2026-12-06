import contextlib
import io
import json
import random
import subprocess
import unittest
from unittest.mock import patch

from min_check import (Checker, check_digit_carry, check_digit_luhn, read_csv,
                       read_orgids)
from min_check.__main__ import main


VALID = '959456701234567898'
DASHED = '9594567-0123456789-8'


def cli(*args):
    return subprocess.run(['python3', '-B', '-m', 'min_check', *args], capture_output=True, text=True, check=False)


def checked(value, **kwargs):
    c = Checker(**kwargs)
    c.check_row('input', 1, value)
    return c


def run_main(args, **kwargs):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(args, **kwargs)
        except SystemExit as exc:
            code = exc.code
    return code, out.getvalue(), err.getvalue()


class Tests(unittest.TestCase):
    def test_worked_example_carry_and_luhn(self):
        self.assertEqual(check_digit_carry(VALID[:17]), (82, 8))
        self.assertEqual(check_digit_luhn(VALID[:17]), (82, 8))

    def test_ten_thousand_random_bases_agreement(self):
        rng = random.Random(42)
        for _ in range(10000):
            base = ''.join(str(rng.randrange(10)) for _ in range(17))
            self.assertEqual(check_digit_carry(base), check_digit_luhn(base))

    def test_thousand_valid_mins_single_digit_never_accepted(self):
        rng = random.Random(10)
        for _ in range(1000):
            base = ''.join(str(rng.randrange(10)) for _ in range(17))
            value = base + str(check_digit_luhn(base)[1])
            for i in range(18):
                for d in '0123456789':
                    if d != value[i]:
                        candidate = value[:i] + d + value[i + 1:]
                        self.assertNotEqual(check_digit_luhn(candidate[:17])[1], int(candidate[17]))

    def test_adjacent_swaps_only_09_and_90_pass(self):
        rng = random.Random(12)
        for _ in range(1000):
            base = ''.join(str(rng.randrange(10)) for _ in range(17))
            value = base + str(check_digit_luhn(base)[1])
            for i in range(17):
                pair = value[i:i + 2]
                if pair[0] != pair[1]:
                    candidate = value[:i] + pair[::-1] + value[i + 2:]
                    self.assertEqual(check_digit_luhn(candidate[:17])[1] == int(candidate[17]), pair in ('09', '90'))

    def test_algorithm_disagreement_exits_3(self):
        for args in (['samples/valid.csv'], ['--json', 'samples/valid.csv']):
            code, out, err = run_main(args, verifier=lambda base: (0, (check_digit_carry(base)[1] + 1) % 10))
            self.assertEqual((code, out), (3, ''))
            self.assertTrue(err)

    def test_valid_csv_cli_exact_output(self):
        result = cli('samples/valid.csv')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, 'Summary: files=1 rows=5 checked=5 errors=0 warnings=0 info=0 org-id=skipped\n', ''))
        result = cli('--json', 'samples/valid.csv')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), {'files': ['samples/valid.csv'], 'flat_file': False, 'org_id_check': 'skipped', 'summary': {'files': 1, 'rows': 5, 'checked': 5, 'errors': 0, 'warnings': 0, 'info': 0, 'exit_code': 0}, 'findings': []})

    def test_bad_csv_cli_exact_output(self):
        result = cli('samples/bad.csv')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, 'samples/bad.csv:1 check-digit error: invalid check digit 9; expected 8 (18 single-digit substitutions, 5 adjacent swaps)\nsamples/bad.csv:1 check-digit info: possible fix: substitute pos 18 (9 -> 8) => 959456701234567898\nsamples/bad.csv:1 check-digit info: possible fix: substitute pos 1 (9 -> 4) => 459456701234567899\nsamples/bad.csv:1 check-digit info: possible fix: substitute pos 2 (5 -> 4) => 949456701234567899\nsamples/bad.csv:1 check-digit info: possible fix: substitute pos 3 (9 -> 4) => 954456701234567899\nsamples/bad.csv:1 check-digit info: possible fix: substitute pos 4 (4 -> 3) => 959356701234567899\nsamples/bad.csv:1 check-digit info: possible fix: substitute pos 5 (5 -> 0) => 959406701234567899\nsamples/bad.csv:1 check-digit info: possible fix: swap pos 6-7 (67 -> 76) => 959457601234567899\nsamples/bad.csv:1 check-digit info: possible fix: swap pos 8-9 (01 -> 10) => 959456710234567899\nsamples/bad.csv:1 check-digit info: possible fix: swap pos 10-11 (23 -> 32) => 959456701324567899\nsamples/bad.csv:1 check-digit info: possible fix: swap pos 14-15 (67 -> 76) => 959456701234576899\nsamples/bad.csv:1 check-digit info: possible fix: swap pos 16-17 (89 -> 98) => 959456701234567989\nsamples/bad.csv:2 check-digit error: invalid check digit 8; expected 7 (18 single-digit substitutions, 4 adjacent swaps)\nsamples/bad.csv:2 check-digit info: possible fix: substitute pos 18 (8 -> 7) => 100000100000000907\nsamples/bad.csv:2 check-digit info: possible fix: substitute pos 1 (1 -> 5) => 500000100000000908\nsamples/bad.csv:2 check-digit info: possible fix: substitute pos 2 (0 -> 9) => 190000100000000908\nsamples/bad.csv:2 check-digit info: possible fix: substitute pos 3 (0 -> 9) => 109000100000000908\nsamples/bad.csv:2 check-digit info: possible fix: substitute pos 4 (0 -> 9) => 100900100000000908\nsamples/bad.csv:2 check-digit info: possible fix: substitute pos 5 (0 -> 9) => 100090100000000908\nsamples/bad.csv:2 check-digit info: possible fix: swap pos 1-2 (10 -> 01) => 010000100000000908\nsamples/bad.csv:2 check-digit info: possible fix: swap pos 6-7 (01 -> 10) => 100001000000000908\nsamples/bad.csv:2 check-digit info: possible fix: swap pos 7-8 (10 -> 01) => 100000010000000908\nsamples/bad.csv:2 check-digit info: possible fix: swap pos 17-18 (08 -> 80) => 100000100000000980\nsamples/bad.csv:3 swap-blindspot info: adjacent 09 at pos 15-16 swaps to valid MIN 100000100000009007; check digit cannot catch this transposition\nsamples/bad.csv:3 swap-blindspot info: adjacent 90 at pos 16-17 swaps to valid MIN 100000100000000097; check digit cannot catch this transposition\nsamples/bad.csv:4 swap-blindspot info: adjacent 09 at pos 16-17 swaps to valid MIN 100000100000000907; check digit cannot catch this transposition\nsamples/bad.csv:5 shape error: wrong length (17 digits; expected 18)\nsamples/bad.csv:6 shape error: wrong length (19 digits; expected 18)\nsamples/bad.csv:7 shape error: invalid characters or separator; expected 18 ASCII digits (or 7-10-1 with dashes)\nsamples/bad.csv:8 shape warning: dashes; flat files expect none\nsamples/bad.csv:9 duplicate error: duplicate MIN 959456701234567898; first seen at samples/bad.csv:8\nsamples/bad.csv:10 shape error: scientific notation (likely spreadsheet export); expected 18 ASCII digits\nsamples/bad.csv:11 shape error: empty MIN\nSummary: files=1 rows=11 checked=6 errors=8 warnings=1 info=24 org-id=skipped\n')
        lines = result.stdout.splitlines()
        self.assertEqual(lines[0], 'samples/bad.csv:1 check-digit error: invalid check digit 9; expected 8 (18 single-digit substitutions, 5 adjacent swaps)')
        self.assertEqual(lines[1], 'samples/bad.csv:1 check-digit info: possible fix: substitute pos 18 (9 -> 8) => 959456701234567898')
        self.assertEqual(lines[12], 'samples/bad.csv:2 check-digit error: invalid check digit 8; expected 7 (18 single-digit substitutions, 4 adjacent swaps)')
        self.assertEqual(lines[-1], 'Summary: files=1 rows=11 checked=6 errors=8 warnings=1 info=24 org-id=skipped')
        self.assertEqual(sum('possible fix: swap' in line for line in lines), 9)
        self.assertEqual(sum('swap-blindspot info:' in line for line in lines), 3)

    def test_edge_cases_json_normal_and_flat_file(self):
        for flag, code, severity in (([], 0, 'warning'), (['--flat-file'], 1, 'error')):
            text = cli(*flag, 'samples/edge-cases.json')
            json_result = cli('--json', *flag, 'samples/edge-cases.json')
            data = json.loads(json_result.stdout)
            self.assertEqual((text.returncode, json_result.returncode), (code, code))
            self.assertEqual((text.stderr, json_result.stderr), ('', ''))
            expected = (f'samples/edge-cases.json:1 shape {severity}: dashes; flat files expect none\n'
                        'samples/edge-cases.json:2 swap-blindspot info: adjacent 09 at pos 15-16 swaps to valid MIN 100000100000009007; check digit cannot catch this transposition\n'
                        'samples/edge-cases.json:2 swap-blindspot info: adjacent 90 at pos 16-17 swaps to valid MIN 100000100000000097; check digit cannot catch this transposition\n'
                        'samples/edge-cases.json:3 swap-blindspot info: adjacent 09 at pos 16-17 swaps to valid MIN 100000100000000907; check digit cannot catch this transposition\n'
                        f'Summary: files=1 rows=3 checked=3 errors={code} warnings={1-code} info=3 org-id=skipped\n')
            self.assertEqual(text.stdout, expected)
            path = 'samples/edge-cases.json'
            self.assertEqual(data, {
                'files': [path], 'flat_file': bool(flag), 'org_id_check': 'skipped',
                'summary': {'files': 1, 'rows': 3, 'checked': 3, 'errors': code,
                            'warnings': 1 - code, 'info': 3, 'exit_code': code},
                'findings': [
                    {'file': path, 'row': 1, 'check_id': 'shape', 'severity': severity,
                     'message': 'dashes; flat files expect none', 'raw': DASHED, 'normalized': VALID},
                    {'file': path, 'row': 2, 'check_id': 'swap-blindspot', 'severity': 'info',
                     'message': 'adjacent 09 at pos 15-16 swaps to valid MIN 100000100000009007; check digit cannot catch this transposition',
                     'raw': '100000100000000907', 'normalized': '100000100000000907'},
                    {'file': path, 'row': 2, 'check_id': 'swap-blindspot', 'severity': 'info',
                     'message': 'adjacent 90 at pos 16-17 swaps to valid MIN 100000100000000097; check digit cannot catch this transposition',
                     'raw': '100000100000000907', 'normalized': '100000100000000907'},
                    {'file': path, 'row': 3, 'check_id': 'swap-blindspot', 'severity': 'info',
                     'message': 'adjacent 09 at pos 16-17 swaps to valid MIN 100000100000000907; check digit cannot catch this transposition',
                     'raw': '100000100000000097', 'normalized': '100000100000000097'},
                ],
            })

    def test_orgids_flag_allowlist_and_zero_warning(self):
        result = cli('--orgids', 'samples/orgids.txt', 'samples/valid.csv')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, 'samples/valid.csv:2 org-id error: Org ID 1000001 not in allow-list\n'
                         'samples/valid.csv:3 org-id error: Org ID 1234567 not in allow-list\n'
                         'samples/valid.csv:4 org-id error: Org ID 9999999 not in allow-list\n'
                         'samples/valid.csv:5 org-id error: Org ID 0000000 not in allow-list\n'
                         'samples/valid.csv:5 org-id warning: Org ID is all zeros (0000000)\n'
                         'Summary: files=1 rows=5 checked=5 errors=4 warnings=1 info=0 org-id=checked\n')
        zero = checked('000000000000000000', orgids={'0000000'})
        self.assertEqual([f.severity for f in zero.findings], ['warning'])
        self.assertEqual(zero.result(['input'])['summary']['exit_code'], 0)
        for content in ('', '# comments\n'):
            self.assertEqual(checked(VALID, orgids=read_orgids(io.StringIO(content))).findings[0].check_id, 'org-id')

    def test_shape_single_trim_and_fail_closed_allowlist(self):
        for value in (VALID + ' ', ' ' + VALID, ' ' + VALID + ' '):
            self.assertEqual(checked(value).findings, [])
        for value in ('  ' + VALID, VALID + '  ', '\t' + VALID, VALID + '\n'):
            self.assertEqual(checked(value).findings[0].message, 'extra whitespace; expected 18 ASCII digits')
        for flat, severity in ((False, 'warning'), (True, 'error')):
            self.assertEqual(checked(DASHED, flat_file=flat).findings[0].severity, severity)
        cases = {'': 'empty MIN', '1' * 17: 'wrong length (17 digits; expected 18)', '1' * 19: 'wrong length (19 digits; expected 18)', '9.59E+17': 'scientific notation (likely spreadsheet export); expected 18 ASCII digits', '9.59456701234568E+17': 'scientific notation (likely spreadsheet export); expected 18 ASCII digits'}
        for value in ('9594567-012345678-98', '١' * 18, VALID[:-1] + 'A'):
            cases[value] = 'invalid characters or separator; expected 18 ASCII digits (or 7-10-1 with dashes)'
        for value, message in cases.items():
            finding = checked(value).findings[0]
            self.assertEqual((finding.message, finding.normalized), (message, None))

    def test_csv_bom_extra_columns_and_short_rows(self):
        self.assertEqual(read_csv(io.StringIO('\ufeffmin,other\n' + VALID + ',x\n')), [VALID])
        self.assertEqual(read_csv(io.StringIO('a,min,z\nx\n\nx,' + VALID + ',y\n')), ['', '', VALID])

    def test_duplicate_across_multiple_files_and_invalid_check_digit(self):
        c = Checker()
        c.check_row('a.csv', 1, DASHED)
        c.check_row('b.json', 1, VALID)
        c.check_row('a.csv', 2, VALID[:-1] + '9')
        c.check_row('b.json', 2, VALID[:-1] + '9')
        duplicates = [f.message for f in c.findings if f.check_id == 'duplicate']
        self.assertEqual(duplicates, [f'duplicate MIN {VALID}; first seen at a.csv:1', f'duplicate MIN {VALID[:-1]}9; first seen at a.csv:2'])
        result = cli('samples/valid.csv', 'samples/edge-cases.json')
        self.assertIn('first seen at samples/valid.csv:1', result.stdout)

    def test_cli_missing_required_options_and_bad_flags_exit_2(self):
        for args in ([], ['--bogus'], ['--orgids']):
            result = cli(*args)
            self.assertEqual((result.returncode, result.stdout), (2, ''))
            self.assertTrue(result.stderr)

    def test_input_errors_exit_2(self):
        for flag in ([], ['--json']):
            for path in ('samples/missing.csv', 'samples/orgids.txt'):
                with self.subTest(flag=flag, path=path):
                    result = cli(*flag, path)
                    self.assertEqual((result.returncode, result.stdout), (2, ''))
                    self.assertTrue(result.stderr)
                    self.assertNotIn('Traceback', result.stderr)

        cases = [
            ('bad.csv', content, False) for content in
            ('', 'other\nx\n', 'min,min\nx,y\n', 'min\n"unclosed')
        ] + [
            ('bad.json', content, False) for content in
            ('{', '{"mins":[NaN]}', '{"mins":[Infinity]}', '{"mins":[-Infinity]}',
             '[]', '{}', '{"mins":[],"extra":1}', '{"mins":1}', '{"mins":[1]}',
             f'{{"mins":["not-a-min"],"mins":["{VALID}"]}}')
        ] + [
            ('orgids.txt', content, True) for content in
            ('123456', '12345678', 'abcdefg', '١٢٣٤٥٦٧')
        ]
        for path, content, is_orgids in cases:
            for flag in ([], ['--json']):
                with self.subTest(path=path, content=content, flag=flag):
                    args = flag + (['--orgids', path, 'samples/valid.csv'] if is_orgids else [path])
                    with patch('builtins.open', side_effect=lambda *args, **kwargs: io.StringIO(content)):
                        code, out, err = run_main(args)
                    self.assertEqual((code, out), (2, ''))
                    self.assertTrue(err)
                    self.assertNotIn('Traceback', err)

        for path, is_orgids in (('bad.csv', False), ('bad.json', False), ('orgids.txt', True)):
            for flag in ([], ['--json']):
                with self.subTest(path=path, flag=flag, problem='invalid UTF-8'):
                    args = flag + (['--orgids', path, 'samples/valid.csv'] if is_orgids else [path])
                    with patch('builtins.open', side_effect=lambda *args, **kwargs: io.TextIOWrapper(io.BytesIO(b'\xff'), encoding='utf-8')):
                        code, out, err = run_main(args)
                    self.assertEqual((code, out), (2, ''))
                    self.assertTrue(err)
                    self.assertNotIn('Traceback', err)


if __name__ == '__main__':
    unittest.main()
