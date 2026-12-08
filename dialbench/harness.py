"""Model backends, answer extraction and the resumable run loop.

Backends:
- ``ollama``: a local Ollama server (open-weight models on the same machine).
- ``openai``: any OpenAI-compatible chat-completions endpoint (base URL + key from the
  environment).
Kaggle Benchmarks runs use the notebook in ``kaggle/``, which imports the same generator.

Every call uses one user message (the task prompt), no system prompt, temperature 0 and one
attempt. Infrastructure errors are retried up to three times; wrong answers never are.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.request
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from .core import Instance, normalise

_ANSWER = re.compile(r"ANSWER\s*[:：]\s*(.+)", re.I)
_NUMERIC_FAMILIES = {"arith", "graph", "program", "count"}


def extract_answer(text: str) -> str | None:
    """The value on the last ``ANSWER:`` line, or None if there is none."""
    hits = _ANSWER.findall(text or "")
    if not hits:
        return None
    ans = hits[-1].strip()
    ans = re.sub(r"\\boxed\{(.*)\}", r"\1", ans)
    return ans.strip().strip("$").strip()


def score(family: str, predicted: str | None, answer: str) -> bool:
    if predicted is None:
        return False
    p = normalise(predicted)
    if family in _NUMERIC_FAMILIES:
        p = p.replace(",", "").replace(" ", "")
        m = re.fullmatch(r"(-?\d+)(\.0+)?(km)?", p)
        return bool(m) and m.group(1) == answer
    return p == normalise(answer)


@dataclass
class Reply:
    text: str
    prompt_tokens: int | None
    output_tokens: int | None
    seconds: float
    truncated: bool


class Backend(Protocol):
    name: str

    def complete(self, prompt: str) -> Reply: ...


def _post(url: str, body: dict, headers: dict | None = None, timeout: float = 1800) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", **(headers or {})},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 (user-configured URL)
        return json.loads(r.read())


class OllamaBackend:
    def __init__(
        self,
        model: str,
        base_url: str = "http://localhost:11434",
        max_tokens: int = 2048,
        num_ctx: int = 4096,
        num_thread: int | None = None,
    ):
        self.model, self.base_url = model, base_url.rstrip("/")
        self.max_tokens, self.num_ctx, self.num_thread = max_tokens, num_ctx, num_thread
        self.name = f"ollama:{model}"

    def complete(self, prompt: str) -> Reply:
        t = time.time()
        d = _post(
            f"{self.base_url}/api/chat",
            {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "think": False,
                "options": {
                    "temperature": 0,
                    "seed": 0,
                    "num_predict": self.max_tokens,
                    "num_ctx": self.num_ctx,
                    **({"num_thread": self.num_thread} if self.num_thread else {}),
                },
            },
        )
        return Reply(
            d["message"]["content"],
            d.get("prompt_eval_count"),
            d.get("eval_count"),
            time.time() - t,
            d.get("done_reason") == "length",
        )


class OpenAICompatBackend:
    def __init__(
        self, model: str, base_url: str, api_key_env: str = "OPENAI_API_KEY", max_tokens: int = 4096
    ):
        self.model, self.base_url, self.max_tokens = model, base_url.rstrip("/"), max_tokens
        self.key = os.environ.get(api_key_env, "")
        self.name = f"openai:{model}"

    def complete(self, prompt: str) -> Reply:
        t = time.time()
        d = _post(
            f"{self.base_url}/chat/completions",
            {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
                "max_tokens": self.max_tokens,
            },
            {"Authorization": f"Bearer {self.key}"},
        )
        choice = d["choices"][0]
        usage = d.get("usage", {})
        return Reply(
            choice["message"]["content"] or "",
            usage.get("prompt_tokens"),
            usage.get("completion_tokens"),
            time.time() - t,
            choice.get("finish_reason") == "length",
        )


def make_backend(kind: str, model: str, **kw: Any) -> Backend:
    if kind == "ollama":
        return OllamaBackend(model, **kw)
    if kind == "openai":
        return OpenAICompatBackend(model, **kw)
    raise ValueError(f"unknown backend {kind!r}")


def run(
    instances: Iterable[Instance],
    backend: Backend,
    out_path: str | Path,
    split: str,
    retries: int = 3,
    log: Any = print,
) -> Path:
    """Run every instance once and append one JSON record per item to ``out_path``.
    Skip only a previously recorded model, split, and exact item digest."""
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        for line in out.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("digest"):
                    done.add((r["model"], r.get("split", "dev"), r["digest"]))
    with out.open("a") as fh:
        for inst in instances:
            identity = (backend.name, split, inst.digest())
            if identity in done:
                continue
            err = None
            for attempt in range(retries):
                try:
                    reply = backend.complete(inst.prompt)
                    break
                except Exception as e:  # noqa: BLE001 - infrastructure retry only
                    err = repr(e)
                    time.sleep(2 * (attempt + 1))
            else:
                log(f"giving up on {inst.instance_id}: {err}")
                continue
            pred = extract_answer(reply.text)
            rec = {
                "model": backend.name,
                "split": split,
                "instance_id": inst.instance_id,
                "digest": identity[2],
                "family": inst.family,
                "dial": inst.dial,
                "index": inst.index,
                "effort": inst.effort,
                "answer": inst.answer,
                "predicted": pred,
                "correct": not reply.truncated and score(inst.family, pred, inst.answer),
                "truncated": reply.truncated,
                "prompt_tokens": reply.prompt_tokens,
                "output_tokens": reply.output_tokens,
                "seconds": round(reply.seconds, 3),
                "output": reply.text,
            }
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            done.add(identity)
            log(
                f"{backend.name} {inst.instance_id} {'OK ' if rec['correct'] else 'ERR'} {reply.seconds:.1f}s"
            )
    return out
