"""Offline checks for synthetic Mortgage Identification Numbers."""
import csv
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Iterable, Optional, TextIO


class InputError(Exception):
    pass


class AlgorithmDisagreementError(Exception):
    pass


def check_digit_carry(base17: str) -> tuple[int, int]:
    carry = total = 0
    for i in range(16, -1, -2):
        prod = int(base17[i]) * 2 + carry
        carry = prod // 10
        total += prod % 10
    total += carry + sum(int(base17[i]) for i in range(1, 17, 2))
    return total, (10 - total % 10) % 10


def check_digit_luhn(base17: str) -> tuple[int, int]:
    total = 0
    for i, char in enumerate(base17):
        digit = int(char)
        if i % 2 == 0:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total, (10 - total % 10) % 10


def read_csv(stream: TextIO) -> list[str]:
    try:
        reader = csv.reader(stream, strict=True)
        header = next(reader, None)
        if not header:
            raise InputError('empty CSV')
        header[0] = header[0].removeprefix('\ufeff')
        if header.count('min') != 1:
            raise InputError('CSV must contain exactly one min header')
        index = header.index('min')
        return [row[index] if len(row) > index else '' for row in reader]
    except csv.Error as exc:
        raise InputError('invalid CSV') from exc


def read_json(stream: TextIO) -> list[str]:
    def reject_constant(value: str) -> None:
        raise ValueError('invalid constant')

    def reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
        obj: dict[str, object] = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f'duplicate key: {key}')
            obj[key] = value
        return obj

    try:
        data = json.load(stream, parse_constant=reject_constant, object_pairs_hook=reject_duplicate_keys)
    except (ValueError, RecursionError) as exc:
        raise InputError('invalid JSON') from exc
    if not isinstance(data, dict) or set(data) != {'mins'} or not isinstance(data['mins'], list) or not all(isinstance(x, str) for x in data['mins']):
        raise InputError('JSON must contain only a mins list of strings')
    return data['mins']


def read_orgids(stream: TextIO) -> set[str]:
    result = set()
    for raw in stream:
        line = raw.split('#', 1)[0].strip()
        if line:
            if not re.fullmatch(r'[0-9]{7}', line, re.ASCII):
                raise InputError('invalid Org ID allow-list')
            result.add(line)
    return result


def load_file(path: str) -> list[str]:
    suffix = Path(path).suffix.lower()
    if suffix not in ('.csv', '.json'):
        raise InputError(f'unsupported file extension: {path}')
    try:
        with open(path, encoding='utf-8', newline='') as stream:
            return read_csv(stream) if suffix == '.csv' else read_json(stream)
    except (OSError, UnicodeError) as exc:
        raise InputError(f'cannot read input file: {path}') from exc


def load_orgids(path: str) -> set[str]:
    try:
        with open(path, encoding='utf-8') as stream:
            return read_orgids(stream)
    except (OSError, UnicodeError) as exc:
        raise InputError(f'cannot read Org ID file: {path}') from exc


@dataclass
class Finding:
    file: str
    row: int
    check_id: str
    severity: str
    message: str
    raw: str
    normalized: Optional[str]


