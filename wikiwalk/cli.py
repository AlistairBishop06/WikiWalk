from __future__ import annotations

import argparse
import json
from pathlib import Path

from .analysis import (
    attractor_nodes,
    centrality,
    cluster_nodes_by_categories,
    common_chains,
    convergence_hubs,
    deep_chains_before_convergence,
    loop_summary,
    semantic_gravity_wells,
)
from .api import WikipediaClient
from .export import export_json, export_node_visits_csv
from .graphing import graph_from_walk_batch, load_graph, save_graph
from .simulator import run_monte_carlo
from .visualize import draw_graph, draw_visit_heatmap
from .walker import WalkBatch, run_walks


def _client(args: argparse.Namespace) -> WikipediaClient:
    return WikipediaClient(
        language=args.language,
        cache_path=args.cache,
        throttle_seconds=args.throttle,
        seed=args.seed,
        user_agent=args.user_agent,
    )


def _print_summary(batch: WalkBatch) -> None:
    print(f"walks: {len(batch.walks)}")
    print(f"unique nodes: {len(batch.node_visits)}")
    print("\nTop convergence hubs:")
    for hub in convergence_hubs(batch, limit=10):
        print(f"  {hub['node']} | starts={hub['starts']} visits={hub['visits']}")
    print("\nAttractors:")
    for node, count in attractor_nodes(batch, limit=10):
        print(f"  {node}: {count}")
    print("\nCycles:")
    for row in loop_summary(batch)[:10]:
        print(f"  {' -> '.join(row['cycle'])} | length={row['length']} freq={row['frequency']}")
    print("\nCommon chains:")
    for chain, count in common_chains(batch, limit=10):
        print(f"  {' -> '.join(chain)} | {count}")


def _load_batch(path: str | Path) -> WalkBatch:
    from .walker import WalkResult

    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    return WalkBatch(
        [
            WalkResult(
                start=item["start"],
                path=item["path"],
                cycle=item.get("cycle"),
                terminal=item.get("terminal"),
            )
            for item in payload["walks"]
        ]
    )


def run_walks_command(args: argparse.Namespace) -> None:
    client = _client(args)
    starts = args.pages if args.pages else None
    batch = run_walks(client, start_count=args.start, steps=args.steps, starts=starts)
    graph = graph_from_walk_batch(batch)
    extra = {
        "analysis": {
            "convergence_hubs": convergence_hubs(batch),
            "loops": loop_summary(batch),
            "deep_chains": deep_chains_before_convergence(batch),
            "attractors": attractor_nodes(batch),
            "semantic_gravity_wells": semantic_gravity_wells(batch),
            "centrality": centrality(graph),
        }
    }
    if args.cluster:
        nodes = [hub["node"] for hub in convergence_hubs(batch, limit=args.cluster_limit)]
        extra["analysis"]["topic_clusters"] = cluster_nodes_by_categories(client, nodes)
    if args.output_json:
        export_json(batch, args.output_json, extra=extra)
    if args.output_csv:
        export_node_visits_csv(batch, args.output_csv)
    if args.graph:
        save_graph(graph, args.graph)
    _print_summary(batch)


def build_graph_command(args: argparse.Namespace) -> None:
    client = _client(args)
    batch = run_walks(client, start_count=args.nodes, steps=args.steps)
    graph = graph_from_walk_batch(batch)
    save_graph(graph, args.output)
    print(f"saved graph with {graph.number_of_nodes()} nodes and {graph.number_of_edges()} edges to {args.output}")


def analyse_command(args: argparse.Namespace) -> None:
    batch = _load_batch(args.input_json)
    graph = graph_from_walk_batch(batch)
    payload = {
        "convergence_hubs": convergence_hubs(batch, args.limit),
        "node_visits": batch.node_visits.most_common(args.limit),
        "loops": loop_summary(batch)[: args.limit],
        "deep_chains": deep_chains_before_convergence(batch, args.limit),
        "attractors": attractor_nodes(batch, args.limit),
        "semantic_gravity_wells": semantic_gravity_wells(batch, args.limit),
        "centrality": centrality(graph, args.limit),
        "common_chains": [
            {"chain": list(chain), "frequency": count}
            for chain, count in common_chains(batch, limit=args.limit)
        ],
    }
    print(json.dumps(payload, indent=2))


