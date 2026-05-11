from __future__ import annotations

from pathlib import Path

import networkx as nx

from .api import WikipediaClient
from .walker import WalkBatch, walk_from_page


def graph_from_walk_batch(batch: WalkBatch) -> nx.DiGraph:
    graph = nx.DiGraph()
    for walk in batch.walks:
        for node in walk.path:
            graph.add_node(node)
        for source, target in zip(walk.path, walk.path[1:]):
            if graph.has_edge(source, target):
                graph[source][target]["weight"] += 1
            else:
                graph.add_edge(source, target, weight=1)
    return graph


def build_graph(client: WikipediaClient, nodes: int, steps: int) -> nx.DiGraph:
    graph = nx.DiGraph()
    starts = client.get_random_pages(nodes)
    for start in starts:
        walk = walk_from_page(client, start, steps)
        graph = nx.compose(graph, graph_from_walk_batch(WalkBatch([walk])))
    return graph


def save_graph(graph: nx.DiGraph, path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    suffix = path.suffix.lower()
    if suffix == ".graphml":
        nx.write_graphml(graph, path)
    elif suffix in {".edgelist", ".txt"}:
        nx.write_weighted_edgelist(graph, path, delimiter=",")
    else:
        raise ValueError("Graph snapshots must be .graphml, .edgelist, or .txt")


def load_graph(path: str | Path) -> nx.DiGraph:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".graphml":
        return nx.read_graphml(path)
    if suffix in {".edgelist", ".txt"}:
        return nx.read_weighted_edgelist(path, delimiter=",", create_using=nx.DiGraph)
    raise ValueError("Graph snapshots must be .graphml, .edgelist, or .txt")
