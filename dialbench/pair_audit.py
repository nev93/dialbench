"""Audit two result files against independent DialBench item manifests locally."""

from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from fractions import Fraction
from pathlib import Path
from typing import Any

from .core import Instance
from .harness import extract_answer, score


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def object_without_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        require(key not in obj, f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def rows(raw: bytes, label: str):
    for line, text in enumerate(raw.decode("utf-8").splitlines(), 1):
        if not text.strip():
            continue
        try:
            value = json.loads(text, object_pairs_hook=object_without_duplicates)
            require(isinstance(value, dict), "expected a JSON object")
        except ValueError as exc:
            raise ValueError(f"{label} line {line}: {exc}") from exc
        yield line, value


def manifest(raw: bytes, label: str) -> dict[str, Instance]:
    found = {}
    for line, row in rows(raw, label):
        family, dial, index, prompt, answer = (
            row.get(k) for k in ("family", "dial", "index", "prompt", "answer")
        )
        require(
            type(family) is str and bool(family)
            and type(dial) in (float, int) and 0 <= dial <= 1
            and type(index) is int and index >= 0
            and type(prompt) is str and bool(prompt)
            and type(answer) is str,
            f"{label} line {line}: invalid source item fields",
        )
        inst = Instance(family, dial, index, prompt, answer, params={})
        require(row.get("instance_id") == inst.instance_id,
                f"{label} line {line}: instance ID does not match the source coordinate")
        require(row.get("digest") == inst.digest(),
                f"{label} line {line}: manifest digest does not match the source question and key")
        require(inst.instance_id not in found, f"{label} line {line}: duplicate source coordinate")
        found[inst.instance_id] = inst
    require(bool(found), f"{label}: no source items")
    return found


def check_run(raw: bytes, source: dict[str, Instance], label: str, split: str):
    models = set()
    seen = set()
    good = {}
    excluded = Counter()
    failures = Counter()
    for _line, row in rows(raw, label):
        row_split = row.get("split")
        if row_split in ("dev", "heldout") and row_split != split:
            excluded["other_split"] += 1
            continue
        model, key = row.get("model"), row.get("instance_id")
        if row_split != split:
            failures["missing_or_unknown_split"] += 1
            continue
        if type(model) is not str or not model.strip() or type(key) is not str:
            failures["missing_model_or_instance_id"] += 1
            continue
        models.add(model)
        if key in seen:
            failures["duplicate_result_coordinate"] += 1
            if key in source:
                good.pop(source[key].digest(), None)
            continue
        seen.add(key)
        inst = source.get(key)
        if inst is None:
            failures["item_not_in_source_manifest"] += 1
            continue
        digest = inst.digest()
        if row.get("digest") != digest:
            failures["result_digest_does_not_match_source"] += 1
            continue
        if (type(row.get("dial")) not in (int, float) or type(row.get("index")) is not int
                or any(row.get(k) != getattr(inst, k) for k in ("family", "dial", "index"))):
            failures["result_coordinate_does_not_match_source"] += 1
            continue
        if "answer" in row and row["answer"] != inst.answer:
            failures["result_key_does_not_match_source"] += 1
            continue
        output, predicted, truncated, correct = (
            row.get(k) for k in ("output", "predicted", "truncated", "correct")
        )
        if (type(output) is not str or "predicted" not in row
                or (predicted is not None and type(predicted) is not str)
                or type(truncated) is not bool or type(correct) is not bool):
            failures["missing_or_invalid_grader_inputs"] += 1
            continue
        if extract_answer(output) != predicted:
            failures["answer_extraction_does_not_match_output"] += 1
            continue
        verified = not truncated and score(inst.family, predicted, inst.answer)
        if verified != correct:
            failures["recorded_score_does_not_match_regrade"] += 1
            continue
        good[digest] = verified
    if len(models) != 1:
        failures["expected_one_model_label_per_selected_split"] += 1
    state = {
        "models": sorted(models),
        "source_items": len(source),
        "verified_results": len(good),
        "missing_source_results": len(set(source) - seen),
        "excluded": dict(excluded),
        "conflicts": dict(failures),
        "manifest_sha256": None,
        "results_sha256": hashlib.sha256(raw).hexdigest(),
    }
    return good, state


def audit(left_items: bytes, left_rows: bytes, right_items: bytes, right_rows: bytes,
          split: str = "dev", allow_overlap: bool = False) -> dict:
    src_a = manifest(left_items, "A manifest")
    src_b = manifest(right_items, "B manifest")
    a, rep_a = check_run(left_rows, src_a, "A results", split)
    b, rep_b = check_run(right_rows, src_b, "B results", split)
    rep_a["manifest_sha256"] = hashlib.sha256(left_items).hexdigest()
    rep_b["manifest_sha256"] = hashlib.sha256(right_items).hexdigest()
    shared = set(a) & set(b)
    shared_ids = set(src_a) & set(src_b)
    different_items = sum(src_a[k].digest() != src_b[k].digest() for k in shared_ids)
    report = {
        "split": split, "A": rep_a, "B": rep_b,
        "matched_verified_pairs": len(shared),
        "same_coordinate_different_items": different_items,
        "verified_A_only": len(set(a) - shared),
        "verified_B_only": len(set(b) - shared),
        "test": None,
    }
    complete = len(shared) == len(src_a) == len(src_b)
    if rep_a["conflicts"] or rep_b["conflicts"]:
        report["status"] = "refused_conflicting_records"
    elif not shared:
        report["status"] = "no_paired_items"
    elif not complete and not allow_overlap:
        report["status"] = "refused_incomplete_or_different_cohort"
    else:
        a_only = sum(a[x] and not b[x] for x in shared)
        b_only = sum(b[x] and not a[x] for x in shared)
        n = a_only + b_only
        tail = 2 * sum(math.comb(n, j) for j in range(min(a_only, b_only) + 1))
        p = min(Fraction(1), Fraction(tail, 1 << n))
        report["status"] = "complete_cohort" if complete else "overlap_only"
        report["test"] = {
            "method": "two-sided exact McNemar; no multiple-testing adjustment",
            "pairs": len(shared), "a_only_correct": a_only, "b_only_correct": b_only,
            "p": float(p), "p_exact": str(p),
        }
    return report


def command(args) -> int:
    try:
        blobs = [Path(p).read_bytes() for p in (args.items_a, args.results_a, args.items_b, args.results_b)]
        report = audit(*blobs, split=args.split, allow_overlap=args.allow_overlap)
    except (ValueError, OSError) as exc:
        report = {"status": "invalid_input", "error": str(exc), "test": None}
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["test"] is not None else 2
