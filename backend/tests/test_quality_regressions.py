import json
from types import SimpleNamespace
import pytest

from app.schemas.brief import ProjectBrief
from app.schemas.common import Domain
from app.schemas.deliverable import Deliverable
from app.schemas.question import QuestionPriority
from app.schemas.requirement import (
    EvidenceMatchType,
    Requirement,
    RequirementCategory,
    RequirementStatus,
    VerificationOutcome,
)
from app.schemas.extraction import ExtractionResult
from app.schemas.request import AnalysisRequest
from app.services.contradiction_service import detect_contradictions, reconcile_conflicts
from app.services.evidence_verification_service import verify_requirements
from app.services.extraction_service import _validate_evidence_presence, local_fallback_extract
from app.services.project_brief_service import build_project_brief
from app.services.question_generation_service import generate_questions
from app.services import analysis_service


SOURCE = "Customers can browse products. Customers can place orders."


@pytest.mark.parametrize("current,addition,expected", [
    (None, "Scope fallback used.", "Scope fallback used."),
    ("", "Scope fallback used.", "Scope fallback used."),
    ("Existing warning.", None, "Existing warning."),
    ("Existing warning.", " New warning.", "Existing warning. New warning."),
    ("Existing warning. Scope fallback used.", "Scope fallback used.", "Existing warning. Scope fallback used."),
    ("Existing warning.", "", "Existing warning."),
    (None, "  ", None),
])
def test_append_warning_handles_empty_values_and_deduplicates(current, addition, expected):
    assert analysis_service._append_warning(current, addition) == expected


def test_verification_summary_never_says_semantic_verification_was_and_was_not_applied():
    from app.services.evidence_verification_service import VerificationRun
    from app.schemas.execution import VerificationMode

    failed = VerificationRun([], VerificationMode.DETERMINISTIC, "semantic_verification_unavailable")
    bounded = VerificationRun([], VerificationMode.HYBRID, "input_limit")
    applied = VerificationRun([], VerificationMode.SEMANTIC)
    deterministic = VerificationRun([], VerificationMode.DETERMINISTIC)

    assert "did not complete" in analysis_service._verification_summary(failed)
    assert "applied to the bounded batch" in analysis_service._verification_summary(bounded)
    assert "Independent semantic verification was applied" in analysis_service._verification_summary(applied)
    assert "semantic verification was not applied" in analysis_service._verification_summary(deterministic)


def extraction_result():
    return ExtractionResult.model_validate({
        "objective": {"value": "Customers can browse products.", "evidence_quote": "Customers can browse products."},
        "requirements": [
            {"title": "Browse products", "details": "Customers can browse products.", "kind": "functional", "status": "confirmed", "evidence_quote": "Customers can browse products.", "ambiguity_reason": ""},
            {"title": "Place orders", "details": "Customers can place orders.", "kind": "functional", "status": "confirmed", "evidence_quote": "Customers can place orders.", "ambiguity_reason": ""},
            {"title": "Invented payment", "details": "Customers can pay by card.", "kind": "integration", "status": "confirmed", "evidence_quote": "The client confirmed card payments.", "ambiguity_reason": ""},
        ],
        "user_roles": [], "integrations": [], "technical_constraints": [], "platform_requirements": [],
        "timeline": [], "budget": [], "deliverables": [], "dependencies_assumptions": [],
        "unclear_statements": [], "missing_information": [],
    })


def test_item_level_evidence_keeps_valid_items_and_rejects_one_fabricated_quote():
    result = _validate_evidence_presence(extraction_result(), SOURCE)

    assert len(result.requirements) == 3
    assert result.requirements[0].evidence_quote == "Customers can browse products."
    assert result.requirements[1].evidence_quote == "Customers can place orders."
    assert result.requirements[2].evidence_quote is None
    assert result.requirements[2].status is RequirementStatus.UNCLEAR
    assert "human review" in result.requirements[2].ambiguity_reason


def test_whitespace_normalized_quote_returns_original_source_text():
    result = extraction_result()
    result.requirements[0].evidence_quote = "Customers  can browse\nproducts."

    cleaned = _validate_evidence_presence(result, SOURCE)

    assert cleaned.requirements[0].evidence_quote == "Customers can browse products."


