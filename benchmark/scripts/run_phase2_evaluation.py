"""Run Phase 2 only on requested splits; held-out files are not read by default."""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import run_deterministic_evaluation as base

from app.services.benchmark_mapping_service import (
    PROMISE_SOURCE_TO_BINARY,
    map_nfr_prediction,
    map_promise_prediction,
)
from app.services.pairwise_conflict_service import detect_pairwise_conflicts


ROOT = base.ROOT
BENCHMARK = ROOT / "benchmark"
OUTPUT = BENCHMARK / "results" / "phase2"
ALL_SPLITS = ("development", "validation", "held_out")


def _read_inputs(splits: set[str]) -> list[dict]:
    records: list[dict] = []
    assignments = json.loads((BENCHMARK / "data" / "promise_plus" / "promise_split_manifest.json").read_text(encoding="utf-8"))["project_assignments"]
    with (BENCHMARK / "data" / "promise_plus" / "classification.jsonl").open("r", encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            row = json.loads(line)
            split = assignments[str(row["project_id"])]
            if split not in splits:
                continue
            row["split"] = split
            row["group_id"] = str(row["project_id"])
            row["source_type"] = "source_annotated_requirement"
            records.append(row)

    for split in ALL_SPLITS:
        if split not in splits:
            continue
        for row in base._read_jsonl(BENCHMARK / "data" / "ustai" / f"ustai_{split}.jsonl"):
            row["group_id"] = row["source_abstract_id"]
            records.append(row)

    workflow_files = {
        "development": BENCHMARK / "data" / "full_workflow" / "development.jsonl",
        "held_out": BENCHMARK / "data" / "full_workflow" / "held_out.jsonl",
    }
    for split in ("development", "held_out"):
        if split in splits:
            records.extend(base._read_jsonl(workflow_files[split]))
    return records


def _predict_pair(pair: dict) -> dict:
    start = time.perf_counter()
    try:
        candidates = detect_pairwise_conflicts(pair["left_text"], pair["right_text"])
        structured = [candidate.__dict__ for candidate in candidates]
        return {
            **pair,
            "prediction": "positive" if candidates else "negative",
            "success": True,
            "execution_mode": "deterministic_pairwise_evaluation_component",
            "latency_seconds": time.perf_counter() - start,
            "detected_conflicts": structured,
            "error": None,
        }
    except Exception as exc:
        return {
            **pair,
            "prediction": None,
            "success": False,
            "execution_mode": "deterministic_pairwise_evaluation_component",
            "latency_seconds": time.perf_counter() - start,
            "detected_conflicts": [],
            "error": type(exc).__name__,
        }


def _track_metrics(rows: list[dict], track: str, split: str) -> dict:
    if track == "promise_plus_requirement_classification_only":
        return base._score(
            [row for row in rows if row["split"] == split and row.get("classification_truth")],
            "classification_truth", "classification_prediction", "classification_group_id",
        )
    return base._score(
        [row for row in rows if row["split"] == split],
        "nfr_truth", "nfr_prediction", "nfr_group_id",
    )


def evaluate(splits: set[str]) -> dict:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    records = _read_inputs(splits)
    pair_rows, pair_stats = base._ustai_conflict_pairs(records)
    predictions: list[dict] = []
    failures: list[dict] = []
    start = time.perf_counter()
    for index, record in enumerate(records, start=1):
        result = base._predict(record)
        if result.get("evaluation_track") == "promise_plus_requirement_classification_only":
            result["classification_prediction"] = map_promise_prediction(result.get("predicted_categories") or [])
        elif result.get("evaluation_track") == "ustai_user_story_quality_and_relations":
            attributes = sorted({
                item.get("non_functional_attribute")
                for item in (result.get("response") or {}).get("requirements", [])
                if item.get("non_functional_attribute")
            })
            result["predicted_quality_attributes"] = attributes
            result["nfr_prediction"] = map_nfr_prediction(result.get("predicted_categories") or [], attributes)
        predictions.append(result)
        if not result["success"]:
            failures.append({"case_id": result["case_id"], "track": result["evaluation_track"], "error_category": result["error"]})
        if index % 500 == 0:
            print(f"processed {index}/{len(records)}")
    elapsed = time.perf_counter() - start
    pair_predictions = [_predict_pair(pair) for pair in pair_rows]

    (OUTPUT / "predictions.jsonl").write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in predictions), encoding="utf-8")
    (OUTPUT / "pair_predictions.jsonl").write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in pair_predictions), encoding="utf-8")

    by_track: dict[str, list[dict]] = defaultdict(list)
    for row in predictions:
        by_track[row["evaluation_track"]].append(row)
    tracks = {}
    for track, rows in by_track.items():
        track_obj = {
            "record_count": len(rows),
            "success_count": sum(row["success"] for row in rows),
            "failure_count": sum(not row["success"] for row in rows),
            "mean_latency_seconds": sum(row["latency_seconds"] for row in rows) / len(rows) if rows else 0,
            "p95_latency_seconds": sorted(row["latency_seconds"] for row in rows)[min(len(rows) - 1, int(.95 * len(rows)))] if rows else 0,
            "mode_counts": dict(Counter(row["execution_mode"] or "failed_before_response" for row in rows)),
            "exact_quote_count": sum(row["exact_quote_count"] for row in rows),
            "nonempty_quote_count": sum(row["quote_count"] for row in rows),
        }
        if track == "promise_plus_requirement_classification_only":
            track_obj["classification"] = {split: _track_metrics(rows, track, split) for split in splits}
            track_obj["classification_coverage"] = {
                split: {
                    "total_rows": sum(row["split"] == split and row.get("classification_truth") in {"positive", "negative"} for row in rows),
                    "mapped_rows": sum(row["split"] == split and row.get("classification_prediction") in {"positive", "negative"} for row in rows),
                    "unmapped_mixed_category_rows": sum(row["split"] == split and row.get("classification_prediction") == "unmapped" for row in rows),
                    "coverage": (
                        sum(row["split"] == split and row.get("classification_prediction") in {"positive", "negative"} for row in rows)
                        / max(1, sum(row["split"] == split and row.get("classification_truth") in {"positive", "negative"} for row in rows))
                    ),
                    "scoring_note": "Metrics use mapped rows only; mixed functional/non-functional outputs are reported as unmapped abstentions, not forced into either class.",
                }
                for split in splits
            }
        elif track == "ustai_user_story_quality_and_relations":
            track_obj["nfr_presence_binary"] = {split: _track_metrics(rows, track, split) for split in splits}
        tracks[track] = track_obj

    promise_distribution = {
        split: dict(Counter(
            str((row.get("source_ground_truth") or {}).get("promise_plus_class_code") or "UNKNOWN")
            for row in predictions
            if row["evaluation_track"] == "promise_plus_requirement_classification_only" and row["split"] == split
        ))
        for split in splits
    }

    pair_metrics = {
        split: base._score([row for row in pair_predictions if row["split"] == split], "truth", "prediction", "group_id")
        for split in splits
    }
    error_rows = []
    for row in predictions:
        truth_key, pred_key = (
            ("classification_truth", "classification_prediction")
            if row["evaluation_track"] == "promise_plus_requirement_classification_only"
            else ("nfr_truth", "nfr_prediction")
        )
        if row.get("error"):
            error_rows.append({**row, "error_category": "processing_failure"})
        elif row.get(pred_key) == "unmapped":
            error_rows.append({**row, "error_category": "unmapped_prediction"})
        elif row.get(truth_key) in {"positive", "negative"} and row.get(truth_key) != row.get(pred_key):
            error_rows.append({**row, "error_category": "false_positive" if row[pred_key] == "positive" else "false_negative"})

    with (OUTPUT / "error_analysis.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        fields = ["evaluation_track", "split", "case_id", "group_id", "original_text", "source_ground_truth", "classification_truth", "classification_prediction", "nfr_truth", "nfr_prediction", "predicted_categories", "error_category", "response"]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in error_rows:
            writer.writerow({key: json.dumps(row.get(key), ensure_ascii=False) if isinstance(row.get(key), (dict, list)) else row.get(key) for key in fields})

    pair_errors = [row for row in pair_predictions if not row["success"] or row.get("truth") != row.get("prediction")]
    with (OUTPUT / "pair_error_analysis.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        fields = ["pair_id", "split", "group_id", "left_case_id", "right_case_id", "left_text", "right_text", "truth", "prediction", "source_relation", "detected_conflicts", "error"]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in pair_errors:
            writer.writerow({key: json.dumps(row.get(key), ensure_ascii=False) if isinstance(row.get(key), (dict, list)) else row.get(key) for key in fields})

    metric_rows = []
    for track, track_data in tracks.items():
        for task in ("classification", "nfr_presence_binary"):
            for split, result in track_data.get(task, {}).items():
                if result:
                    metric_rows.append((f"{track}:{task}", split, result))
    for split, result in pair_metrics.items():
        if result:
            metric_rows.append(("ustai_inter_story_conflicts:pairwise", split, result))
    with (OUTPUT / "metrics.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        fields = ["track", "split", "records", "accuracy", "macro_precision", "macro_recall", "macro_f1", "weighted_f1", "positive_precision", "positive_recall", "positive_f1", "false_positive_rate", "false_negative_rate", "ci_low", "ci_high"]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for name, split, result in metric_rows:
            positive = result["per_class"].get("positive", {})
            confusion = result["confusion_matrix"]["rows_true_columns_predicted"]
            neg = confusion.get("negative", {})
            pos = confusion.get("positive", {})
            ci = result.get("group_bootstrap_95_ci") or {}
            interval = ci.get("macro_f1_interval") or [None, None]
            writer.writerow({
                "track": name, "split": split, "records": result["record_count"], "accuracy": result["accuracy"],
                "macro_precision": result["macro_precision"], "macro_recall": result["macro_recall"], "macro_f1": result["macro_f1"], "weighted_f1": result["weighted_f1"],
                "positive_precision": positive.get("precision"), "positive_recall": positive.get("recall"), "positive_f1": positive.get("f1"),
                "false_positive_rate": neg.get("positive", 0) / result["per_class"].get("negative", {}).get("support", 1),
                "false_negative_rate": pos.get("negative", 0) / positive.get("support", 1), "ci_low": interval[0], "ci_high": interval[1],
            })

    with (OUTPUT / "failures.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["case_id", "track", "error_category"])
        writer.writeheader()
        writer.writerows(failures)

    report = {
        "evaluation_name": "BriefReady Phase 2 deterministic evaluation",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "splits_evaluated": sorted(splits, key=ALL_SPLITS.index),
        "held_out_previous_exposure": "Held-out aggregates and confusion matrices were reported in Phase 1. The set is not pristine; this Phase 2 run avoids reading individual held-out rows until after changes are frozen.",
        "provider_mode": "deterministic fallback only; dotenv disabled; Gemini key blanked before app imports",
        "external_model_calls": 0,
        "total_records": len(predictions),
        "successful_records": sum(row["success"] for row in predictions),
        "failed_records": len(failures),
        "elapsed_seconds": elapsed,
        "records_per_second": len(predictions) / elapsed if elapsed else None,
        "execution_mode_counts": dict(Counter(row["execution_mode"] or "failed_before_response" for row in predictions)),
        "tracks": tracks,
        "promise_source_class_distribution": promise_distribution,
        "inter_story_conflict_track": {
            **pair_stats,
            "evaluation_method": "Separate pairwise component emits explicit incompatibilities or reviewable privacy/data-use tensions, preserving both full story texts, exact story evidence spans, explanation, heuristic confidence and human-review status. This is not the production within-request contradiction detector.",
            "task_limit": "The source relation label can include broader or subjective tensions. Pairwise source-label F1 does not prove client-request contradiction accuracy.",
            "prediction_success_count": sum(row["success"] for row in pair_predictions),
            "prediction_failure_count": sum(not row["success"] for row in pair_predictions),
            "metrics_by_split": pair_metrics,
        },
        "workflow_regression": {
            "records": sum(row["evaluation_track"] == "full_briefready_workflow" for row in predictions),
            "successful": sum(row["success"] for row in predictions if row["evaluation_track"] == "full_briefready_workflow"),
            "annotations": "UNVERIFIED; execution observations only, no accuracy score",
        },
        "failures": failures,
        "errors_by_category": dict(Counter(row["error_category"] for row in error_rows)),
        "pair_errors_by_category": dict(Counter("processing_failure" if not row["success"] else ("false_positive" if row["prediction"] == "positive" else "false_negative") for row in pair_errors)),
        "metric_definitions": {
            "precision": "TP / (TP + FP)", "recall": "TP / (TP + FN)", "f1": "2 * precision * recall / (precision + recall)",
            "macro_f1": "Unweighted mean of the per-class F1 values", "weighted_f1": "Support-weighted mean of per-class F1 values",
            "false_positive_rate": "FP / (FP + TN)", "false_negative_rate": "FN / (FN + TP)",
            "confidence_interval": "Percentile 95% cluster bootstrap by PROMISE+ project or UStAI abstract; 1,000 replicates.",
        },
        "limitations": [
            "PROMISE+ remains binary F versus all other labels; no twelve-class mapping is claimed.",
            "An empty or only missing/unclear type output is unmapped; any response containing both functional and non-functional types is also unmapped.",
            "UStAI positive NFR labels include quality annotations that may be implied rather than explicitly stated; fallback output remains evidence-grounded.",
            "UStAI is LLM-generated user stories, not authentic client conversations.",
            "The UStAI pairwise relation task is distinct from within-request contradiction detection.",
            "Held-out data was previously inspected at aggregate level and is not a pristine first-use test.",
        ],
        "promise_binary_mapping": {
            "source_classes": PROMISE_SOURCE_TO_BINARY,
            "prediction_rule": "functional only -> positive; non-functional or another explicit requirement type with no functional type -> negative; mixed functional/non-functional or no substantive type -> unmapped",
        },
    }
    (OUTPUT / "evaluation.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"splits": report["splits_evaluated"], "records": report["total_records"], "successes": report["successful_records"], "failures": report["failed_records"], "elapsed_seconds": round(elapsed, 2), "output": str(OUTPUT)}, indent=2))
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--splits", nargs="+", choices=ALL_SPLITS, default=["development", "validation"])
    args = parser.parse_args()
    evaluate(set(args.splits))


if __name__ == "__main__":
    main()
