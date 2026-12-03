"""Hand-checked known-answer cases for each solver pair."""

from dialbench.families import arith, count, graph, program, strings, zebra


def test_arith_known():
    params = {"start": 10, "ops": [["mul", 3], ["sub", 40], ["mod", 7]]}
    assert arith.solve_a(params) == str((10 * 3 - 40) % 7) == "4"


def test_graph_known():
    params = {"names": ["A", "B", "C"], "edges": [[0, 1, 5], [1, 2, 5], [0, 2, 12]], "src": 0, "dst": 2}
    assert graph.solve_a(params) == "10"
    prompt = "- A to B: 5 km\n- B to C: 5 km\n- A to C: 12 km\nWhat is the length in km of the shortest route from A to C?"
    assert graph.solve_b(prompt) == "10"


def test_count_known():
    # 4 tasks, P before Q and R before S: 4!/(2*2) = 6 orders
    params = {"labels": ["P", "Q", "R", "S"], "rules": [["P", "Q"], ["R", "S"]]}
    assert count.solve_a(params) == "6"
    prompt = (
        "Tasks P, Q, R and S must each be done exactly once, one at a time, in some order. "
        "These rules must hold:\n- P must be done before Q.\n- R must be done before S.\n"
    )
    assert count.solve_b(prompt) == "6"


def test_count_no_rules_is_factorial():
    params = {"labels": ["P", "Q", "R", "S", "T"], "rules": []}
    assert count.solve_a(params) == "120"


def test_strings_known():
    params = {
        "word": "ABCD",
        "ops": [
            ["reverse"],
            ["swap", 0, 3],
            ["rotate", 1],
            ["insert", "Z", 0],
            ["delete", 4],
            ["replace", "C", "Q"],
        ],
    }
    # ABCD -> DCBA -> ACBD -> CBDA -> ZCBDA -> ZCBD -> ZQBD
    assert strings.solve_a(params) == "ZQBD"
    prompt = "Start with the string ABCD.\n" + "\n".join(
        f"{i}. {strings._render(op)}" for i, op in enumerate(params["ops"], 1)
    )
    assert strings.solve_b(prompt) == "ZQBD"


def test_program_known():
    params = {
        "init": {"a": 1, "b": 2},
        "body": [["repeat", 3, [["add", "a", "b"], ["mul", "b", 2]]], ["if_gt", "a", "b", ["mod", "a", 5]]],
        "target": "a",
    }
    # a=1,b=2 -> (3,4) -> (7,8) -> (15,16); a>b false -> a = 15
    assert program.solve_a(params) == "15"
    prompt = "```\na = 1\nb = 2\nrepeat 3 times:\n    a = a + b\n    b = b * 2\nif a > b: a = a % 5\n```\nWhat is the value of a after"
    assert program.solve_b(prompt) == "15"


def test_program_negative_modulo():
    prompt = "```\na = 3\na = a - 10\na = a % 5\n```\nWhat is the value of a after"
    assert program.solve_b(prompt) == "3"


def test_zebra_unique_and_known():
    clues = [
        ["pos", ["name", "Alice"], 0],
        ["same", ["name", "Bruno"], ["color", "red"]],
        ["pos", ["color", "green"], 0],
    ]
    params = {"n": 2, "attrs": ["name", "color"], "clues": clues, "question": ["color", "red"]}
    assert zebra.solve_a(params) == "Bruno"
    cnt, _, _ = zebra.count_a(2, ["name", "color"], clues[:1])
    assert cnt == 2  # colours unconstrained -> two solutions


def test_zebra_render_parse_roundtrip():
    table = zebra._phrase_table(3, ["name", "pet", "drink"])
    for c in (
        ["pos", ["pet", "cat"], 2],
        ["notpos", ["drink", "tea"], 0],
        ["same", ["name", "Chloe"], ["pet", "dog"]],
        ["left", ["drink", "milk"], ["name", "Alice"]],
        ["before", ["pet", "fish"], ["drink", "coffee"]],
        ["next", ["name", "Bruno"], ["pet", "cat"]],
    ):
        parsed = zebra._parse_clue(zebra.render_clue(c), table)
        assert [parsed[0], *[list(x) if isinstance(x, tuple) else x for x in parsed[1:]]] == c
