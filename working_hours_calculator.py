#!/Users/nicolasherrera/Library/CloudStorage/OneDrive-EVERTEC/DEV/working_hours_calculator/.venv/bin/python

import argparse
import calendar
import json
import sys
from datetime import date, datetime, timedelta

import requests


class WorkingHoursCalculator:
    API_URL = "https://api.boostr.cl/holidays.json"
    HOURS_PER_WORKDAY = 8

    def __init__(self, api_url=API_URL):
        self.api_url = api_url

    @staticmethod
    def _current_year():
        return date.today().year

    @staticmethod
    def _parse_input_date(value, field_name):
        if isinstance(value, date):
            return value

        if isinstance(value, str):
            try:
                return datetime.strptime(value, "%Y-%m-%d").date()
            except ValueError as exc:
                raise ValueError(
                    f"Invalid {field_name} date '{value}'. Use YYYY-MM-DD format."
                ) from exc

        raise TypeError(f"{field_name} must be a date object or YYYY-MM-DD string.")

    def _fetch_holidays(self):
        headers = {"accept": "application/json"}
        response = requests.get(self.api_url, headers=headers, timeout=15)
        response.raise_for_status()

        payload = response.json()
        if payload.get("status") != "success" or not isinstance(payload.get("data"), list):
            raise ValueError("Unexpected response format from holidays API.")

        current_year = self._current_year()
        holidays = set()

        for entry in payload["data"]:
            holiday_date = datetime.strptime(entry["date"], "%Y-%m-%d").date()
            if holiday_date.year == current_year:
                holidays.add(holiday_date)

        return holidays

    def _validate_current_year_range(self, start_date, end_date):
        current_year = self._current_year()

        if start_date.year != current_year or end_date.year != current_year:
            raise ValueError(
                f"Date range must be inside the current year ({current_year}) only."
            )

        if start_date > end_date:
            raise ValueError("Initial date cannot be after final date.")

    def _working_days_in_range(self, start_date, end_date, holidays):
        working_days = 0
        day = start_date

        while day <= end_date:
            if day.weekday() < 5 and day not in holidays:
                working_days += 1
            day += timedelta(days=1)

        return working_days

    def calculate_working_hours(self, initial_date=None, final_date=None):
        current_year = self._current_year()

        if initial_date is None and final_date is None:
            start_date = date(current_year, 1, 1)
            end_date = date(current_year, 12, 31)
        elif initial_date is None or final_date is None:
            raise ValueError("Provide both initial and final dates, or neither.")
        else:
            start_date = self._parse_input_date(initial_date, "initial")
            end_date = self._parse_input_date(final_date, "final")

        self._validate_current_year_range(start_date, end_date)
        holidays = self._fetch_holidays()
        working_days = self._working_days_in_range(start_date, end_date, holidays)

        return working_days * self.HOURS_PER_WORKDAY

    def calculate_current_year_breakdown(self):
        current_year = self._current_year()
        holidays = self._fetch_holidays()
        breakdown = {}
        total_hours = 0

        for month in range(1, 13):
            start_date = date(current_year, month, 1)

            if month == 12:
                end_date = date(current_year, 12, 31)
            else:
                end_date = date(current_year, month + 1, 1) - timedelta(days=1)

            working_days = self._working_days_in_range(start_date, end_date, holidays)
            month_hours = working_days * self.HOURS_PER_WORKDAY
            breakdown[calendar.month_name[month]] = month_hours
            total_hours += month_hours

        return breakdown, total_hours


def _export_json(file_path, payload):
    with open(file_path, "w", encoding="utf-8") as output_file:
        json.dump(payload, output_file, ensure_ascii=False, indent=2)
        output_file.write("\n")


def _print_monthly_breakdown(breakdown, pretty=False):
    if not pretty:
        for month_name, hours in breakdown.items():
            print(f"- {month_name} : {hours}")
        return

    month_width = max(len(month) for month in breakdown)
    hours_width = max(len(str(value)) for value in breakdown.values())
    border = f"+-{'-' * (month_width + 2)}-+-{'-' * (hours_width + 2)}-+"

    print(border)
    print(
        f"| {'Month'.ljust(month_width)} | {'Hours'.rjust(hours_width)} |"
    )
    print(border)
    for month_name, hours in breakdown.items():
        print(f"| {month_name.ljust(month_width)} | {str(hours).rjust(hours_width)} |")
    print(border)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Calculate working hours for a date range in the current year."
    )
    parser.add_argument(
        "--initial-date",
        dest="initial_date",
        help="Initial date in YYYY-MM-DD format (current year only).",
    )
    parser.add_argument(
        "--final-date",
        dest="final_date",
        help="Final date in YYYY-MM-DD format (current year only).",
    )
    parser.add_argument(
        "-o",
        "--output",
        dest="output_file",
        help="Export result to JSON file (example: -o result.json).",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Print full-year monthly breakdown in table format.",
    )

    args = parser.parse_args(argv)

    calculator = WorkingHoursCalculator()

    try:
        if args.initial_date and args.final_date:
            hours = calculator.calculate_working_hours(args.initial_date, args.final_date)
            print(
                f"Working hours from {args.initial_date} to {args.final_date}: {hours}"
            )

            if args.output_file:
                payload = {
                    "type": "range",
                    "initial_date": args.initial_date,
                    "final_date": args.final_date,
                    "working_hours": hours,
                }
                _export_json(args.output_file, payload)
                print(f"JSON export created: {args.output_file}")
        else:
            breakdown, total_hours = calculator.calculate_current_year_breakdown()
            current_year = date.today().year
            print(f"Working hours for current year ({current_year}): {total_hours}")
            print("Monthly breakdown:")
            _print_monthly_breakdown(breakdown, pretty=args.pretty)

            if args.output_file:
                payload = {
                    "type": "year",
                    "year": current_year,
                    "total_working_hours": total_hours,
                    "monthly_breakdown_hours": breakdown,
                }
                _export_json(args.output_file, payload)
                print(f"JSON export created: {args.output_file}")

        return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
