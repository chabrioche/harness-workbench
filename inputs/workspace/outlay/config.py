"""The settings, in outlay.toml. Its paths start from the folder of this file."""

import tomllib
from dataclasses import dataclass
from pathlib import Path

from .errors import OutlayError


@dataclass(frozen=True)
class Settings:
    database: Path
    data: Path
    reports: Path
    vat_rate: int


def load(path):
    path = Path(path)
    try:
        content = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        content = {}
    except tomllib.TOMLDecodeError as error:
        raise OutlayError(f"{path}: {error}") from None
    files, folder = content.get("files", {}), path.parent
    return Settings(
        database=folder / files.get("database", "outlay.db"),
        data=folder / files.get("data", "data"),
        reports=folder / files.get("reports", "reports"),
        vat_rate=content.get("vat", {}).get("rate", 20),
    )
