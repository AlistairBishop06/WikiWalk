# Wikipedia First-Link Walker

Explore Wikipedia as a directed graph by repeatedly following the first valid link in the main article text.

The tool uses the Wikipedia API, caches API responses in SQLite, throttles requests, and keeps runs reproducible where the client controls sampling and analysis.

## Install

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
```

## CLI

Run random walks:

```powershell
wikiwalk run-walks --start 50 --steps 20 --seed 42
```

Start from explicit pages:

```powershell
wikiwalk run-walks --start 3 --steps 25 --pages "Python (programming language)" Mathematics London
```

Build a graph snapshot:

```powershell
wikiwalk build-graph --nodes 1000 --steps 20 --output outputs/wikiwalk.graphml
```

Analyse saved walks:

```powershell
wikiwalk analyse-convergence --input-json outputs/walks.json
```

Run Monte Carlo endpoint simulations:

```powershell
wikiwalk simulate --runs 10 --start 100 --steps 20 --seed 42
```

Visualise:

```powershell
wikiwalk visualise --input-json outputs/walks.json --output outputs/graph.png --heatmap outputs/heatmap.png
```

## Outputs

- `outputs/walks.json`: paths, convergence points, cycles, terminals, and analysis.
- `outputs/node_visits.csv`: visit frequencies.
- `outputs/graph.graphml`: directed graph with weighted first-link transitions.
- `outputs/graph.png` and `outputs/heatmap.png`: visual summaries.

When `--seed` is set, random starts are generated through deterministic seeded `allpages` probes. Exact results can still drift if Wikipedia itself changes, but repeated runs against the same wiki state and cache use the same start sequence.

## What Counts As A Valid Link

The extractor reads API-rendered article HTML and focuses on `.mw-parser-output`. It removes common non-body elements such as infoboxes, sidebars, navboxes, references, tables, edit links, and hatnotes. It rejects non-article namespaces such as `File:`, `Category:`, `Help:`, `Wikipedia:`, `Template:`, `Special:`, and talk/user pages. Disambiguation pages are treated as terminals.

## Analysis Included

- convergence hubs
- node visit frequencies
- repeated cycles and loop stability
- deep chains before convergence
- degree and betweenness centrality
- attractor endpoint distribution
- semantic gravity well scoring
- lightweight category-based topic clustering with `--cluster`
