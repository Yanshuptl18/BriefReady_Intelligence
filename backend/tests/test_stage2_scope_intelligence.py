from types import SimpleNamespace

from app.providers.mock_provider import MockTextGenerator
from app.schemas.brief import ProjectBrief
from app.schemas.common import Domain
from app.schemas.question import QuestionPriority
from app.schemas.request import AnalysisRequest
from app.schemas.requirement import Requirement, RequirementCategory, RequirementStatus, VerificationOutcome
from app.services import analysis_service
from app.services.domain_scope_service import refine_scope_outputs, sanitize_user_text
from app.services.scope_output_service import generate_scope_outputs


def _force_fallback(monkeypatch):
    monkeypatch.setattr(
        analysis_service,
        "settings",
        SimpleNamespace(
            analysis_mode="fallback",
            llm_enabled=False,
            llm_provider="gemini",
            gemini_api_key="",
            gemini_model="",
            llm_fallback_to_mock=True,
            llm_timeout_seconds=1,
            llm_max_retries=0,
            llm_max_backoff_seconds=1,
            llm_max_input_chars=12_000,
            llm_max_output_tokens=512,
        ),
    )


def test_under_specified_login_and_payment_keep_feature_confirmed_and_flag_gaps(monkeypatch):
    _force_fallback(monkeypatch)
    source = (
        "Customers can log in and manage their orders. "
        "I need online payments for checkout. The website should be fast."
    )
    response = analysis_service.analyze_request(AnalysisRequest(original_text=source, domain=Domain.WEB_DEVELOPMENT))
    missing_titles = " ".join(
        item.title.casefold()
        for item in response.requirements
        if item.category is RequirementCategory.MISSING_INFORMATION
    )
    questions = " ".join(q.question.casefold() for q in response.clarification_questions)

    assert any(
        item.status is RequirementStatus.CONFIRMED and "log in" in (item.evidence_quote or "").casefold()
        for item in response.requirements
    )
    assert "authentication method" in missing_titles
    assert "payment provider" in missing_titles
    assert "authentication" in questions
    assert "payment provider" in questions
    assert any(
        item.category is RequirementCategory.NON_FUNCTIONAL and item.status is RequirementStatus.UNCLEAR
        for item in response.requirements
    )
    assert response.project_brief.budget == "To be confirmed."


def test_mobile_completeness_flags_only_mentioned_missing_details(monkeypatch):
    _force_fallback(monkeypatch)
    minimal_source = "Build an Android mobile app so drivers can view delivery routes."
    minimal = analysis_service.analyze_request(
        AnalysisRequest(original_text=minimal_source, domain=Domain.MOBILE_APPLICATIONS)
    )
    minimal_missing = " ".join(
        item.title.casefold()
        for item in minimal.requirements
        if item.category is RequirementCategory.MISSING_INFORMATION
    )
    assert "android or ios" not in minimal_missing
    assert "offline sync" not in minimal_missing
    assert "notification" not in minimal_missing

    rich_source = (
        "Build a mobile app that supports push notifications, offline sync, and camera uploads "
        "connected to our backend server."
    )
    rich = analysis_service.analyze_request(
        AnalysisRequest(original_text=rich_source, domain=Domain.MOBILE_APPLICATIONS)
    )
    rich_missing = " ".join(
        item.title.casefold()
        for item in rich.requirements
        if item.category is RequirementCategory.MISSING_INFORMATION
    )
    assert "android or ios" in rich_missing
    assert "notification triggers" in rich_missing
    assert "offline sync" in rich_missing
    assert "device permissions" in rich_missing
    assert "backend api" in rich_missing


