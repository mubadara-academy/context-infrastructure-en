#!/usr/bin/env python3
"""Compare one period in a CSV file with the period before it.

python3 tools/stats.py example/data/deliveries.csv --end 2026-11-28 \
    --sum orders delivered on_time --rate on_time/delivered --by hub shift

Export a CSV from your website, newsletter, shop or social account and use it the same way.
Empty cells are listed, never counted as zero. Nothing is sent anywhere.
"""
import argparse
import csv
import datetime as dt
import sys


def number(text):
    return float(text.replace(",", "").replace("%", "").strip())


def load(path, date_col, columns):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        lost = [c for c in [date_col, *columns] if c not in (reader.fieldnames or [])]
        if lost:
            raise ValueError(f"column not found: {', '.join(lost)}. The file has: {', '.join(reader.fieldnames or [])}")
        rows = []
        for line, row in enumerate(reader, 2):
            try:
                row["_date"] = dt.date.fromisoformat(row[date_col].strip()[:10])
            except ValueError:
                raise ValueError(f"line {line}: the date {row[date_col]!r} is not written as YYYY-MM-DD") from None
            row["_line"] = line
            rows.append(row)
    return rows


def total(rows, col):
    return sum(number(r[col]) for r in rows if r[col].strip())


def rate(rows, top, bottom):
    full = [r for r in rows if r[top].strip() and r[bottom].strip()]
    below = total(full, bottom)
    return 100 * total(full, top) / below if below else None


def show(value, percent=False):
    if value is None:
        return "-"
    return f"{value:.1f}%" if percent else f"{value:,.0f}" if value == int(value) else f"{value:,.2f}"


def report(rows, end, days, sums, rates, by):
    start = end - dt.timedelta(days=days - 1)
    old_end = start - dt.timedelta(days=1)
    old_start = old_end - dt.timedelta(days=days - 1)
    now = [r for r in rows if start <= r["_date"] <= end]
    old = [r for r in rows if old_start <= r["_date"] <= old_end]
    out = [f"| | {old_start} to {old_end} | {start} to {end} | Change |", "|---|---|---|---|"]

    def add(name, a, b):
        for c in sums:
            x, y = total(a, c) if a else None, total(b, c) if b else None
            diff = "-" if x is None or y is None or not x else f"{100 * (y - x) / x:+.1f}%"
            out.append(f"| {name}{c} | {show(x)} | {show(y)} | {diff} |")
        for top, bottom in rates:
            x, y = rate(a, top, bottom), rate(b, top, bottom)
            diff = "-" if x is None or y is None else f"{y - x:+.1f} points"
            out.append(f"| {name}{top} / {bottom} | {show(x, True)} | {show(y, True)} | {diff} |")

    add("", old, now)
    if by:
        key = lambda r: " / ".join(r[c] for c in by)
        for group in sorted({key(r) for r in old + now}):
            add(f"{group}: ", [r for r in old if key(r) == group], [r for r in now if key(r) == group])
    notes = []
    for name, part in (("earlier", old), ("latest", now)):
        seen = len({r["_date"] for r in part})
        if seen < days:
            notes.append(f"The {name} period has data for {seen} of {days} days.")
    columns = dict.fromkeys([*sums, *(c for pair in rates for c in pair)])
    for r in old + now:
        for c in columns:
            if not r[c].strip():
                notes.append(f"Missing: {c} on {r['_date']} (line {r['_line']}).")
    return "\n".join(out + ([""] + [f"- {n}" for n in notes] if notes else []))


def main():
    p = argparse.ArgumentParser(description="Compare one period in a CSV file with the period before it.")
    p.add_argument("file")
    p.add_argument("--end", help="last day of the period, YYYY-MM-DD (default: last day in the file)")
    p.add_argument("--days", type=int, default=7)
    p.add_argument("--date-column", default="date")
    p.add_argument("--sum", nargs="+", default=[], metavar="COLUMN")
    p.add_argument("--rate", nargs="+", default=[], metavar="TOP/BOTTOM")
    p.add_argument("--by", nargs="+", default=[], metavar="COLUMN")
    a = p.parse_args()
    try:
        rates = [tuple(r.split("/")) for r in a.rate]
        if any(len(r) != 2 for r in rates) or not (a.sum or rates) or a.days < 1:
            raise ValueError("use --sum COLUMN or --rate TOP/BOTTOM, and at least 1 day")
        rows = load(a.file, a.date_column, [*a.sum, *a.by, *(c for r in rates for c in r)])
        if not rows:
            raise ValueError("the file has no rows")
        end = dt.date.fromisoformat(a.end) if a.end else max(r["_date"] for r in rows)
        print(report(rows, end, a.days, a.sum, rates, a.by))
    except (ValueError, OSError) as e:
        print(f"Could not make the report: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
