"""Reads the files of each bank. A module per bank, with the same three names: NAME, matches and read."""

from pathlib import Path

from ..errors import OutlayError
from . import cash, crelia, norbank, postalis

BANKS = (norbank, crelia, postalis, cash)


def read(path):
    """The expenses of a file, whatever the bank. Its first line tells which one it is."""
    text = _decode(path)
    first = text.partition("\n")[0].strip()
    for bank in BANKS:
        if bank.matches(first):
            return bank.read(text, Path(path).name)
    raise OutlayError(f"{path}: no bank writes a file that starts with {first!r}.")


def _decode(path):
    try:
        content = Path(path).read_bytes()
    except OSError as error:
        raise OutlayError(f"{path}: {error.strerror}.") from None
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return content.decode("cp1252")
