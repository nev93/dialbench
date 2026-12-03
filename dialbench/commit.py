"""Commit-reveal for the held-out split.

The held-out master seed is a secret 256-bit hex string. Before any held-out instance is
generated or run, we publish

    commitment = SHA-256("dialbench-heldout-v1:" + seed_hex)

in ``COMMITMENT.txt`` and anchor that file in Bitcoin with OpenTimestamps. When the held-out
study reports, the seed is revealed; anyone can then check it against the commitment and
regenerate every held-out item byte for byte. Results published before the reveal carry a
manifest root (SHA-256 over the per-item digests) so the items cannot be swapped afterwards.
"""

from __future__ import annotations

import hashlib
import os
import secrets
from pathlib import Path

from .core import Instance

DOMAIN = "dialbench-heldout-v1:"
SEED_ENV = "DIALBENCH_HELDOUT_SEED"
SEED_FILE_ENV = "DIALBENCH_HELDOUT_SEED_FILE"


def new_seed() -> str:
    return secrets.token_hex(32)


def commitment(seed_hex: str) -> str:
    if len(seed_hex) != 64 or any(c not in "0123456789abcdef" for c in seed_hex):
        raise ValueError("seed must be 64 lower-case hex characters")
    return hashlib.sha256((DOMAIN + seed_hex).encode()).hexdigest()


def verify_reveal(seed_hex: str, published: str) -> bool:
    return secrets.compare_digest(commitment(seed_hex), published.strip().lower())


def load_seed() -> str:
    """Read the secret seed from $DIALBENCH_HELDOUT_SEED or the file named by
    $DIALBENCH_HELDOUT_SEED_FILE. The seed is never stored in this repository."""
    if os.environ.get(SEED_ENV):
        return os.environ[SEED_ENV].strip()
    path = os.environ.get(SEED_FILE_ENV)
    if path and Path(path).is_file():
        return Path(path).read_text().strip()
    raise RuntimeError(f"held-out seed not available: set {SEED_ENV} or {SEED_FILE_ENV}")


def manifest_root(instances: list[Instance]) -> str:
    """SHA-256 over the newline-joined per-item digests, in split order."""
    joined = "\n".join(i.digest() for i in instances)
    return hashlib.sha256(joined.encode()).hexdigest()
