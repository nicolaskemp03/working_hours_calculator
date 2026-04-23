# Technical Documentation

## Overview

The project exposes a command-line tool that computes working hours by:

1. Accepting either:
   - no dates (full current year), or
   - `initial_date` + `final_date` (range mode)
2. Calling the holidays API (`https://api.boostr.cl/holidays.json`)
3. Excluding Saturdays, Sundays, and holiday dates
4. Multiplying valid working days by `8` hours/day

The script is intentionally restricted to the current year because the API only returns current-year holidays.

## Why these design decisions

- **Object-oriented structure (`WorkingHoursCalculator`)**
  - Keeps holiday retrieval, validations, and calculations grouped in one reusable unit.
  - Makes future extension easier (different country API, different daily hours, local cache, etc.).

- **Dedicated `main()` outside the class**
  - Separates CLI concerns (arg parsing, printing, error handling) from business logic.
  - Improves testability because the class can be used directly without CLI.

- **Date parsing and validation before calculation**
  - Prevents invalid input from reaching low-level logic.
  - Guarantees deterministic behavior.

- **Current-year enforcement**
  - Avoids misleading results from missing holiday data in past/future years.

- **Monthly breakdown only for full-year mode**
  - Matches the requirement to provide month-level detail for full-year calculation.

- **JSON export option (`-o`)**
  - Allows integration with other scripts/pipelines.

## Module-level imports

- `argparse`: parses CLI arguments.
- `calendar`: provides month names.
- `json`: writes export payloads.
- `sys`: writes human-readable errors to stderr and returns exit code.
- `datetime` (`date`, `datetime`, `timedelta`): date parsing and iteration.
- `requests`: calls holidays API.

## Class: `WorkingHoursCalculator`

### Class constants

- `API_URL`: holiday API endpoint.
- `HOURS_PER_WORKDAY`: fixed daily hours (`8`).

### `__init__(self, api_url=API_URL)`

Stores API URL on the instance. Making it a parameter allows custom endpoints in tests.

### `@staticmethod _current_year()`

Returns `date.today().year`.

**Decorator explanation (`@staticmethod`):**
- A static method does not depend on instance state (`self`) or class state (`cls`).
- It is grouped inside the class for organization, not for polymorphism.

### `@staticmethod _parse_input_date(value, field_name)`

Accepts either a `date` object or `YYYY-MM-DD` string.

- If `date`: returns as-is.
- If string: parses and returns a `date`.
- If malformed string: raises `ValueError` with precise message.
- If unsupported type: raises `TypeError`.

### `_fetch_holidays(self)`

Calls the API with:

- URL: `self.api_url`
- Header: `accept: application/json`
- Timeout: `15` seconds

Behavior:

1. Validates HTTP response (`raise_for_status()`).
2. Validates payload shape (`status == "success"` and `data` is a list).
3. Converts each holiday `date` string to `datetime.date`.
4. Keeps only current-year holidays.
5. Returns a `set[date]` for O(1) membership checks while iterating days.

### `_validate_current_year_range(self, start_date, end_date)`

Validates:

- both dates are inside current year
- `start_date <= end_date`

Raises `ValueError` on failures.

### `_working_days_in_range(self, start_date, end_date, holidays)`

Inclusive day iteration (`while day <= end_date`):

- counts day if weekday (`0..4`) and not in holiday set
- skips weekends and holidays

Returns count of working days.

### `calculate_working_hours(self, initial_date=None, final_date=None)`

Range calculator.

- If both `None`: defaults to Jan 1 to Dec 31 of current year.
- If only one provided: raises `ValueError`.
- Parses and validates dates.
- Fetches holidays.
- Counts working days and returns `working_days * 8`.

### `calculate_current_year_breakdown(self)`

Full-year monthly calculator.

- Iterates months 1..12.
- Computes each month start/end.
- Reuses `_working_days_in_range`.
- Builds dictionary: `{MonthName: hours}`.
- Returns tuple: `(breakdown_dict, total_hours)`.

## Function: `_export_json(file_path, payload)`

Writes UTF-8 JSON with `indent=2` plus trailing newline.

## Function: `main(argv=None)`

CLI entrypoint.

Arguments:

- `--initial-date YYYY-MM-DD`
- `--final-date YYYY-MM-DD`
- `-o/--output file.json`
- `--pretty` (table view for full-year monthly breakdown)

Flow:

1. Parse args.
2. Instantiate calculator.
3. If both dates provided:
   - calculate range hours
   - print result
   - optionally export JSON
4. If no dates:
   - calculate full-year breakdown and total
   - print total
   - print monthly list as `- Month : hours` (default)
   - if `--pretty` is used, print an ASCII table instead
   - optionally export JSON
5. On any exception:
   - print `Error: ...` to stderr
   - return exit code `1`

`if __name__ == "__main__": raise SystemExit(main())` makes the file executable as script while keeping `main()` reusable.

## JSON export structure

### Range mode

```json
{
  "type": "range",
  "initial_date": "2026-03-01",
  "final_date": "2026-03-31",
  "working_hours": 176
}
```

### Full-year mode

```json
{
  "type": "year",
  "year": 2026,
  "total_working_hours": 2008,
  "monthly_breakdown_hours": {
    "January": 176
  }
}
```

## Error behavior reference

- Wrong format -> clear parse error.
- Missing one date -> explicit argument consistency error.
- End before start -> explicit ordering error.
- Out-of-year date -> explicit current-year restriction.
- API unavailable -> `requests` exception is surfaced.
