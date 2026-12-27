"""Adds up the expenses of a CSV file by category."""

import argparse
import csv
from collections import defaultdict


def total_by_category(rows):
    totals = defaultdict(float)
    for row in rows:
        totals[row["category"]] += float(row["amount"])
    return dict(totals)


def format_summary(totals):
    lines = [f"{category}: {amount:.2f}" for category, amount in sorted(totals.items())]
    lines.append(f"total: {sum(totals.values()):.2f}")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="CSV file with the columns date, category and amount")
    parser.add_argument("--out", default="summary.txt", help="file in which the summary is written")
    args = parser.parse_args(argv)

    with open(args.file, newline="") as source:
        totals = total_by_category(csv.DictReader(source))
    with open(args.out, "w") as target:
        target.write(format_summary(totals))
    print(f"Summary written to {args.out}")


if __name__ == "__main__":
    main()