def visualise_command(args: argparse.Namespace) -> None:
    if args.input_graph:
        graph = load_graph(args.input_graph)
    else:
        batch = _load_batch(args.input_json)
        graph = graph_from_walk_batch(batch)
        if args.heatmap:
            draw_visit_heatmap(batch, args.heatmap)
            print(f"saved heatmap to {args.heatmap}")
    draw_graph(graph, args.output, max_nodes=args.max_nodes)
    print(f"saved graph visualisation to {args.output}")


def simulate_command(args: argparse.Namespace) -> None:
    result = run_monte_carlo(
        language=args.language,
        cache_path=args.cache,
        throttle_seconds=args.throttle,
        seed=args.seed,
        runs=args.runs,
        starts_per_run=args.start,
        steps=args.steps,
        user_agent=args.user_agent,
    )
    payload = {
        "runs": result.runs,
        "starts_per_run": result.starts_per_run,
        "steps": result.steps,
        "endpoint_distribution": dict(result.endpoint_distribution.most_common(args.limit)),
        "stability": dict(list(result.stability.items())[: args.limit]),
    }
    if args.output_json:
        path = Path(args.output_json)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="wikiwalk", description="Wikipedia first-link graph explorer")
    parser.add_argument("--language", default="en")
    parser.add_argument("--cache", default=".wikiwalk_cache.sqlite")
    parser.add_argument("--throttle", type=float, default=0.5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--user-agent", default="wiki-first-link-walker/0.1 (educational graph analysis)")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run = subparsers.add_parser("run-walks", help="run first-link walks from random or explicit pages")
    _add_global_overrides(run)
    run.add_argument("--start", type=int, default=50, help="number of random starts")
    run.add_argument("--steps", type=int, default=20)
    run.add_argument("--pages", nargs="*", help="explicit start pages; overrides random starts")
    run.add_argument("--output-json", default="outputs/walks.json")
    run.add_argument("--output-csv", default="outputs/node_visits.csv")
    run.add_argument("--graph", default="outputs/graph.graphml")
    run.add_argument("--cluster", action="store_true")
    run.add_argument("--cluster-limit", type=int, default=20)
    run.set_defaults(func=run_walks_command)

    build = subparsers.add_parser("build-graph", help="build and save a directed first-link graph")
    _add_global_overrides(build)
    build.add_argument("--nodes", type=int, default=1000)
    build.add_argument("--steps", type=int, default=20)
    build.add_argument("--output", default="outputs/wikiwalk.graphml")
    build.set_defaults(func=build_graph_command)

    analyse = subparsers.add_parser("analyse-convergence", help="analyse a saved walks JSON file")
    _add_global_overrides(analyse)
    analyse.add_argument("--input-json", default="outputs/walks.json")
    analyse.add_argument("--limit", type=int, default=20)
    analyse.set_defaults(func=analyse_command)

    visualise = subparsers.add_parser("visualise", help="render a graph PNG and optional heatmap")
    _add_global_overrides(visualise)
    visualise.add_argument("--input-json", default="outputs/walks.json")
    visualise.add_argument("--input-graph")
    visualise.add_argument("--output", default="outputs/graph.png")
    visualise.add_argument("--heatmap", default="outputs/heatmap.png")
    visualise.add_argument("--max-nodes", type=int, default=100)
    visualise.set_defaults(func=visualise_command)

    simulate = subparsers.add_parser("simulate", help="run Monte Carlo endpoint simulations")
    _add_global_overrides(simulate)
    simulate.add_argument("--runs", type=int, default=10)
    simulate.add_argument("--start", type=int, default=100, help="starts per run")
    simulate.add_argument("--steps", type=int, default=20)
    simulate.add_argument("--limit", type=int, default=20)
    simulate.add_argument("--output-json", default="outputs/simulation.json")
    simulate.set_defaults(func=simulate_command)
    return parser


def _add_global_overrides(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--language", default=argparse.SUPPRESS)
    parser.add_argument("--cache", default=argparse.SUPPRESS)
    parser.add_argument("--throttle", type=float, default=argparse.SUPPRESS)
    parser.add_argument("--seed", type=int, default=argparse.SUPPRESS)
    parser.add_argument("--user-agent", default=argparse.SUPPRESS)


def main() -> None:
    parser = make_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
