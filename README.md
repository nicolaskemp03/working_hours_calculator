# Working Hours Calculator

Python CLI tool to calculate working hours (8 hours/day, 40 hours/week equivalent) using Chilean holidays from `https://api.boostr.cl/holidays.json`.

## Features

- Calculates working hours for a custom date range (inclusive start and end dates).
- Calculates working hours for the full current year when no dates are provided.
- Shows monthly breakdown for full-year calculation in list format:
  - `- Month : hours`
- Supports JSON export with `-o file.json`.
- Optional pretty table output with `--pretty` for full-year monthly breakdown.
- Restricts all calculations to the current year only.

## Requirements

- Python 3.10+
- Internet access (to read holidays from API)

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
chmod +x working_hours_calculator.py
```

## Usage

### 1) Full current year

```bash
./working_hours_calculator.py
```

Example output:

```text
Working hours for current year (2026): 2008
Monthly breakdown:
- January : 176
- February : 160
...
- December : 184
```

### 2) Specific date range (current year only)

```bash
./working_hours_calculator.py --initial-date 2026-03-01 --final-date 2026-03-31
```

### 3) Export to JSON

```bash
./working_hours_calculator.py -o full_year.json
./working_hours_calculator.py --initial-date 2026-03-01 --final-date 2026-03-31 -o march.json
```

### 4) Pretty monthly table (full year)

```bash
./working_hours_calculator.py --pretty
```

## Expected Error Cases

- Invalid date format:
  - Input: `--initial-date 2026/03/01 --final-date 2026-03-31`
  - Error: `Invalid initial date '2026/03/01'. Use YYYY-MM-DD format.`

- Missing one of the two dates:
  - Input: `--initial-date 2026-03-01`
  - Error: `Provide both initial and final dates, or neither.`

- Start date after end date:
  - Input: `--initial-date 2026-04-10 --final-date 2026-04-01`
  - Error: `Initial date cannot be after final date.`

- Non-current-year range:
  - Input: `--initial-date 2025-03-01 --final-date 2025-03-31`
  - Error: `Date range must be inside the current year (YYYY) only.`

- API/network issues:
  - If the holidays API is unavailable, the script returns an HTTP/connection error.
