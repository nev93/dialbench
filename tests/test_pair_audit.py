import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from dialbench.core import DEV_SEED
from dialbench.generate import make_instance
from dialbench.harness import Reply, run
from dialbench.pair_audit import audit


def jsonl(rows):
    return "".join(json.dumps(x) + "\n" for x in rows).encode()


class OfflineBackend:
    def __init__(self, name, items, good):
        self.name = name
        self.answers = {x.prompt: x.answer if good else "not a number" for x in items}

    def complete(self, prompt):
        return Reply("ANSWER: " + self.answers[prompt], None, None, 0, False)


class PairAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = [make_instance(DEV_SEED, "arith", 0.1, i) for i in range(8)]
        cls.b = [make_instance("other-development-fixture", "arith", 0.1, i) for i in range(8)]
        cls.ia = jsonl(x.to_public() for x in cls.a)
        cls.ib = jsonl(x.to_public() for x in cls.b)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            cls.ra = run(cls.a, OfflineBackend("A", cls.a, True), path / "a", "dev", log=lambda _: None).read_bytes()
            cls.rb = run(cls.a, OfflineBackend("B", cls.a, False), path / "b", "dev", log=lambda _: None).read_bytes()
            cls.rd = run(cls.b, OfflineBackend("B", cls.b, False), path / "d", "dev", log=lambda _: None).read_bytes()

    def test_native_complete_positive_control_and_cli(self):
        report = audit(self.ia, self.ra, self.ia, self.rb)
        self.assertEqual(report["status"], "complete_cohort")
        self.assertEqual(report["test"]["p_exact"], "1/128")
        self.assertEqual(report["test"]["pairs"], 8)
        with tempfile.TemporaryDirectory() as temp:
            files = [Path(temp) / n for n in ("ai", "ar", "bi", "br")]
            for path, data in zip(files, (self.ia, self.ra, self.ia, self.rb), strict=True):
                path.write_bytes(data)
            result = subprocess.run(
                [sys.executable, "-m", "dialbench", "audit-pairs",
                 "--items-a", str(files[0]), "--results-a", str(files[1]),
                 "--items-b", str(files[2]), "--results-b", str(files[3])],
                capture_output=True, check=True,
            )
            self.assertEqual(json.loads(result.stdout), report)

    def test_same_coordinates_different_questions(self):
        report = audit(self.ia, self.ra, self.ib, self.rd, allow_overlap=True)
        self.assertEqual(report["status"], "no_paired_items")
        self.assertEqual(report["same_coordinate_different_items"], 8)
        self.assertIsNone(report["test"])

    def test_copied_result_digests_fail_closed(self):
        a = list(map(json.loads, self.ra.splitlines()))
        d = list(map(json.loads, self.rd.splitlines()))
        for origin, altered in zip(a, d, strict=True):
            self.assertEqual(origin["instance_id"], altered["instance_id"])
            altered["digest"] = origin["digest"]
        report = audit(self.ia, self.ra, self.ib, jsonl(d), allow_overlap=True)
        self.assertEqual(report["B"]["conflicts"], {"result_digest_does_not_match_source": 8})
        self.assertEqual(report["status"], "refused_conflicting_records")
        self.assertIsNone(report["test"])

    def test_copied_manifest_digests_fail_closed(self):
        a = list(map(json.loads, self.ia.splitlines()))
        b = list(map(json.loads, self.ib.splitlines()))
        for origin, altered in zip(a, b, strict=True):
            altered["digest"] = origin["digest"]
        with self.assertRaisesRegex(ValueError, "manifest digest does not match"):
            audit(self.ia, self.ra, jsonl(b), self.rd)

    def test_partial_is_not_the_full_cohort(self):
        rows = self.rb.splitlines()
        b = b"\n".join(rows[:-1])
        result = audit(self.ia, self.ra, self.ia, b)
        self.assertEqual(result["status"], "refused_incomplete_or_different_cohort")
        self.assertEqual(result["B"]["missing_source_results"], 1)
        self.assertIsNone(result["test"])
        result = audit(self.ia, self.ra, self.ia, b, allow_overlap=True)
        self.assertEqual(result["status"], "overlap_only")
        self.assertEqual(result["test"]["pairs"], 7)

    def test_output_score_and_duplicates_are_not_silently_excluded(self):
        b = list(map(json.loads, self.rb.splitlines()))
        b[0]["predicted"] = "different from the output"
        b[1]["correct"] = True
        b.append(b[2])
        result = audit(self.ia, self.ra, self.ia, jsonl(b), allow_overlap=True)
        self.assertEqual(
            result["B"]["conflicts"],
            {"answer_extraction_does_not_match_output": 1,
             "recorded_score_does_not_match_regrade": 1,
             "duplicate_result_coordinate": 1},
        )
        self.assertIsNone(result["test"])

    def test_no_default_split_for_import(self):
        b = list(map(json.loads, self.rb.splitlines()))
        del b[0]["split"]
        result = audit(self.ia, self.ra, self.ia, jsonl(b))
        self.assertEqual(result["B"]["conflicts"], {"missing_or_unknown_split": 1})
        self.assertIsNone(result["test"])


if __name__ == "__main__":
    unittest.main()
