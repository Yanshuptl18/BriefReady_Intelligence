"""Check grouped PROMISE+ split isolation and cross-split text similarity."""

from __future__ import annotations

import hashlib
import json
import re
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "benchmark" / "data" / "promise_plus" / "classification.jsonl"
MANIFEST = ROOT / "benchmark" / "data" / "promise_plus" / "promise_split_manifest.json"
OUT = ROOT / "benchmark" / "metadata" / "promise_leakage_report.json"
THRESHOLD = 0.90


def similarity(left: str, right: str) -> tuple[float, str]:
    try:
        from rapidfuzz.fuzz import ratio
        return ratio(left, right) / 100.0, "rapidfuzz.fuzz.ratio"
    except ImportError:
        return SequenceMatcher(None, left, right, autojunk=False).ratio(), "difflib.SequenceMatcher"


def run() -> dict:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assignment = manifest["project_assignments"]
    records = []
    with DATA.open("r", encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            row = json.loads(line)
            project = str(row["project_id"])
            text = re.sub(r"[^a-z0-9]+", " ", row["original_text"].casefold()).strip()
            records.append({"case_id": row["case_id"], "project_id": project, "split": assignment[project], "text": text})

    exact_index: dict[str, list[dict]] = defaultdict(list)
    for row in records:
        exact_index[row["text"]].append(row)
    exact_pairs = []
    for same_text_rows in exact_index.values():
        for index, left in enumerate(same_text_rows):
            for right in same_text_rows[index + 1:]:
                if left["split"] != right["split"]:
                    exact_pairs.append({"left_case_id": left["case_id"], "right_case_id": right["case_id"], "left_project_id": left["project_id"], "right_project_id": right["project_id"], "text_sha256": hashlib.sha256(left["text"].encode()).hexdigest()})

    by_split: dict[str, list[dict]] = defaultdict(list)
    for row in records:
        by_split[row["split"]].append(row)
    split_names = ("development", "validation", "held_out")
    near_pairs = []
    method = "uninitialized"
    for index, left_split in enumerate(split_names):
        for right_split in split_names[index + 1:]:
            for left in by_split[left_split]:
                a = left["text"]
                if not a:
                    continue
                for right in by_split[right_split]:
                    b = right["text"]
                    if not b:
                        continue
                    if min(len(a), len(b)) / max(len(a), len(b)) < 0.80:
                        continue
                    score, method = similarity(a, b)
                    if score >= THRESHOLD:
                        near_pairs.append({"left_case_id": left["case_id"], "right_case_id": right["case_id"], "left_project_id": left["project_id"], "right_project_id": right["project_id"], "similarity": round(score, 5)})

    project_split_counts = defaultdict(set)
    for row in records:
        project_split_counts[row["project_id"]].add(row["split"])
    group_leaks = {project: sorted(splits) for project, splits in project_split_counts.items() if len(splits) > 1}
    report = {
        "dataset": "PROMISE+",
        "source_record_count": len(records),
        "group_field": "project_id",
        "split_seed": manifest["split_seed"],
        "split_record_counts": {split: len(rows) for split, rows in by_split.items()},
        "unique_projects": len(project_split_counts),
        "projects_spanning_splits": group_leaks,
        "cross_split_exact_duplicate_count": len(exact_pairs),
        "cross_split_exact_duplicate_pairs": exact_pairs,
        "cross_split_near_duplicate_threshold": THRESHOLD,
        "cross_split_near_duplicate_method": method,
        "length_ratio_prefilter": 0.80,
        "cross_split_near_duplicate_candidate_count": len(near_pairs),
        "cross_split_near_duplicate_candidates": near_pairs,
        "limitations": "Near-duplicate candidates are character-similarity screening results, not semantic duplicate judgments.",
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("source_record_count", "split_record_counts", "unique_projects", "cross_split_exact_duplicate_count", "cross_split_near_duplicate_candidate_count", "cross_split_near_duplicate_method")}, indent=2))
    return report


if __name__ == "__main__":
    run()
