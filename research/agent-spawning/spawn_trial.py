"""Synchronous, in-memory research trial with scripted sources and no external I/O.

A frontend and a scripted model receive identical dispatch callable signatures.
Only the operator owns the trial's control methods. One admitted action costs
one unit across the whole tree, including a call whose adapter later fails.
Run this file to print the ordered transcript of the fixed example.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Call:
    source: str
    query: str


@dataclass(frozen=True)
class Spawn:
    task: str
    allow: frozenset[str]


Dispatch = Callable[[Call | Spawn], str]
Worker = Callable[[str, Dispatch], str]


class Denied(Exception):
    """The dispatcher refused the request before admission."""


@dataclass(frozen=True)
class Run:
    id: str
    parent: str | None
    depth: int


class Trial:
    """Single-thread trial. Scripted workers receive a bound port, never the trial."""

    def __init__(self, sources: dict[str, Callable[[str], str]], worker: Worker,
                 *, budget: int = 8, max_depth: int = 2, max_fanout: int = 3):
        for name, limit in (("budget", budget), ("max_depth", max_depth),
                            ("max_fanout", max_fanout)):
            if type(limit) is not int or limit < 0:
                raise ValueError(f"{name} must be a nonnegative integer")
        if "spawn" in sources:
            raise ValueError("reserved source name: spawn")
        self.sources = dict(sources)
        self.worker = worker
        self.available = frozenset(sources) | {"spawn"}
        self.remaining = budget
        self.max_depth = max_depth
        self.max_fanout = max_fanout
        self.root = Run("r0", None, 0)
        self.runs = [self.root]
        self._live_runs = {self.root.id}
        self.events = []
        self.calls = 0
        self._root_grant = None
        self._child_grant = object()
        self.human = self._port(self.root, self.available, None)

    def grant(self, allow: frozenset[str]) -> Dispatch:
        allow = frozenset(allow)
        if not allow <= self.available:
            raise Denied("unknown capability")
        self._root_grant = object()
        return self._port(self.root, allow, self._root_grant)

    def revoke(self) -> None:
        self._root_grant = None
        self._child_grant = object()

    def _port(self, run: Run, allow: frozenset[str], token: object | None) -> Dispatch:
        def dispatch(action: Call | Spawn) -> str:
            self.calls += 1
            spawning = isinstance(action, Spawn)
            source = "spawn" if spawning else action.source
            context = dict(call_id=f"c{self.calls}", run_id=run.id,
                           parent_run_id=run.parent, root_run_id=self.root.id,
                           depth=run.depth, actor="human" if token is None else "model",
                           source=source)
            request = (dict(task=action.task, allow=sorted(action.allow))
                       if spawning else dict(query=action.query))
            self.events.append(dict(context, status="requested", request=request))

            try:
                if token is not None and token not in (self._root_grant, self._child_grant):
                    raise Denied("control revoked")
                if run.id not in self._live_runs:
                    raise Denied("run finished")
                if source not in allow or (not spawning and source not in self.sources):
                    raise Denied("capability outside scope")
                if spawning:
                    if not action.allow <= allow:
                        raise Denied("child scope exceeds grant")
                    if run.depth >= self.max_depth:
                        raise Denied("depth limit")
                    if sum(r.parent == run.id for r in self.runs) >= self.max_fanout:
                        raise Denied("fanout limit")
                if self.remaining == 0:
                    raise Denied("shared action budget exhausted")
            except Denied as error:
                self.events.append(dict(context, status="denied", reason=str(error)))
                raise

            self.remaining -= 1
            try:
                if spawning:
                    child = Run(f"r{len(self.runs)}", run.id, run.depth + 1)
                    self.runs.append(child)
                    context["child_run_id"] = child.id
                    # Operator-created workers inherit only the explicit child scope.
                    child_token = self._child_grant if token is None else token
                    port = self._port(child, frozenset(action.allow), child_token)
                    self._live_runs.add(child.id)
                    try:
                        result = self.worker(action.task, port)
                    finally:
                        self._live_runs.remove(child.id)
                else:
                    result = self.sources[source](action.query)
            except Exception as error:
                self.events.append(dict(context, status="failed", reason=str(error)))
                raise
            self.events.append(dict(context, status="replied", result=result))
            return result

        return dispatch


def example_trial(extra_sources: dict[str, Callable[[str], str]] | None = None) -> Trial:
    """Construct the two scripted sources and their worker with a fresh budget."""
    def worker(task: str, dispatch: Dispatch) -> str:
        if task == "look up":
            return dispatch(Call("catalog-api", "amber"))
        if task == "summarize":
            answer = dispatch(Spawn("look up", frozenset({"catalog-api"})))
            return dispatch(Call("model-api", answer))
        raise ValueError("unknown fixture task")

    sources = {"catalog-api": lambda query: f"{query}: 7",
               "model-api": lambda answer: f"Read back {answer}"}
    if extra_sources:
        if sources.keys() & extra_sources.keys():
            raise ValueError("cannot replace an example source")
        sources.update(extra_sources)
    return Trial(sources, worker)


def example() -> Trial:
    """Run a catalog lookup in a grandchild, then pass its reply to the model."""
    trial = example_trial()
    trial.human(Call("catalog-api", "cedar"))
    model = trial.grant(trial.available)
    model(Spawn("summarize", trial.available))
    return trial


if __name__ == "__main__":
    print(json.dumps(example().events, indent=2))
