"""Writes a copy of a CSV file with semicolons between the columns."""

import argparse
import csv


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="CSV file with commas")
    args = parser.parse_args(argv)

    target = args.file.removesuffix(".csv") + "-semicolons.csv"
    with open(args.file, newline="") as source, open(target, "w", newline="") as copy:
        csv.writer(copy, delimiter=";", lineterminator="\n").writerows(csv.reader(source))
    print(f"Copy written to {target}")


if __name__ == "__main__":
    main()
