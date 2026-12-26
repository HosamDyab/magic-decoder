"""Best-first search through the layers."""

from __future__ import annotations

import heapq
import itertools
from dataclasses import dataclass

from .layers import as_text, peel
from .score import printable, score

GUESSES = ("rot", "xor", "reversed", "atbash")  # these fit any text, so they have to earn their place


@dataclass(frozen=True)
class Result:
    text: str
    path: tuple[str, ...]
    score: float


def cost(path: tuple[str, ...]) -> float:
    return sum(0.22 if step.startswith(GUESSES) else 0.03 for step in path)


def decode(data: str | bytes, depth: int = 8, budget: int = 4000, keep: int = 3) -> list[Result]:
    """Return the most readable results. `budget` limits how many readings are looked at."""
    start = data.encode() if isinstance(data, str) else data
    start = start.strip() or start
    order = itertools.count()
    queue: list[tuple[float, int, bytes, tuple[str, ...]]] = [(0.0, next(order), start, ())]
    seen = {start}
    found: list[Result] = []
    while queue and budget > 0:
        _, _, now, path = heapq.heappop(queue)
        budget -= 1
        text = as_text(now)
        value = score(text or "") - cost(path)
        if text and value > 0.35:
            found.append(Result(text, path, round(value, 3)))
            if value > 0.9 and path:
                break
        if len(path) >= depth:
            continue
        for name, out in peel(now):
            # The same guess twice in a row only undoes itself.
            if out in seen or (path and name.startswith(GUESSES) and path[-1].startswith(GUESSES)):
                continue
            seen.add(out)
            deeper = (*path, name)
            shown = as_text(out)
            hope = printable(shown) if shown else 0.2
            heapq.heappush(queue, (cost(deeper) * 2 + len(deeper) * 0.1 - hope, next(order), out, deeper))
    return sorted(found, key=lambda r: -r.score)[:keep]