def test_ai_data_science_completeness_detects_missing_dataset_target_and_metrics(monkeypatch):
    _force_fallback(monkeypatch)
    incomplete = analysis_service.analyze_request(
        AnalysisRequest(
            original_text="Build an AI system to predict things from customer records for production monitoring.",
            domain=Domain.AI_DATA_SCIENCE,
        )
    )
    missing_text = " ".join(
        item.title.casefold()
        for item in incomplete.requirements
        if item.category is RequirementCategory.MISSING_INFORMATION
    )
    assert "prediction target" in missing_text
    assert "evaluation criteria" in missing_text
    assert "privacy" in missing_text
    assert "monitoring plan" in missing_text

    specified = analysis_service.analyze_request(
        AnalysisRequest(
            original_text=(
                "Train a model from public dataset CSV provided by clinic to predict churn "
                "evaluated with precision and recall."
            ),
            domain=Domain.AI_DATA_SCIENCE,
        )
    )
    specified_missing = " ".join(
        item.title.casefold()
        for item in specified.requirements
        if item.category is RequirementCategory.MISSING_INFORMATION
    )
    assert "data source" not in specified_missing
    assert "evaluation criteria" not in specified_missing
    assert "prediction target" not in specified_missing


def test_questions_strip_internal_ids_deduplicate_and_maintain_end_to_end_traceability(monkeypatch):
    _force_fallback(monkeypatch)
    source = (
        "I need online payment integration, and I have not selected a payment provider. "
        "Customers can browse products. Budget is not finalized yet."
    )
    response = analysis_service.analyze_request(
        AnalysisRequest(original_text=source, domain=Domain.WEB_DEVELOPMENT)
    )
    req_ids = {item.id for item in response.requirements}
    q_texts = [q.question for q in response.clarification_questions]

    assert response.clarification_questions
    assert all(q.related_requirement_id in req_ids for q in response.clarification_questions)
    assert all("requirement-" not in q and "missing-" not in q for q in q_texts)
    assert sum("payment provider" in q.casefold() for q in q_texts) == 1
    assert any(q.priority is QuestionPriority.BLOCKING for q in response.clarification_questions)
    assert all(set(d.related_requirement_ids) <= req_ids for d in response.deliverables)
    for question in response.clarification_questions:
        assert question.question in response.project_brief.open_questions


def test_sanitize_user_text_and_ai_scope_fallback_do_not_mix_ungrounded_output():
    assert sanitize_user_text("Clarify auth (requirement-3) and provider missing-2.") == "Clarify auth and provider."

    requirements = [
        Requirement(
            id="requirement-1",
            title="Product browsing",
            description="Customers can browse products.",
            category=RequirementCategory.FUNCTIONAL,
            status=RequirementStatus.CONFIRMED,
            evidence_quote="Customers can browse products.",
            verification_outcome=VerificationOutcome.SUPPORTED,
            needs_human_review=False,
        ),
        Requirement(
            id="missing-1",
            title="Missing information: Authentication method",
            description="Authentication method was not specified.",
            category=RequirementCategory.MISSING_INFORMATION,
            status=RequirementStatus.MISSING,
            evidence_quote=None,
            verification_outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
            needs_human_review=True,
        ),
    ]
    bad_draft = {
        "questions": [{"related_requirement_id": "requirement-1", "question": "Which Stripe webhook URL for requirement-1?"}],
        "deliverables": [{"title": "Stripe billing module", "related_requirement_ids": ["requirement-1"], "evidence_quote": "invented"}],
        "project_brief": {**ProjectBrief().model_dump(), "project_overview": "Use AWS DynamoDB.", "project_overview_requirement_ids": ["requirement-1"]},
    }
    raw_scope = generate_scope_outputs(
        original_text="Customers can browse products.",
        requirements=requirements,
        generator=MockTextGenerator(bad_draft),
    )
    refined = refine_scope_outputs(requirements, raw_scope)

    assert refined.ai_draft_used is False
    assert refined.fallback_category == "invalid_model_output"
    assert all("stripe" not in q.question.casefold() for q in refined.questions)
    assert all("requirement-1" not in q.question.casefold() for q in refined.questions)
    assert "DynamoDB" not in refined.project_brief.project_overview
