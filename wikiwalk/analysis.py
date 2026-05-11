from __future__ import annotations

from collections import Counter, defaultdict
from statistics import mean

import networkx as nx

from .api import WikipediaClient
from .walker import WalkBatch


THEME_KEYWORDS = {
    "Science": {"science", "physics", "biology", "chemistry", "mathematics", "technology"},
    "Philosophy": {"philosophy", "logic", "ethics", "metaphysics", "epistemology"},
    "Geography": {"geography", "countries", "cities", "regions", "rivers", "mountains"},
    "Culture": {"culture", "arts", "music", "literature", "film", "religion", "sports"},
    "History": {"history", "century", "wars", "historical", "politics", "empires"},
}


def convergence_hubs(batch: WalkBatch, limit: int = 20) -> list[dict[str, object]]:
    hubs = []
    visits = batch.node_visits
    for node, starts in batch.convergence_points.items():
        hubs.append({"node": node, "starts": len(starts), "visits": visits[node]})
    return sorted(hubs, key=lambda item: (item["starts"], item["visits"]), reverse=True)[:limit]


def common_chains(batch: WalkBatch, length: int = 4, limit: int = 20) -> list[tuple[tuple[str, ...], int]]:
    chains: Counter[tuple[str, ...]] = Counter()
    for walk in batch.walks:
        if len(walk.path) < length:
            continue
        for index in range(len(walk.path) - length + 1):
            chains[tuple(walk.path[index : index + length])] += 1
    return chains.most_common(limit)


def loop_summary(batch: WalkBatch) -> list[dict[str, object]]:
    rows = []
    for cycle, frequency in batch.cycle_counts.most_common():
        rows.append(
            {
                "cycle": list(cycle),
                "length": max(0, len(cycle) - 1),
                "frequency": frequency,
                "stability": frequency / max(1, len(batch.walks)),
            }
        )
    return rows


def deep_chains_before_convergence(batch: WalkBatch, limit: int = 20) -> list[dict[str, object]]:
    first_seen: dict[str, int] = {}
    depths: defaultdict[str, list[int]] = defaultdict(list)
    for walk_index, walk in enumerate(batch.walks):
        for depth, node in enumerate(walk.path):
            if node in first_seen and first_seen[node] != walk_index:
                depths[node].append(depth)
                break
            first_seen[node] = walk_index
    rows = [
        {"node": node, "mean_depth": mean(values), "entries": len(values)}
        for node, values in depths.items()
    ]
    return sorted(rows, key=lambda item: (item["mean_depth"], item["entries"]), reverse=True)[:limit]


def centrality(graph: nx.DiGraph, limit: int = 20) -> dict[str, list[tuple[str, float]]]:
    if graph.number_of_nodes() == 0:
        return {"degree": [], "betweenness": []}
    degree = nx.degree_centrality(graph)
    betweenness = nx.betweenness_centrality(graph, weight="weight", normalized=True)
    return {
        "degree": sorted(degree.items(), key=lambda item: item[1], reverse=True)[:limit],
        "betweenness": sorted(betweenness.items(), key=lambda item: item[1], reverse=True)[:limit],
    }


def attractor_nodes(batch: WalkBatch, limit: int = 20) -> list[tuple[str, int]]:
    endpoints = Counter()
    for walk in batch.walks:
        if walk.cycle:
            endpoints[walk.cycle[0]] += 1
        elif walk.terminal:
            endpoints[walk.terminal] += 1
        else:
            endpoints[walk.path[-1]] += 1
    return endpoints.most_common(limit)


def semantic_gravity_wells(batch: WalkBatch, limit: int = 20) -> list[dict[str, float | str]]:
    visits = batch.node_visits
    starts_reached = {node: len(starts) for node, starts in batch.convergence_points.items()}
    scores = []
    for node, visit_count in visits.items():
        reach = starts_reached.get(node, 1)
        score = visit_count * reach / max(1, len(batch.walks))
        if reach > 1:
            scores.append({"node": node, "score": score, "visits": float(visit_count), "reach": float(reach)})
    return sorted(scores, key=lambda item: item["score"], reverse=True)[:limit]


def cluster_nodes_by_categories(
    client: WikipediaClient,
    nodes: list[str],
) -> dict[str, list[str]]:
    clusters: dict[str, list[str]] = defaultdict(list)
    for node in nodes:
        category_text = " ".join(client.get_categories(node)).lower()
        matched = False
        for theme, keywords in THEME_KEYWORDS.items():
            if any(keyword in category_text for keyword in keywords):
                clusters[theme].append(node)
                matched = True
                break
        if not matched:
            clusters["Other"].append(node)
    return dict(clusters)
