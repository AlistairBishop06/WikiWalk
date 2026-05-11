from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from .api import WikipediaClient
from .walker import run_walks


@dataclass
class SimulationResult:
    runs: int
    starts_per_run: int
    steps: int
    endpoint_distribution: Counter[str]
    run_distributions: list[Counter[str]]

    @property
    def stability(self) -> dict[str, float]:
        appearances: Counter[str] = Counter()
        for distribution in self.run_distributions:
            appearances.update(distribution.keys())
        return {
            node: count / self.runs
            for node, count in appearances.most_common()
        }


def run_monte_carlo(
    *,
    language: str,
    cache_path: str,
    throttle_seconds: float,
    seed: int,
    runs: int,
    starts_per_run: int,
    steps: int,
    user_agent: str,
) -> SimulationResult:
    endpoint_distribution: Counter[str] = Counter()
    run_distributions: list[Counter[str]] = []
    for run_index in range(runs):
        client = WikipediaClient(
            language=language,
            cache_path=cache_path,
            throttle_seconds=throttle_seconds,
            seed=seed + run_index,
            user_agent=user_agent,
        )
        batch = run_walks(client, start_count=starts_per_run, steps=steps)
        run_endpoints: Counter[str] = Counter()
        for walk in batch.walks:
            if walk.cycle:
                endpoint = walk.cycle[0]
            elif walk.terminal:
                endpoint = walk.terminal
            else:
                endpoint = walk.path[-1]
            run_endpoints[endpoint] += 1
            endpoint_distribution[endpoint] += 1
        run_distributions.append(run_endpoints)
    return SimulationResult(
        runs=runs,
        starts_per_run=starts_per_run,
        steps=steps,
        endpoint_distribution=endpoint_distribution,
        run_distributions=run_distributions,
    )
