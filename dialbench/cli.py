"""Command-line interface: ``dialbench <command>``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .commit import commitment, load_seed, manifest_root, verify_reveal
from .core import DEV_SEED
from .families import FAMILIES
from .generate import DEFAULT_DIALS, build_split
from .pair_audit import command as cmd_audit_pairs


def _dials(s: str | None) -> list[float]:
    return list(DEFAULT_DIALS) if not s else [float(x) for x in s.split(",")]


def _split(args) -> tuple[str, list]:
    seed = DEV_SEED if args.split == "dev" else load_seed()
    fams = args.families.split(",") if args.families else None
    insts = build_split(seed, fams, _dials(args.dials), args.per_cell, args.start_index)
    return seed, insts


def cmd_generate(args) -> int:
    if args.split != "dev":
        print("refusing to write held-out instances to disk; use `run` or `manifest`", file=sys.stderr)
        return 2
    _, insts = _split(args)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w") as fh:
        for i in insts:
            fh.write(json.dumps(i.to_public()) + "\n")
    print(f"wrote {len(insts)} instances to {out}; manifest root {manifest_root(insts)}")
    return 0


def cmd_manifest(args) -> int:
    _, insts = _split(args)
    print(json.dumps({"split": args.split, "n": len(insts), "manifest_root": manifest_root(insts)}))
    return 0


def cmd_verify(args) -> int:
    """Regenerate many instances; each one already asserts key == solver A == solver B."""
    n = 0
    for fam in FAMILIES if not args.families else args.families.split(","):
        insts = build_split(args.seed, [fam], _dials(args.dials), args.per_cell, args.start_index)
        n += len(insts)
        print(f"{fam}: {len(insts)} instances, all keys confirmed by two independent solvers")
    print(f"total {n} instances verified")
    return 0


def cmd_difficulty(args) -> int:
    from .difficulty import monotonicity

    rep = monotonicity(args.per_cell)
    print(json.dumps(rep, indent=2))
    return 0


def cmd_run(args) -> int:
    from .harness import make_backend, run

    _, insts = _split(args)
    kw = {"max_tokens": args.max_tokens}
    if args.base_url:
        kw["base_url"] = args.base_url
    if args.backend == "ollama" and args.threads:
        kw["num_thread"] = args.threads
    if args.backend == "openai" and args.api_key_env:
        kw["api_key_env"] = args.api_key_env
    backend = make_backend(args.backend, args.model, **kw)
    run(insts, backend, args.out, args.split)
    return 0


def cmd_analyze(args) -> int:
    from .analysis import load, plot, summarise
    from .report import write_report

    recs = load(args.records)
    s = summarise(recs, reps=args.reps)
    Path(args.out_dir).mkdir(parents=True, exist_ok=True)
    (Path(args.out_dir) / "summary.json").write_text(json.dumps(s, indent=2, default=str))
    plot(recs, Path(args.out_dir) / "collapse_curves.png")
    write_report(s, Path(args.out_dir) / "RESULTS.md")
    print(f"wrote {args.out_dir}/summary.json, collapse_curves.png, RESULTS.md")
    return 0


REDACTED_FIELDS = ("answer", "predicted", "output")


def cmd_redact(args) -> int:
    """Copy held-out records without anything that reveals an item (answer, prediction, output)."""
    out = Path(args.dst)
    out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with out.open("w") as fh:
        for line in Path(args.src).read_text().splitlines():
            r = json.loads(line)
            for k in REDACTED_FIELDS:
                r.pop(k, None)
            fh.write(json.dumps(r) + "\n")
            n += 1
    print(f"wrote {n} redacted records to {out}")
    return 0


def cmd_commitment(args) -> int:
    print(commitment(load_seed()))
    return 0


def cmd_reveal_check(args) -> int:
    published = Path(args.commitment_file).read_text().split()[0] if args.commitment_file else args.commitment
    ok = verify_reveal(args.seed, published)
    print("MATCH" if ok else "NO MATCH")
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="dialbench", description=__doc__)
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    def split_args(sp, per_cell: int = 4):
        sp.add_argument("--split", choices=["dev", "heldout"], default="dev")
        sp.add_argument("--families", help="comma-separated subset")
        sp.add_argument("--dials", help="comma-separated dial values in [0,1] (default 0.0,0.1,...,1.0)")
        sp.add_argument("--per-cell", type=int, default=per_cell)
        sp.add_argument("--start-index", type=int, default=0)

    g = sub.add_parser("generate", help="write the public dev split as JSONL")
    split_args(g)
    g.add_argument("--out", default="data/dev.jsonl")
    g.set_defaults(fn=cmd_generate)

    m = sub.add_parser("manifest", help="print the manifest root of a split")
    split_args(m)
    m.set_defaults(fn=cmd_manifest)

    v = sub.add_parser("verify", help="regenerate instances and cross-check every key two ways")
    v.add_argument("--seed", default=DEV_SEED)
    v.add_argument("--families")
    v.add_argument("--dials")
    v.add_argument("--per-cell", type=int, default=10)
    v.add_argument("--start-index", type=int, default=0)
    v.set_defaults(fn=cmd_verify)

    d = sub.add_parser("difficulty", help="monotonicity of the structural difficulty measure")
    d.add_argument("--per-cell", type=int, default=10)
    d.set_defaults(fn=cmd_difficulty)

    r = sub.add_parser("run", help="run a model on a split")
    split_args(r)
    r.add_argument("--backend", choices=["ollama", "openai"], default="ollama")
    r.add_argument("--model", required=True)
    r.add_argument("--base-url")
    r.add_argument("--api-key-env")
    r.add_argument("--max-tokens", type=int, default=2048)
    r.add_argument("--threads", type=int, help="CPU threads for a local Ollama model")
    r.add_argument("--out", required=True)
    r.set_defaults(fn=cmd_run)

    a = sub.add_parser("analyze", help="curves, collapse points, paired comparisons")
    a.add_argument("records", nargs="+")
    a.add_argument("--out-dir", default="results")
    a.add_argument("--reps", type=int, default=1000)
    a.set_defaults(fn=cmd_analyze)


    audit = sub.add_parser("audit-pairs", help="verify two run files against their source items before pairing")
    audit.add_argument("--items-a", required=True, help="first run's source item manifest (JSONL)")
    audit.add_argument("--results-a", required=True, help="first run's full result records (JSONL)")
    audit.add_argument("--items-b", required=True, help="second run's source item manifest (JSONL)")
    audit.add_argument("--results-b", required=True, help="second run's full result records (JSONL)")
    audit.add_argument("--split", choices=["dev", "heldout"], default="dev")
    audit.add_argument("--allow-overlap", action="store_true", help="allow a labelled overlap-only test")
    audit.set_defaults(fn=cmd_audit_pairs)

    rd = sub.add_parser("redact", help="strip answers and outputs from held-out records")
    rd.add_argument("src")
    rd.add_argument("dst")
    rd.set_defaults(fn=cmd_redact)

    c = sub.add_parser("commitment", help="print the commitment of the configured held-out seed")
    c.set_defaults(fn=cmd_commitment)

    rc = sub.add_parser("reveal-check", help="check a revealed seed against the published commitment")
    rc.add_argument("seed")
    rc.add_argument("--commitment")
    rc.add_argument("--commitment-file", default="COMMITMENT.txt")
    rc.set_defaults(fn=cmd_reveal_check)

    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
