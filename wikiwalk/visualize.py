from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx

from .walker import WalkBatch


def draw_graph(graph: nx.DiGraph, path: str | Path, max_nodes: int = 100) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if graph.number_of_nodes() > max_nodes:
        ranked = sorted(graph.degree, key=lambda item: item[1], reverse=True)[:max_nodes]
        graph = graph.subgraph([node for node, _ in ranked]).copy()
    plt.figure(figsize=(14, 10))
    pos = nx.spring_layout(graph, seed=42, k=0.8)
    weights = [graph[u][v].get("weight", 1) for u, v in graph.edges]
    nx.draw_networkx_nodes(graph, pos, node_size=450, node_color="#6baed6", alpha=0.9)
    nx.draw_networkx_edges(graph, pos, width=[max(1, w) for w in weights], alpha=0.35, arrows=True)
    nx.draw_networkx_labels(graph, pos, font_size=7)
    plt.axis("off")
    plt.tight_layout()
    plt.savefig(path, dpi=180)
    plt.close()


def draw_visit_heatmap(batch: WalkBatch, path: str | Path, limit: int = 40) -> None:
    visits = batch.node_visits.most_common(limit)
    labels = [node for node, _ in visits]
    values = [[count] for _, count in visits]
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(8, max(5, len(labels) * 0.25)))
    plt.imshow(values, aspect="auto", cmap="YlOrRd")
    plt.yticks(range(len(labels)), labels, fontsize=7)
    plt.xticks([0], ["visits"])
    plt.colorbar(label="visit count")
    plt.tight_layout()
    plt.savefig(path, dpi=180)
    plt.close()