def test_multiple_invalid_quotes_do_not_discard_independent_valid_requirement():
    result = extraction_result()
    result.requirements[1].evidence_quote = "The client wants a mobile app."
    result.objective.evidence_quote = "Invented objective"

    cleaned = _validate_evidence_presence(result, SOURCE)

    assert [item.evidence_quote is None for item in cleaned.requirements] == [False, True, True]
    assert cleaned.objective.value == ""


def test_fallback_deduplicates_repeated_sentences_and_keeps_distinct_features():
    text = (SOURCE + " ") * 200
    result = local_fallback_extract(AnalysisRequest(original_text=text, domain=Domain.WEB_DEVELOPMENT))

    assert len(result.requirements) == 2
    assert {item.evidence_quote for item in result.requirements} == {
        "Customers can browse products.", "Customers can place orders."
    }


def test_fallback_merges_near_duplicate_phrasing_without_merging_distinct_actions():
    text = "Customers can browse products. Customers may browse products. Customers can place orders."
    result = local_fallback_extract(AnalysisRequest(original_text=text, domain=Domain.WEB_DEVELOPMENT))
    assert len(result.requirements) == 2
    assert any("place orders" in item.details for item in result.requirements)


def test_fallback_bounds_output_at_the_documented_maximum_input_size():
    text = ("Customers can browse products. " * 600)[:20_000]
    result = local_fallback_extract(AnalysisRequest(original_text=text, domain=Domain.WEB_DEVELOPMENT))
    assert len(result.requirements) == 1
    assert len(result.requirements[0].evidence_quote) <= 1_000


def test_fallback_preserves_long_source_quotes_and_does_not_cut_words():
    long_sentence = ("Customers can browse products " * 550).strip() + "."
    result = local_fallback_extract(AnalysisRequest(original_text=long_sentence, domain=Domain.WEB_DEVELOPMENT))
    assert result.requirements
    assert result.requirements[0].evidence_quote == long_sentence
    assert len(result.requirements[0].evidence_quote) > 15_000


def test_fallback_ignores_incomplete_conjunction_fragment_without_losing_source_quote():
    source = "Customers can browse products, and pr."
    result = local_fallback_extract(AnalysisRequest(original_text=source, domain=Domain.WEB_DEVELOPMENT))
    assert len(result.requirements) == 1
    assert result.requirements[0].evidence_quote == "Customers can browse products"
    assert "and pr" not in result.requirements[0].details


def test_fallback_deduplicates_near_identical_long_repeated_requirements():
    source = (("Customers can browse products and customers may browse products. ") * 240)[:19_500]
    result = local_fallback_extract(AnalysisRequest(original_text=source, domain=Domain.WEB_DEVELOPMENT))
    assert len(result.requirements) == 1


def test_undecided_budget_is_not_confirmed_and_is_reported_missing():
    result = local_fallback_extract(AnalysisRequest(
        original_text="My budget is not finalized yet.", domain=Domain.WEB_DEVELOPMENT
    ))

    assert not any(item.kind == "budget" and item.status is RequirementStatus.CONFIRMED for item in result.requirements)
    assert "Budget range" in result.missing_information


def test_budget_amount_marked_unfinalized_is_not_confirmed_after_orchestration(monkeypatch):
    monkeypatch.setattr(analysis_service, "settings", SimpleNamespace(
        analysis_mode="fallback", llm_enabled=False, llm_provider="gemini", gemini_api_key="",
        gemini_model="", llm_fallback_to_mock=True, llm_timeout_seconds=1,
        llm_max_retries=0, llm_max_backoff_seconds=1, llm_max_input_chars=12_000,
        llm_max_output_tokens=512,
    ))
    response = analysis_service.analyze_request(AnalysisRequest(
        original_text="My budget is $10,000 but it is not finalized yet.", domain=Domain.WEB_DEVELOPMENT
    ))
    budgets = [item for item in response.requirements if item.category is RequirementCategory.BUDGET]
    missing = [item for item in response.requirements if item.category is RequirementCategory.MISSING_INFORMATION and "budget" in item.title.lower()]
    assert budgets and all(item.status is RequirementStatus.UNCLEAR for item in budgets)
    assert missing


