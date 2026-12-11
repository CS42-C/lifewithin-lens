"""Independent random streams.

Every team (and every other unit that owns random draws) gets its own stream,
keyed by crc32 of its code. Adding a team never changes the numbers of the
teams that already exist.
"""
import random
import zlib

from .config import SEED


def stream(*parts) -> random.Random:
    key = ":".join(str(p) for p in parts)
    return random.Random((SEED << 32) ^ zlib.crc32(key.encode("utf-8")))
