import pytest

from dialbench.core import DEV_SEED, dial_int, instance_rng, normalise
from dialbench.families import FAMILIES
from dialbench.generate import KeyMismatch, build_split, make_instance

FAST = [f for f in FAMILIES if f != "zebra"]


@pytest.mark.parametrize("family", list(FAMILIES))
@pytest.mark.parametrize("dial", [0.0, 0.35, 0.7, 1.0])
def test_keys_agree_two_ways(family, dial):
    n = 2 if family == "zebra" and dial >= 0.7 else 6
    for i in range(n):
        inst = make_instance("test-seed", family, dial, i)
        mod = FAMILIES[family]
        assert mod.solve_a(inst.params) == inst.answer
        assert mod.solve_b(inst.prompt) == inst.answer
        assert inst.prompt.rstrip().endswith("ANSWER: <your answer>")


@pytest.mark.parametrize("family", list(FAMILIES))
def test_deterministic(family):
    a = make_instance(DEV_SEED, family, 0.5, 3)
    b = make_instance(DEV_SEED, family, 0.5, 3)
    assert a.prompt == b.prompt and a.answer == b.answer and a.digest() == b.digest()


@pytest.mark.parametrize("family", list(FAMILIES))
def test_seed_changes_instances(family):
    a = make_instance("seed-one", family, 0.5, 0)
    b = make_instance("seed-two", family, 0.5, 0)
    assert a.prompt != b.prompt


@pytest.mark.parametrize("family", FAST)
def test_prompts_unique_within_cell(family):
    prompts = {make_instance(DEV_SEED, family, 0.6, i).prompt for i in range(40)}
    assert len(prompts) == 40


def test_dial_int_is_continuous_in_expectation():
    for dial in (0.0, 0.25, 0.33, 0.9, 1.0):
        rng = instance_rng("x", "y", dial, 0)
        draws = [dial_int(rng, dial, 2, 12) for _ in range(20000)]
        assert abs(sum(draws) / len(draws) - (2 + dial * 10)) < 0.05
        assert min(draws) >= 2 and max(draws) <= 12


def test_dial_int_rejects_out_of_range():
    with pytest.raises(ValueError):
        dial_int(instance_rng("x", "y", 0, 0), 1.2, 0, 1)


def test_build_split_shape():
    insts = build_split(DEV_SEED, ["arith", "graph"], [0.0, 1.0], per_cell=3)
    assert len(insts) == 12
    assert len({i.instance_id for i in insts}) == 12


def test_mismatch_is_detected(monkeypatch):
    mod = FAMILIES["arith"]
    monkeypatch.setattr(mod, "solve_b", lambda prompt: "-1")
    with pytest.raises(KeyMismatch):
        make_instance(DEV_SEED, "arith", 0.5, 0)


def test_normalise():
    assert normalise("  **Alice**. ") == "alice"
    assert normalise("`ABC`") == "abc"
