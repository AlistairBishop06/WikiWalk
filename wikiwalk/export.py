from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from .walker import WalkBatch


def batch_to_dict(batch: WalkBatch) -> dict[str, Any]:
    return {
        "walks": [
            {
                "start": walk.start,
                "path": walk.path,
                "cycle": walk.cycle,
                "terminal": walk.terminal,
            }
            for walk in batch.walks
        ],
        "node_visits": dict(batch.node_visits),
        "convergence_points": batch.convergence_points,
        "terminal_counts": dict(batch.terminal_counts),
        "cycle_counts": {" -> ".join(cycle): count for cycle, count in batch.cycle_counts.items()},
    }


def export_json(batch: WalkBatch, path: str | Path, extra: dict[str, Any] | None = None) -> None:
    payload = batch_to_dict(batch)
    if extra:
        payload.update(extra)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


def export_node_visits_csv(batch: WalkBatch, path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["node", "visits"])
        writer.writerows(batch.node_visits.most_common())
