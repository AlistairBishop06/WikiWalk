from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field

from .api import WikipediaClient
from .extractor import normalize_title


@dataclass
class WalkResult:
    start: str
    path: list[str]
    cycle: list[str] | None = None
    terminal: str | None = None


@dataclass
class WalkBatch:
    walks: list[WalkResult] = field(default_factory=list)

    @property
    def node_visits(self) -> Counter[str]:
        visits: Counter[str] = Counter()
        for walk in self.walks:
            visits.update(walk.path)
        return visits

    @property
    def convergence_points(self) -> dict[str, list[str]]:
        reached_by: dict[str, set[str]] = defaultdict(set)
        for walk in self.walks:
            for node in set(walk.path):
                reached_by[node].add(walk.start)
        return {
            node: sorted(starts)
            for node, starts in reached_by.items()
            if len(starts) > 1
        }

    @property
    def terminal_counts(self) -> Counter[str]:
        return Counter(walk.terminal for walk in self.walks if walk.terminal)

    @property
    def cycle_counts(self) -> Counter[tuple[str, ...]]:
        return Counter(tuple(walk.cycle) for walk in self.walks if walk.cycle)


def walk_from_page(client: WikipediaClient, start: str, steps: int) -> WalkResult:
    path = [normalize_title(start)]
    seen = {path[0]: 0}
    current = path[0]

    for _ in range(steps):
        nxt = client.get_first_valid_link(current)
        if nxt is None:
            return WalkResult(start=path[0], path=path, terminal=current)

        nxt = normalize_title(nxt)
        path.append(nxt)
        if nxt in seen:
            cycle = path[seen[nxt] :]
            return WalkResult(start=path[0], path=path, cycle=cycle)

        seen[nxt] = len(path) - 1
        current = nxt

    return WalkResult(start=path[0], path=path)


def run_walks(
    client: WikipediaClient,
    start_count: int,
    steps: int,
    starts: list[str] | None = None,
) -> WalkBatch:
    if starts is None:
        starts = client.get_random_pages(start_count)
    else:
        starts = starts[:start_count]
    return WalkBatch([walk_from_page(client, start, steps) for start in starts])
