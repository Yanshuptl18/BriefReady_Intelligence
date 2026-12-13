"""Run structural safety checks on the separate unverified synthetic workflows."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
os.environ["PYTHON_DOTENV_DISABLED"] = "1"
os.environ["ANALYSIS_MODE"] = "fallback"
os.environ["LLM_ENABLED"] = "0"
os.environ["LLM_PROVIDER"] = "none"
os.environ["GEMINI_API_KEY"] = ""
sys.path.insert(0, str(BACKEND))

from app.schemas.common import Domain
from app.schemas.request import AnalysisRequest
from app.services.analysis_service import analyze_request


DATA = ROOT / "benchmark" / "data" / "full_workflow"
SPLITS = ("development", "held_out")
CONDITIONAL = re.compile(r"\b(?:if\s+budget\s+permits|if\s+time\s+allows|if\s+possible|if\s+feasible|subject\s+to\s+approval|ideally|preferably)\b", re.I)
NEGATED_QUALITY = re.compile(
    r"\b(?:not|never|without|don't|do not|must not|should not|shall not|cannot|can't)\b"
    r"[^.!?\n]{0,85}\b(?:response time|latency|throughput|uptime|availability|encryption|"
    r"secure|privacy|authentication|authorization|reliability|reliable|resilience|accessible|"
    r"screen reader|scalable|performance|fast|quick|responsive|maintainable|compatible)\b", re.I
)


def read_cases(splits: set[str]) -> list[dict]:
    rows = []
    for split in SPLITS:
        if split not in splits:
            continue
        path = DATA / f"{split}.jsonl"
        with path.open("r", encoding="utf-8") as stream:
            for line in stream:
                if line.strip():
                    rows.append(json.loads(line))
    return rows


def evaluate(splits: set[str]) -> dict:
    cases = read_cases(splits)
    failures: Counter[str] = Counter()
    exact_quotes = 0
    nonempty_quotes = 0
    conditional_cases = 0
    conditional_reviewed = 0
    negated_cases = 0
    negated_reviewed = 0
    successful = 0

    for case in cases:
        source = case["original_text"]
        try:
            response = analyze_request(AnalysisRequest(original_text=source, domain=Domain(case["domain"])))
            successful += int(response.success and response.execution_mode.value == "fallback")
            if not response.success or response.execution_mode.value != "fallback":
                failures["fallback_mode_or_success"] += 1

            req_by_id = {item.id: item for item in response.requirements}
            for item in response.requirements:
                if item.evidence_quote:
                    nonempty_quotes += 1
                    exact_quotes += int(item.evidence_quote in source)
                    if item.evidence_quote not in source:
                        failures["requirement_quote_not_exact_substring"] += 1
                if item.status.value == "missing" and (item.evidence_quote is not None or item.verification_outcome.value != "insufficient_evidence"):
                    failures["missing_status_has_evidence_or_wrong_verification"] += 1
                if item.verification_outcome.value == "contradicted" and (item.status.value != "unclear" or not item.needs_human_review):
                    failures["contradiction_not_reviewable"] += 1

            for question in response.clarification_questions:
                if question.related_requirement_id and question.related_requirement_id not in req_by_id:
                    failures["question_has_unknown_requirement_reference"] += 1
            for item in response.deliverables:
                if not item.related_requirement_ids or any(ref not in req_by_id for ref in item.related_requirement_ids):
                    failures["deliverable_has_invalid_requirement_reference"] += 1
                if item.evidence_quote and item.evidence_quote not in source:
                    failures["deliverable_quote_not_exact_substring"] += 1

            if CONDITIONAL.search(source):
                conditional_cases += 1
                conditional_quotes = [item for item in response.requirements if item.evidence_quote and CONDITIONAL.search(item.evidence_quote)]
                conditional_reviewed += int(not conditional_quotes or all(item.status.value == "unclear" for item in conditional_quotes))
                if conditional_quotes and any(item.status.value != "unclear" for item in conditional_quotes):
                    failures["conditional_requirement_confirmed"] += 1
            if NEGATED_QUALITY.search(source):
                negated_cases += 1
                negated_quotes = [item for item in response.requirements if item.evidence_quote and NEGATED_QUALITY.search(item.evidence_quote)]
                negated_reviewed += int(not negated_quotes or all(item.status.value != "confirmed" for item in negated_quotes))
                if negated_quotes and any(item.status.value == "confirmed" for item in negated_quotes):
                    failures["negated_requirement_confirmed"] += 1

            brief_values = response.project_brief.model_dump()
            if not brief_values or any(not isinstance(value, str) for value in brief_values.values()):
                failures["invalid_brief_schema"] += 1
        except Exception as exc:
            failures[f"exception_{type(exc).__name__}"] += 1

    return {
        "evaluation": "synthetic workflow structural regression only",
        "splits": sorted(splits, key=SPLITS.index),
        "case_count": len(cases),
        "annotation_status": "UNVERIFIED",
        "semantic_accuracy_claimed": False,
        "successful_fallback_responses": successful,
        "requirement_evidence_quotes": {"exact_substrings": exact_quotes, "nonempty_quotes": nonempty_quotes, "grounding_rate": exact_quotes / nonempty_quotes if nonempty_quotes else None},
        "conditional_cases": {"total": conditional_cases, "reviewable_or_no_candidate": conditional_reviewed},
        "negated_cases": {"total": negated_cases, "not_confirmed_or_no_candidate": negated_reviewed},
        "failure_count": sum(failures.values()),
        "failures_by_invariant": dict(failures),
        "limitations": ["This suite checks output contracts and safety invariants, not semantic accuracy or label agreement.", "Synthetic annotations are unverified and are not included in PROMISE+ or UStAI metrics."],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--splits", nargs="+", choices=SPLITS, default=["development"])
    args = parser.parse_args()
    result = evaluate(set(args.splits))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
