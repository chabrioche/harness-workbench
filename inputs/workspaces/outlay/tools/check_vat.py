"""Compares the VAT that outlay computes with the exact one, and prints each amount that it tries."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from outlay import money  # noqa: E402
from outlay.services import vat  # noqa: E402

RATE = 20


def exact(cents):
    """With integers only: half a cent goes up."""
    return (2 * cents * RATE + 100 + RATE) // (2 * (100 + RATE))


def main():
    differences = 0
    for cents in range(1, 3001):
        expected, found = exact(cents), vat.included(cents, RATE)
        differences += expected != found
        print(f"{money.show(cents)}: expected {money.show(expected)}, found {money.show(found)}, "
              f"{'ok' if expected == found else 'DIFFERENT'}")
    print(f"{differences} differences")
    return 1 if differences else 0


if __name__ == "__main__":
    sys.exit(main())
