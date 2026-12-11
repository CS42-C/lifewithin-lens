"""Read CSV seeds (the source of truth)."""
import csv

from .config import SEEDS


def load(name: str) -> list[dict]:
    with open(SEEDS / f"{name}.csv", newline="", encoding="utf-8") as fh:
        return [dict(row) for row in csv.DictReader(fh)]