def test_complete_clothing_store_request_runs_in_local_mode_without_duplicate_scope(monkeypatch):
    monkeypatch.setattr(analysis_service, "settings", SimpleNamespace(
        analysis_mode="fallback", llm_enabled=False, llm_provider="gemini", gemini_api_key="",
        gemini_model="", llm_fallback_to_mock=True, llm_timeout_seconds=1,
        llm_max_retries=0, llm_max_backoff_seconds=1, llm_max_input_chars=12_000,
        llm_max_output_tokens=512,
    ))
    text = (
        "Hi, I need a web application for my small online clothing business. Customers should be able to create accounts, "
        "browse products, add items to a cart, and place orders. I also need payment integration. "
        "The website should work well on mobile devices. I want an admin dashboard where I can manage products and orders. "
        "I would like it completed within two months. My budget is not finalized yet."
    )
    response = analysis_service.analyze_request(AnalysisRequest(original_text=text, domain=Domain.WEB_DEVELOPMENT))
    all_brief = "\n".join(response.project_brief.model_dump().values())
    titles = [item.title.casefold() for item in response.requirements]
    question_text = " ".join(item.question.casefold() for item in response.clarification_questions)

    assert response.execution_mode.value == "fallback"
    assert "stripe" not in all_brief.casefold()
    assert "not finalized" in text.lower()
    assert "payment provider" in question_text
    assert "budget" in question_text
    assert any(item.category is RequirementCategory.TIMELINE and "two months" in item.evidence_quote.lower() for item in response.requirements)
    assert len([title for title in titles if "browse products" in title]) == 1
    assert "requirement-" not in all_brief
    assert "confirmed / supported" not in all_brief
    assert not any(item.category is RequirementCategory.BUDGET and item.status is RequirementStatus.CONFIRMED for item in response.requirements)


def test_public_vs_members_only_conflict_preserves_both_quotes_and_blocking_question():
    text = "The website must be completely public, but only approved members can access any page."
    conflicts = detect_contradictions(text)

    assert len(conflicts) == 2
    assert all(item.verification_outcome is VerificationOutcome.CONTRADICTED for item in conflicts)
    assert all(item.status is RequirementStatus.UNCLEAR and item.needs_human_review for item in conflicts)
    assert [item.evidence_quote for item in conflicts] == [
        "The website must be completely public", "only approved members can access any page"
    ]
    checked = verify_requirements(original_text=text, domain=Domain.WEB_DEVELOPMENT, requirements=conflicts)
    assert all(item.verification_outcome is VerificationOutcome.CONTRADICTED for item in checked.requirements)
    questions = generate_questions(text, checked.requirements)
    assert len(questions) == 1
    assert questions[0].priority is QuestionPriority.BLOCKING
    assert "publicly accessible" in questions[0].question


def test_conflict_reconciliation_never_leaves_an_existing_candidate_confirmed():
    text = "The website must be completely public, but only approved members can access any page."
    existing = [Requirement(
        id=f"req-{index}", title=quote, description=quote,
        category=RequirementCategory.CONSTRAINT, status=RequirementStatus.CONFIRMED,
        evidence_quote=quote, verification_outcome=VerificationOutcome.SUPPORTED,
        needs_human_review=False,
    ) for index, quote in enumerate([
        "The website must be completely public", "only approved members can access any page"
    ])]
    reconciled = reconcile_conflicts(existing, detect_contradictions(text))

    assert len(reconciled) == 2
    assert all(item.status is RequirementStatus.UNCLEAR for item in reconciled)
    assert all(item.verification_outcome is VerificationOutcome.CONTRADICTED for item in reconciled)


def test_unrelated_features_are_not_marked_as_contradictory():
    text = "Customers can browse products, and administrators can manage orders."
    assert detect_contradictions(text) == []


