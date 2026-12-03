import hashlib

import pytest

from dialbench.cli import main
from dialbench.commit import DOMAIN, commitment, manifest_root, new_seed, verify_reveal
from dialbench.generate import build_split


def test_commitment_roundtrip():
    s = new_seed()
    c = commitment(s)
    assert c == hashlib.sha256((DOMAIN + s).encode()).hexdigest()
    assert verify_reveal(s, c)
    assert not verify_reveal(new_seed(), c)


def test_commitment_rejects_bad_seed():
    with pytest.raises(ValueError):
        commitment("not-hex")


def test_manifest_root_changes_with_items():
    a = build_split("s1", ["arith"], [0.5], per_cell=3)
    b = build_split("s2", ["arith"], [0.5], per_cell=3)
    assert manifest_root(a) != manifest_root(b)
    assert manifest_root(a) == manifest_root(build_split("s1", ["arith"], [0.5], per_cell=3))


def test_cli_refuses_to_write_heldout(tmp_path, monkeypatch):
    monkeypatch.setenv("DIALBENCH_HELDOUT_SEED", new_seed())
    assert main(["generate", "--split", "heldout", "--out", str(tmp_path / "x.jsonl")]) == 2
    assert not (tmp_path / "x.jsonl").exists()


def test_cli_reveal_check(tmp_path, capsys):
    s = new_seed()
    f = tmp_path / "C.txt"
    f.write_text(commitment(s) + "\n")
    assert main(["reveal-check", s, "--commitment-file", str(f)]) == 0
    assert main(["reveal-check", new_seed(), "--commitment-file", str(f)]) == 1


def test_published_commitment_file_is_well_formed():
    from pathlib import Path

    line = (Path(__file__).parent.parent / "COMMITMENT.txt").read_text().split()[0]
    assert len(line) == 64 and all(c in "0123456789abcdef" for c in line)


def test_redact_strips_item_content(tmp_path):
    import json

    src = tmp_path / "a.jsonl"
    src.write_text(
        json.dumps({"instance_id": "x", "correct": True, "answer": "7", "predicted": "7", "output": "..."})
        + "\n"
    )
    assert main(["redact", str(src), str(tmp_path / "b.jsonl")]) == 0
    rec = json.loads((tmp_path / "b.jsonl").read_text())
    assert rec == {"instance_id": "x", "correct": True}
