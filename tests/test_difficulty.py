from dialbench.difficulty import monotonicity, spearman


def test_spearman_basics():
    assert abs(spearman([1, 2, 3, 4], [10, 20, 30, 40]) - 1) < 1e-12
    assert abs(spearman([1, 2, 3, 4], [4, 3, 2, 1]) + 1) < 1e-12


def test_effort_rises_with_dial():
    rep = monotonicity(per_cell=3, dials=(0.0, 0.2, 0.4, 0.6, 0.8, 0.9))
    for fam, r in rep.items():
        assert r["spearman"] > 0.6, (fam, r)
        assert r["top_over_bottom"] > 1.5, (fam, r)
