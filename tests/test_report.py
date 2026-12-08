import json

from dialbench.cli import main
from dialbench.generate import build_split


def test_analyze_keeps_heldout_out_of_plot_and_reports_missing_pairs(tmp_path):
    first, second = [
        build_split(seed, ["arith"], [0.5], per_cell=1)[0]
        for seed in ("report-test-a", "report-test-b")
    ]
    assert first.instance_id == second.instance_id and first.digest() != second.digest()
    shape = {"family": first.family, "dial": first.dial, "instance_id": first.instance_id}
    # A and C saw the same item. B saw a different item with the same coordinate.
    rows = [
        dict(shape, model="A", digest=first.digest(), correct=True),
        dict(shape, model="B", digest=second.digest(), correct=True, truncated=True),
        dict(shape, model="C", digest=first.digest(), correct=False),
    ]
    dev = tmp_path / "dev.jsonl"
    dev.write_text("".join(json.dumps(r) + "\n" for r in rows))
    mixed = tmp_path / "mixed.jsonl"
    hold = dict(rows[0], split="heldout", correct=False)
    mixed.write_text(dev.read_text() + json.dumps(hold) + "\n")

    dev_out, mixed_out = tmp_path / "dev", tmp_path / "mixed"
    for src, dst in ((dev, dev_out), (mixed, mixed_out)):
        assert main(["analyze", str(src), "--out-dir", str(dst), "--reps", "3"]) == 0
    assert (dev_out / "collapse_curves.png").read_bytes() == (mixed_out / "collapse_curves.png").read_bytes()
    summary = json.loads((mixed_out / "summary.json").read_text())
    assert summary["per_model"]["A"]["accuracy"] == 1.0
    assert summary["per_model"]["B"]["accuracy"] == 0.0
    assert summary["heldout_check"]["A"]["heldout"][:2] == [0, 1]

    text = (mixed_out / "RESULTS.md").read_text()
    pair_table = text.split("## Paired comparisons")[1].split("## ")[0]
    lines = [line for line in pair_table.splitlines() if line.startswith("|")]
    assert all(line.count("|") == 8 for line in lines)
    assert "Holm p" in lines[0]
    assert lines[2] == "| A | C | 1 | 1 | 0 | 1 | 1 |"
    assert "| A | B | 0 | 0 | 0 | — | — |" in lines
    assert "| A | > 1.0 (no collapse on grid) |" in text
    assert "| B | < 0.0 (below grid) |" in text
