import json

from dialbench.generate import build_split
from dialbench.harness import Reply, extract_answer, run, score


def test_extract_answer_last_line():
    assert extract_answer("ANSWER: 3\nthinking...\nANSWER: 42") == "42"
    assert extract_answer("answer : **17**") == "**17**"
    assert extract_answer("no final line") is None
    assert extract_answer("ANSWER: $\\boxed{12}$") == "12"


def test_score_numeric_and_text():
    assert score("arith", "1,234", "1234")
    assert score("graph", "17 km", "17")
    assert score("count", "**6**", "6")
    assert not score("count", "6.5", "6")
    assert not score("arith", None, "1")
    assert score("zebra", "Alice.", "Alice")
    assert score("strings", "abc", "ABC")
    assert not score("strings", "ABCD", "ABC")


class Oracle:
    name = "oracle"

    def __init__(self, insts):
        self.key = {i.prompt: i.answer for i in insts}

    def complete(self, prompt):
        return Reply(f"working\nANSWER: {self.key[prompt]}", 10, 5, 0.01, False)


class Broken:
    name = "broken"

    def __init__(self):
        self.calls = 0

    def complete(self, prompt):
        self.calls += 1
        raise ConnectionError("down")


def test_run_oracle_scores_everything_and_resumes(tmp_path):
    insts = build_split("t", ["arith", "strings", "program", "count", "graph"], [0.0, 1.0], per_cell=2)
    out = tmp_path / "r.jsonl"
    run(insts, Oracle(insts), out, "dev", log=lambda *_: None)
    recs = [json.loads(x) for x in out.read_text().splitlines()]
    assert len(recs) == len(insts) and all(r["correct"] for r in recs)
    run(insts, Oracle(insts), out, "dev", log=lambda *_: None)
    assert len(out.read_text().splitlines()) == len(insts)


def test_run_retries_infra_errors_then_skips(tmp_path, monkeypatch):
    monkeypatch.setattr("dialbench.harness.time.sleep", lambda s: None)
    insts = build_split("t", ["arith"], [0.0], per_cell=1)
    b = Broken()
    run(insts, b, tmp_path / "r.jsonl", "dev", retries=3, log=lambda *_: None)
    assert b.calls == 3
    assert not (tmp_path / "r.jsonl").read_text()


def test_resume_distinguishes_seed_and_split(tmp_path):
    first, second = [build_split(seed, ["arith"], [0.5], per_cell=1)[0] for seed in ("a", "b")]
    assert first.instance_id == second.instance_id and first.digest() != second.digest()
    out = tmp_path / "r.jsonl"
    backend = Oracle([first, second])
    for split, items in [("dev", [first, first, second]), ("heldout", [first]), ("dev", [second])]:
        run(items, backend, out, split, log=lambda *_: None)
    rows = [json.loads(line) for line in out.read_text().splitlines()]
    assert [(r["split"], r["digest"]) for r in rows] == [
        ("dev", first.digest()),
        ("dev", second.digest()),
        ("heldout", first.digest()),
    ]


def test_truncated_answer_is_wrong_even_if_exact(tmp_path):
    class TruncatedOracle(Oracle):
        def complete(self, prompt):
            reply = super().complete(prompt)
            reply.truncated = True
            return reply

    insts = build_split("t", ["arith"], [0.0], per_cell=1)
    out = tmp_path / "r.jsonl"
    run(insts, TruncatedOracle(insts), out, "dev", log=lambda *_: None)
    row = json.loads(out.read_text())
    assert row["predicted"] == row["answer"] and row["truncated"] and not row["correct"]
