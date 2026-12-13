"""Prepare source-faithful UStAI splits for repeatable local evaluation.

This adapter retains all original fields and values. It assigns grouped splits
by abstract so related stories and their links cannot cross splits. It does not
create or infer annotations and it never calls an LLM.
"""

from __future__ import annotations

import csv
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "benchmark" / "data" / "ustai" / "UStAI-annotated_V2.csv"
OUT = ROOT / "benchmark" / "data" / "ustai"
SEED = 20261206
SOURCE_URL = "https://huggingface.co/datasets/Asma/UStAI"
PAPER_URL = "https://doi.org/10.1145/3727582.3728689"
LINK_FIELDS = ("Conflict-free, us", "Unique, us", "Meas-ends relation, us")


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.casefold()).strip()


def _links(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def prepare() -> dict:
    if not DATASET.is_file():
        raise FileNotFoundError(f"Missing UStAI source file: {DATASET}")
    raw_bytes = DATASET.read_bytes()
    with DATASET.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        headers = reader.fieldnames or []
        source_rows = list(reader)

    required = {"ID", "Abstract", "LLM", "User story", *LINK_FIELDS}
    missing = sorted(required - set(headers))
    if missing:
        raise ValueError(f"UStAI source is missing required columns: {missing}")
    if not source_rows:
        raise ValueError("UStAI source file contains no records")

    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row_number, raw in enumerate(source_rows, start=2):
        abstract_id = (raw.get("Abstract") or "").strip()
        story = raw.get("User story") or ""
        if not abstract_id or not story.strip():
            raise ValueError(f"Missing abstract or story at CSV line {row_number}")
        row = dict(raw)
        row["__source_row_number"] = str(row_number)
        groups[abstract_id].append(row)

    abstract_ids = sorted(groups)
    rng = random.Random(SEED)
    rng.shuffle(abstract_ids)
    n_groups = len(abstract_ids)
    n_test = max(1, round(n_groups * 0.10))
    n_validation = max(1, round(n_groups * 0.10))
    n_development = n_groups - n_validation - n_test
    if n_development < 1:
        raise ValueError("Not enough abstract groups for grouped splits")
    assignments = {
        **{group: "held_out" for group in abstract_ids[:n_test]},
        **{group: "validation" for group in abstract_ids[n_test:n_test + n_validation]},
        **{group: "development" for group in abstract_ids[n_test + n_validation:]},
    }

    source_ids: dict[str, list[str]] = defaultdict(list)
    records: dict[str, list[dict]] = {"development": [], "validation": [], "held_out": []}
    for abstract_id in sorted(groups):
        for raw in groups[abstract_id]:
            original_id = (raw.get("ID") or "").strip()
            if original_id:
                source_ids[original_id].append(abstract_id)
            row_number = int(raw.pop("__source_row_number"))
            source_annotations = {name: value for name, value in raw.items() if name not in {"ID", "Abstract", "LLM", "User story"}}
            record = {
                "case_id": f"USTAI-ROW-{row_number - 1:04d}",
                "evaluation_track": "ustai_user_story_quality_and_relations",
                "source_type": "llm_generated_user_story_with_source_annotations",
                "source_name": "UStAI: Leveraging LLMs for User Stories in AI Systems",
                "source_url": SOURCE_URL,
                "source_paper_url": PAPER_URL,
                "license": "Apache-2.0 (Hugging Face dataset card)",
                "original_record_id": raw.get("ID"),
                "source_row_number": row_number,
                "split_group_id": abstract_id,
                "split": assignments[abstract_id],
                "source_abstract_id": abstract_id,
                "source_model": raw.get("LLM"),
                "source_user_story_number": raw.get("US_num"),
                "original_text": raw.get("User story"),
                "source_annotations": source_annotations,
                "source_annotation_provenance": (
                    "Source paper reports annotation by its first author and a software-engineering graduate student; "
                    "100 stories were re-evaluated by three experienced software engineers. Reported kappa: "
                    "0.93 for QUS quality attributes, 0.88 for ethics, and 0.76 for NFRs. "
                    "The 100-story validation subset is not identified in this CSV."
                ),
                "annotation_status": "UNVERIFIED",
            }
            records[assignments[abstract_id]].append(record)

    duplicate_ids = {key: values for key, values in source_ids.items() if len(values) > 1}
    link_stats = Counter()
    cross_group_links = []
    dangling_links = []
    for record in sum(records.values(), []):
        for field in LINK_FIELDS:
            for target in _links(record["source_annotations"].get(field) or ""):
                link_stats[field] += 1
                target_groups = source_ids.get(target, [])
                if not target_groups:
                    dangling_links.append({"source_row": record["source_row_number"], "field": field, "target_id": target})
                elif record["source_abstract_id"] not in target_groups:
                    cross_group_links.append({"source_row": record["source_row_number"], "field": field, "target_id": target, "target_abstract_ids": sorted(set(target_groups))})

    # Similarity checks run only across assigned splits; raw text is untouched.
    by_split = {
        split: [(row["case_id"], _normalize(row["original_text"])) for row in split_rows]
        for split, split_rows in records.items()
    }
    near_duplicate_pairs = []
    split_names = ("development", "validation", "held_out")
    for left_index, left_split in enumerate(split_names):
        for right_split in split_names[left_index + 1:]:
            for left_id, left_text in by_split[left_split]:
                if not left_text:
                    continue
                for right_id, right_text in by_split[right_split]:
                    if not right_text:
                        continue
                    matcher = SequenceMatcher(None, left_text, right_text, autojunk=False)
                    # quick_ratio is a cheap upper bound; only likely pairs go
                    # through the slower order-sensitive similarity calculation.
                    if matcher.quick_ratio() < 0.90:
                        continue
                    score = matcher.ratio()
                    if score >= 0.90:
                        near_duplicate_pairs.append({"left_case_id": left_id, "right_case_id": right_id, "similarity": round(score, 4)})

    split_counts = {split: len(rows) for split, rows in records.items()}
    split_group_counts = {split: sum(value == split for value in assignments.values()) for split in records}
    all_rows = sum(records.values(), [])
    stats = {
        "dataset": "UStAI",
        "source_url": SOURCE_URL,
        "paper_url": PAPER_URL,
        "source_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "source_bytes": len(raw_bytes),
        "source_record_count": len(source_rows),
        "field_names": headers,
        "group_count_by_abstract": len(groups),
        "source_model_counts": dict(Counter((row.get("LLM") or "") for row in source_rows)),
        "split_seed": SEED,
        "split_group_method": "Deterministic shuffle of unique Abstract IDs; all rows for an abstract remain together.",
        "split_record_counts": split_counts,
        "split_group_counts": split_group_counts,
        "source_id_unique_count": len(source_ids),
        "duplicate_source_id_count": len(duplicate_ids),
        "duplicate_source_ids": duplicate_ids,
        "relationship_token_counts": dict(link_stats),
        "dangling_relationship_count": len(dangling_links),
        "dangling_relationships": dangling_links,
        "cross_abstract_relationship_count": len(cross_group_links),
        "cross_abstract_relationships": cross_group_links,
        "cross_split_near_duplicate_threshold": 0.90,
        "cross_split_near_duplicate_method": "difflib.SequenceMatcher over casefolded alphanumeric text; candidate screen only.",
        "cross_split_near_duplicate_pair_count": len(near_duplicate_pairs),
        "cross_split_near_duplicate_pairs": near_duplicate_pairs,
        "briefready_annotation_status_counts": dict(Counter(row["annotation_status"] for row in all_rows)),
        "source_annotation_note": "Source QUS, NFR, ethics, and relationship values are retained verbatim. Missing values are not treated as negative labels.",
        "source_annotations_are_claimed_as_human_annotated": True,
        "independent_validation_scope": "100 stories; quality kappa 0.93, ethics kappa 0.88, NFR kappa 0.76 as reported by the paper; the validation rows are not identified in the CSV.",
        "benchmark_scope_limit": "LLM-generated user stories for quality and relation tasks; not authentic client conversations and not a full BriefReady client-message workflow set.",
    }
    outputs = {
        "ustai_development.jsonl": records["development"],
        "ustai_validation.jsonl": records["validation"],
        "ustai_held_out.jsonl": records["held_out"],
    }
    for filename, rows in outputs.items():
        (OUT / filename).write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    (OUT / "ustai_split_manifest.json").write_text(json.dumps({"split_seed": SEED, "group_field": "Abstract", "abstract_assignments": dict(sorted(assignments.items())), "record_counts": split_counts, "group_counts": split_group_counts}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ROOT / "benchmark" / "metadata" / "ustai_statistics.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    source_metadata = {
        "dataset": "UStAI: Leveraging LLMs for User Stories in AI Systems",
        "authors": ["Asma Yamani", "Malak Baslyman", "Moataz Ahmed"],
        "paper_doi": "10.1145/3727582.3728689",
        "paper_url": PAPER_URL,
        "dataset_card_url": SOURCE_URL,
        "repository_url": "https://github.com/asmayamani/UStAI",
        "dataset_version": "Hugging Face main at download; commit b6afd5d (verified file page)",
        "published": "2025",
        "license": "Apache-2.0 (as declared by the Hugging Face dataset card)",
        "file_manifest": [{"filename": DATASET.name, "bytes": len(raw_bytes), "sha256": hashlib.sha256(raw_bytes).hexdigest(), "role": "1,260 user stories with source QUS, NFR, ethics, and relationship annotations"}],
        "source_data_character": "LLM-generated user stories from scholarly abstracts, not authentic client conversations.",
        "annotation_process": "Paper reports annotation by first author and a software-engineering graduate student; 100 records were re-evaluated by three experienced software engineers.",
        "reported_validation": {"sample_size": 100, "quality_attributes_kappa": 0.93, "ethics_kappa": 0.88, "nfr_kappa": 0.76, "subset_ids_available_in_csv": False},
        "attribution": "Yamani, A., Baslyman, M., and Ahmed, M. (2025). Leveraging LLMs for User Stories in AI Systems: UStAI Dataset. PROMISE '25. https://doi.org/10.1145/3727582.3728689",
    }
    (ROOT / "benchmark" / "metadata" / "ustai_sources.json").write_text(json.dumps(source_metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    source_schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "UStAI source-faithful benchmark row",
        "description": "Original UStAI annotations are preserved verbatim. Missing source labels remain missing, not negative. BriefReady annotation status is UNVERIFIED.",
        "type": "object",
        "required": ["case_id", "evaluation_track", "source_name", "source_url", "license", "source_row_number", "split_group_id", "split", "source_abstract_id", "source_model", "original_text", "source_annotations", "annotation_status"],
        "properties": {
            "case_id": {"type": "string"},
            "evaluation_track": {"const": "ustai_user_story_quality_and_relations"},
            "source_name": {"type": "string"},
            "source_url": {"type": "string", "format": "uri"},
            "source_paper_url": {"type": "string", "format": "uri"},
            "license": {"type": "string"},
            "original_record_id": {"type": ["string", "null"]},
            "source_row_number": {"type": "integer", "minimum": 2},
            "split_group_id": {"type": "string"},
            "split": {"enum": ["development", "validation", "held_out"]},
            "source_abstract_id": {"type": "string"},
            "source_model": {"type": "string"},
            "source_user_story_number": {"type": "string"},
            "original_text": {"type": "string", "minLength": 1},
            "source_annotations": {"type": "object", "additionalProperties": {"type": "string"}},
            "source_annotation_provenance": {"type": "string"},
            "annotation_status": {"const": "UNVERIFIED"}
        }
    }
    (ROOT / "benchmark" / "metadata" / "ustai.schema.json").write_text(json.dumps(source_schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return stats


if __name__ == "__main__":
    result = prepare()
    print(json.dumps({key: result[key] for key in (
        "source_record_count", "group_count_by_abstract", "split_record_counts", "split_group_counts",
        "duplicate_source_id_count", "dangling_relationship_count", "cross_abstract_relationship_count",
        "cross_split_near_duplicate_pair_count", "source_sha256",
    )}, indent=2))