class Checker:
    def __init__(self, flat_file: bool = False, orgids: Optional[set[str]] = None,
                 verifier: Callable[[str], tuple[int, int]] = check_digit_luhn):
        self.flat_file = flat_file
        self.orgids = orgids
        self.verifier = verifier
        self.findings: list[Finding] = []
        self.seen: dict[str, tuple[str, int]] = {}
        self.rows = self.checked = 0

    def expected(self, base: str) -> int:
        a = check_digit_carry(base)[1]
        if a != self.verifier(base)[1]:
            raise AlgorithmDisagreementError('check digit algorithms disagree')
        return a

    def valid(self, value: str) -> bool:
        return int(value[17]) == self.expected(value[:17])

    def check_row(self, file: str, row: int, raw: str) -> None:
        self.rows += 1
        s = raw
        if s.startswith(' '):
            s = s[1:]
        if s.endswith(' '):
            s = s[:-1]
        normalized: Optional[str] = None

        def emit(check: str, severity: str, message: str) -> None:
            self.findings.append(Finding(file, row, check, severity, message, raw, normalized))

        if not s:
            message = 'empty MIN'
        elif s[0].isspace() or s[-1].isspace():
            message = 'extra whitespace; expected 18 ASCII digits'
        elif re.fullmatch(r'[+-]?[0-9]+(?:\.[0-9]+)?[eE][+-]?[0-9]+', s, re.ASCII):
            message = 'scientific notation (likely spreadsheet export); expected 18 ASCII digits'
        elif re.fullmatch(r'[0-9]{7}-[0-9]{10}-[0-9]', s, re.ASCII):
            normalized = s.replace('-', '')
            emit('shape', 'error' if self.flat_file else 'warning', 'dashes; flat files expect none')
        elif re.fullmatch(r'[0-9]{18}', s, re.ASCII):
            normalized = s
        elif re.fullmatch(r'[0-9]+', s, re.ASCII):
            message = f'wrong length ({len(s)} digits; expected 18)'
        else:
            message = 'invalid characters or separator; expected 18 ASCII digits (or 7-10-1 with dashes)'
        if normalized is None:
            emit('shape', 'error', message)
            return

        self.checked += 1
        expected = self.expected(normalized[:17])
        if int(normalized[17]) != expected:
            subs = []
            for index in [17, *range(17)]:
                for digit in '0123456789':
                    if digit != normalized[index]:
                        candidate = normalized[:index] + digit + normalized[index + 1:]
                        if self.valid(candidate):
                            subs.append((index, digit, candidate))
            swaps = []
            for index in range(17):
                pair = normalized[index:index + 2]
                if pair[0] != pair[1]:
                    candidate = normalized[:index] + pair[::-1] + normalized[index + 2:]
                    if self.valid(candidate):
                        swaps.append((index, pair, candidate))
            emit('check-digit', 'error', f'invalid check digit {normalized[17]}; expected {expected} ({len(subs)} single-digit substitutions, {len(swaps)} adjacent swaps)')
            for index, digit, candidate in subs[:6]:
                emit('check-digit', 'info', f'possible fix: substitute pos {index + 1} ({normalized[index]} -> {digit}) => {candidate}')
            for index, pair, candidate in swaps:
                emit('check-digit', 'info', f'possible fix: swap pos {index + 1}-{index + 2} ({pair} -> {pair[::-1]}) => {candidate}')
        else:
            for index in range(17):
                pair = normalized[index:index + 2]
                if pair in ('09', '90'):
                    candidate = normalized[:index] + pair[::-1] + normalized[index + 2:]
                    emit('swap-blindspot', 'info', f'adjacent {pair} at pos {index + 1}-{index + 2} swaps to valid MIN {candidate}; check digit cannot catch this transposition')
        if self.orgids is not None:
            org = normalized[:7]
            if org not in self.orgids:
                emit('org-id', 'error', f'Org ID {org} not in allow-list')
            if org == '0000000':
                emit('org-id', 'warning', 'Org ID is all zeros (0000000)')
        if normalized in self.seen:
            first_file, first_row = self.seen[normalized]
            emit('duplicate', 'error', f'duplicate MIN {normalized}; first seen at {first_file}:{first_row}')
        else:
            self.seen[normalized] = (file, row)

    def result(self, files: list[str]) -> dict:
        counts = {severity: sum(f.severity == severity for f in self.findings) for severity in ('error', 'warning', 'info')}
        return {'files': files, 'flat_file': self.flat_file,
                'org_id_check': 'checked' if self.orgids is not None else 'skipped',
                'summary': {'files': len(files), 'rows': self.rows, 'checked': self.checked,
                            'errors': counts['error'], 'warnings': counts['warning'], 'info': counts['info'],
                            'exit_code': int(counts['error'] > 0)},
                'findings': [asdict(f) for f in self.findings]}
