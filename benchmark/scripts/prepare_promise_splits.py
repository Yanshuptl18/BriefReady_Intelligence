"""Create project-grouped PROMISE+ splits with near-duplicate projects co-located."""

from __future__ import annotations

import json
import random
import re
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "benchmark" / "data" / "promise_plus" / "classification.jsonl"
MANIFEST = ROOT / "benchmark" / "data" / "promise_plus" / "promise_split_manifest.json"
SEED = 20261206
THRESHOLD = 0.90


def _similarity(left: str, right: str) -> float:
    try:
        from rapidfuzz.fuzz import ratio
        return ratio(left, right) / 100.0
    except ImportError:
        return SequenceMatcher(None, left, right, autojunk=False).ratio()


def prepare() -> dict:
    rows = []
    with DATA.open("r", encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                row = json.loads(line)
                row["project_id"] = str(row["project_id"])
                row["normalized_text"] = re.sub(r"[^a-z0-9]+", " ", row["original_text"].casefold()).strip()
                rows.append(row)
    projects = sorted({row["project_id"] for row in rows})
    parent = {project: project for project in projects}

    def find(item: str) -> str:
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    def union(left: str, right: str) -> None:
        a, b = find(left), find(right)
        if a != b:
            parent[max(a, b)] = min(a, b)

    near_edges = []
    for index, left in enumerate(rows):
        a = left["normalized_text"]
        if not a:
            continue
        for right in rows[index + 1:]:
            if left["project_id"] == right["project_id"]:
                continue
            b = right["normalized_text"]
            if not b or min(len(a), len(b)) / max(len(a), len(b)) < 0.80:
                continue
            score = _similarity(a, b)
            if score >= THRESHOLD:
                union(left["project_id"], right["project_id"])
                near_edges.append({"left_case_id": left["case_id"], "right_case_id": right["case_id"], "left_project_id": left["project_id"], "right_project_id": right["project_id"], "similarity": round(score, 5)})

    components: dict[str, list[str]] = defaultdict(list)
    project_rows = defaultdict(int)
    for row in rows:
        project_rows[row["project_id"]] += 1
    for project in projects:
        components[find(project)].append(project)
    component_rows = [
        {"project_ids": sorted(ids), "record_count": sum(project_rows[project] for project in ids)}
        for ids in components.values()
    ]
    rng = random.Random(SEED)
    rng.shuffle(component_rows)
    targets = {"development": len(rows) * 0.80, "validation": len(rows) * 0.10, "held_out": len(rows) * 0.10}
    counts = {key: 0 for key in targets}
    assignment = {}
    for component in component_rows:
        split = max(targets, key=lambda key: targets[key] - counts[key])
        for project in component["project_ids"]:
            assignment[project] = split
        counts[split] += component["record_count"]
    manifest = {
        "split_seed": SEED,
        "group_field": "project_id plus transitive cross-project near-duplicate components",
        "split_fractions_target": {"development": 0.8, "validation": 0.1, "held_out": 0.1},
        "split_record_counts": counts,
        "unique_projects": len(projects),
        "project_component_count": len(component_rows),
        "project_assignments": dict(sorted(assignment.items())),
        "near_duplicate_threshold": THRESHOLD,
        "near_duplicate_method": "rapidfuzz.fuzz.ratio when installed, otherwise difflib.SequenceMatcher; normalized alphanumeric text; length ratio prefilter 0.80",
        "near_duplicate_project_edges": near_edges,
        "near_duplicate_project_edge_count": len(near_edges),
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: manifest[key] for key in ("split_record_counts", "unique_projects", "project_component_count", "near_duplicate_project_edge_count")}, indent=2))
    return manifest


if __name__ == "__main__":
    prepare()