def test_explicit_contradictory_statements_across_sentences_keep_both_quotes():
    text = "The website is public to everyone. Only approved members can access the website."
    conflicts = detect_contradictions(text)
    assert len(conflicts) == 2
    assert conflicts[0].evidence_quote == "The website is public to everyone"
    assert conflicts[1].evidence_quote == "Only approved members can access the website"


def test_different_explicit_completion_dates_are_blocking_conflict():
    text = "The project deadline is June 1, 2027, but the project must be completed by June 15, 2027."
    conflicts = detect_contradictions(text)
    assert len(conflicts) == 2
    assert all(item.category is RequirementCategory.TIMELINE for item in conflicts)
    questions = generate_questions(text, conflicts)
    assert len(questions) == 1
    assert questions[0].priority is QuestionPriority.BLOCKING


def test_conflicting_payment_methods_are_detected_and_unrelated_methods_are_not():
    conflicting = detect_contradictions("The shop accepts cash only, but cash must not be accepted.")
    compatible = detect_contradictions("The shop accepts cash and card payments.")
    assert len(conflicting) == 2
    assert compatible == []


def test_brief_is_client_facing_and_does_not_repeat_internal_trace_data():
    source = "Customers can browse products. Customers can place orders."
    items = [Requirement(
        id=f"requirement-{index}", title=title, description=description,
        category=RequirementCategory.FUNCTIONAL, status=RequirementStatus.CONFIRMED,
        evidence_quote=description, evidence_match_type=EvidenceMatchType.EXACT,
        verification_outcome=VerificationOutcome.SUPPORTED, needs_human_review=False,
    ) for index, (title, description) in enumerate([
        ("Browse", "Customers can browse products."), ("Order", "Customers can place orders.")
    ], 1)]
    questions = []
    brief = build_project_brief(source, items, [Deliverable(id="one", title="Online store"), Deliverable(id="two", title="Online store")], questions)
    body = "\n".join(brief.model_dump().values())

    assert brief.objectives == "To be confirmed."
    assert brief.functional_requirements.count("Customers can browse products.") == 1
    assert "requirement-1" not in body
    assert "Confirmed / supported" not in body
    assert "Source:" not in body
    assert brief.deliverables.count("Online store") == 1


def test_public_without_login_vs_approved_members_comma_and_clause_is_blocking_conflict():
    text = (
        "We need an online clinic appointment portal. "
        "Every page must be public to visitors without login, and only approved members can access pages."
    )
    conflicts = detect_contradictions(text)

    assert len(conflicts) == 2
    assert [item.evidence_quote for item in conflicts] == [
        "Every page must be public to visitors without login",
        "only approved members can access pages",
    ]
    assert all(item.verification_outcome is VerificationOutcome.CONTRADICTED for item in conflicts)
    questions = generate_questions(text, conflicts)
    assert len(questions) == 1
    assert questions[0].priority is QuestionPriority.BLOCKING
    assert "publicly accessible" in questions[0].question


def test_reconcile_conflicts_marks_short_extracted_access_quotes_contradicted():
    text = (
        "Every page must be public to visitors without login, and only approved members can access pages."
    )
    existing = [
        Requirement(
            id="requirement-3",
            title="Public Page Access",
            description="Every page must be public.",
            category=RequirementCategory.CONSTRAINT,
            status=RequirementStatus.CONFIRMED,
            evidence_quote="public to visitors",
            verification_outcome=VerificationOutcome.SUPPORTED,
            needs_human_review=False,
        ),
        Requirement(
            id="requirement-4",
            title="Approved Member Page Access",
            description="Only approved members can access pages.",
            category=RequirementCategory.CONSTRAINT,
            status=RequirementStatus.CONFIRMED,
            evidence_quote="approved members",
            verification_outcome=VerificationOutcome.SUPPORTED,
            needs_human_review=False,
        ),
    ]
    reconciled = reconcile_conflicts(existing, detect_contradictions(text))

    assert len(reconciled) == 2
    assert all(item.status is RequirementStatus.UNCLEAR for item in reconciled)
    assert all(item.verification_outcome is VerificationOutcome.CONTRADICTED for item in reconciled)
    questions = generate_questions(text, reconciled)
    assert len(questions) == 1
    assert questions[0].priority is QuestionPriority.BLOCKING
