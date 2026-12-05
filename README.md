# min-check

Offline validator for synthetic 18-digit Mortgage Identification Numbers (MINs), check digits, and Org ID membership.

[![Checks](https://github.com/bde-labs/min-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/min-check/actions/workflows/checks.yml) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue) ![Zero Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen) ![MIT License](https://img.shields.io/badge/license-MIT-green)

## Quickstart

Run directly with `uvx` or install with `pipx` (Python 3.10+, zero dependencies):

```sh
# Run without installing
uvx --from git+https://github.com/bde-labs/min-check min-check path/to/mins.csv

# Or install as a CLI command
pipx install git+https://github.com/bde-labs/min-check
min-check --orgids path/to/orgids.txt path/to/mins.csv

# Or clone the repository and run on a bundled sample
git clone https://github.com/bde-labs/min-check.git && cd min-check
python3 -B -m min_check samples/valid.csv
```

The bundled synthetic sample exits 0:

```
Summary: files=1 rows=5 checked=5 errors=0 warnings=0 info=0 org-id=skipped
```

## Overview

An offline engineering demo for made-up Mortgage Identification Numbers (MINs). This is not official MERS software. It is not legal or compliance advice. No real loan, member, or Org ID appears in the samples. The public manual's worked MIN is included as an example.

A MIN has a 7-digit Org ID, a 10-digit Sequence Number, and one check digit. The Release 29.0 "Mod 10 Weight 2" rule works right to left across the first 17 digits. Double every other digit, starting at the right. Carry each tens digit into the next doubled digit and add the final carry. Add the remaining undoubled digits. The check digit makes the sum a multiple of ten. For `959456701234567898`, the sum is 82 and the check digit is 8.

The same result follows from standard Luhn arithmetic. This equivalence is derived from the printed algorithm and worked example; no MERS document uses the name "Luhn". The check digit cannot detect adjacent `09` and `90` swaps. A valid check digit does not prove a MIN is registered, active, or assigned to the right loan.

MINs appear in loan-delivery data as ULDD data point 401 and MISMO `MERS_MIN`. The historical MERS 1-2-3 prefix `1230000` is documented only; this tool does not enforce it.

The members-only Integration Handbook is the authority and was not read. Org ID membership is a caller-supplied input, not a registry lookup.

References:

- MERS System Procedures Manual, Release 26.1, effective May 17, 2026.
- MERS System Procedures Manual, Release 29.0, effective August 31, 2015, printed pages 30–31.
- MERS eRegistry Procedures Manual, Release 16.25, effective February 10, 2020.

Run from this directory with Python 3.10 or later. CSV files must have one `min` header. JSON files must contain only a `mins` array of strings. An optional Org ID file has one seven-digit ID per line and supports `#` comments.

```sh
python3 -B -m min_check samples/valid.csv
python3 -B -m min_check --json samples/edge-cases.json
python3 -B -m min_check --flat-file samples/edge-cases.json
python3 -B -m min_check --orgids samples/orgids.txt samples/valid.csv
bash check
```

Exit status is 0 when there are no errors, 1 for findings with errors, 2 for usage or input errors, and 3 if the two check digit methods disagree. Warnings and informational findings do not cause failure. No network access or external packages are needed.

## Contributing

Bug reports and sanitized fixtures are welcome. Open an [issue](https://github.com/bde-labs/min-check/issues) or start a [discussion](https://github.com/bde-labs/min-check/discussions). Run `bash check` from the repository root to verify all tests offline.
