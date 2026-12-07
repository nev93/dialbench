import numpy as np
import pytest

from dialbench.analysis import collapse_point, fit_logistic, mcnemar_exact, summarise, wilson


def test_logistic_recovers_known_curve():
    rng = np.random.default_rng(1)
    d = np.repeat(np.linspace(0, 1, 11), 400)
    a, b = 4.0, 8.0  # 50% at d = 0.5
    y = (rng.random(d.size) < 1 / (1 + np.exp(-(a - b * d)))).astype(float)
    ah, bh = fit_logistic(d, y)
    assert abs(ah / bh - 0.5) < 0.03
    assert abs(collapse_point(d, y) - 0.5) < 0.03


def test_collapse_edge_cases():
    d = np.array([0.0, 0.5, 1.0])
    assert collapse_point(d, np.ones(3)) == 1.5
    assert collapse_point(d, np.zeros(3)) == -0.5


def test_mcnemar_exact_matches_binomial():
    assert mcnemar_exact(0, 0) == 1.0
    assert abs(mcnemar_exact(0, 6) - 2 / 64) < 1e-12
    assert abs(mcnemar_exact(2, 8) - 2 * (1 + 10 + 45) / 1024) < 1e-12


def test_wilson_bounds():
    lo, hi = wilson(0, 10)
    assert lo == 0.0 and 0.25 < hi < 0.32
    lo, hi = wilson(10, 10)
    assert hi > 0.999


def test_summarise_pairs():
    recs = []
    for i in range(20):
        for m, ok in (("m1", i < 15), ("m2", i < 5)):
            recs.append(
                {
                    "model": m,
                    "family": "arith",
                    "dial": round(i / 19, 3),
                    "instance_id": f"x{i}",
                    "digest": f"item-{i}",
                    "correct": ok,
                    "predicted": "1",
                    "truncated": False,
                }
            )
    s = summarise(recs, reps=50)
    pair = s["pairs"][0]
    assert pair["a_only"] == 10 and pair["b_only"] == 0
    assert s["per_model"]["m1"]["accuracy"] == 0.75


def test_holm():
    from dialbench.analysis import holm

    assert holm([0.01, 0.04, 0.03]) == [0.03, 0.06, 0.06]


def test_pair_by_digest_not_coordinate():
    records = [
        {
            "model": model,
            "family": "arith",
            "dial": i / 10,
            "instance_id": f"x{i}",
            "digest": f"{model}-{i}",
            "correct": model == "A",
        }
        for model in ("A", "B")
        for i in range(8)
    ]
    pair = summarise(records, reps=5)["pairs"][0]
    assert (pair["n"], pair["p"], pair["p_holm"]) == (0, None, None)
    for r in records:
        r["digest"] = r["instance_id"]
    pair = summarise(records, reps=5)["pairs"][0]
    assert (pair["n"], pair["p"], pair["p_holm"]) == (8, 0.0078125, 0.0078125)
    with pytest.raises(ValueError, match="duplicate model/split/item record"):
        summarise(records + [records[0]], reps=5)


def test_missing_digest_and_truncated_legacy_result():
    rows = [
        {
            "model": model,
            "family": "arith",
            "dial": 0.0,
            "instance_id": "x",
            "correct": True,
            "truncated": True,
        }
        for model in ("A", "B")
    ]
    s = summarise(rows, reps=5)
    assert s["unpaired_records_without_digest"] == 2
    assert s["pairs"][0]["n"] == 0
    assert s["per_model"]["A"]["accuracy"] == 0
