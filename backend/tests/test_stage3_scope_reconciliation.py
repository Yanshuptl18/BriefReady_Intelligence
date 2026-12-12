from types import SimpleNamespace

from app.providers.mock_provider import MockTextGenerator
from app.schemas.brief import ProjectBrief
from app.schemas.common import Domain
from app.schemas.deliverable import Deliverable
from app.schemas.execution import ExecutionMode
from app.schemas.question import ClarificationQuestion, QuestionPriority
from app.schemas.request import AnalysisRequest
from app.schemas.requirement import (
    EvidenceMatchType,
    Requirement,
    RequirementCategory,
    RequirementStatus,
    SourceSpan,
    VerificationOutcome,
)
from app.services import analysis_service
from app.services.domain_scope_service import refine_scope_outputs
from app.services.scope_output_service import ScopeOutputs, generate_scope_outputs


def _req(
    identifier: str,
    title: str,
    description: str,
    *,
    category: RequirementCategory = RequirementCategory.FUNCTIONAL,
    status: RequirementStatus = RequirementStatus.CONFIRMED,
    outcome: VerificationOutcome = VerificationOutcome.SUPPORTED,
    quote: str | None = None,
    spans: list[SourceSpan] | None = None,
    review: bool = False,
) -> Requirement:
    return Requirement(
        id=identifier,
        title=title,
        description=description,
        category=category,
        status=status,
        evidence_quote=quote,
        evidence_spans=spans or [],
        evidence_match_type=EvidenceMatchType.EXACT if quote else EvidenceMatchType.NONE,
        verification_outcome=outcome,
        verification_explanation="Grounded explanation.",
        needs_human_review=review,
    )


def test_ai_path_reconciles_duplicates_internal_ids_priorities_gaps_and_brief():
    requirements = [
        _req(
            "requirement-1",
            "Online payments",
            "Customers can pay online.",
            category=RequirementCategory.INTEGRATION,
            status=RequirementStatus.CONFIRMED,
            outcome=VerificationOutcome.SUPPORTED,
            quote="Customers can pay online.",
            spans=[SourceSpan(start=0, end=23, quote="Customers can pay online.", match_type=EvidenceMatchType.EXACT)],
        ),
        _req(
            "missing-1",
            "Missing information: Payment provider",
            "No payment provider specified.",
            category=RequirementCategory.MISSING_INFORMATION,
            status=RequirementStatus.MISSING,
            outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
            review=True,
        ),
        _req(
            "missing-2",
            "Missing information: Authentication method",
            "No login method specified.",
            category=RequirementCategory.MISSING_INFORMATION,
            status=RequirementStatus.MISSING,
            outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
            review=True,
        ),
    ]

    ai_scope = ScopeOutputs(
        questions=[
            ClarificationQuestion(
                id="q-ai-1",
                question="Which payment provider should handle online checkout (requirement-1)?",
                priority=QuestionPriority.MINOR,
                related_requirement_id="missing-1",
                reason="Needed before integrating requirement-1.",
                expected_clarification="Selected payment gateway for missing-1.",
            ),
            ClarificationQuestion(
                id="q-ai-dup",
                question="What payment gateway option do you prefer?",
                priority=QuestionPriority.MINOR,
                related_requirement_id="requirement-1",
                reason="Duplicate gateway question.",
                expected_clarification="Payment gateway.",
            ),
        ],
        deliverables=[
            Deliverable(
                id="del-1",
                title="Online payment workflow (requirement-1)",
                description="Build checkout flow under requirement-1.",
                related_requirement_ids=["requirement-1"],
            ),
        ],
        project_brief=ProjectBrief(
            project_overview="Storefront checkout (requirement-1).",
            open_questions="Stale brief question referencing requirement-1.",
        ),
        ai_draft_used=True,
        partial_fallback=True,
        fallback_details=["brief:objectives"],
    )

    before_req_snapshot = [item.model_dump() for item in requirements]
    reconciled = refine_scope_outputs(requirements, ai_scope)

    # Requirement statuses, verification outcomes, and source spans remain untouched.
    assert [item.model_dump() for item in requirements] == before_req_snapshot
    assert requirements[0].status is RequirementStatus.CONFIRMED

    # Internal IDs stripped across questions, deliverables, and brief.
    assert all("requirement-1" not in q.question and "missing-1" not in q.expected_clarification for q in reconciled.questions)
    assert "requirement-1" not in reconciled.deliverables[0].title
    assert "requirement-1" not in (reconciled.deliverables[0].description or "")
    assert "requirement-1" not in reconciled.project_brief.project_overview

    # Duplicate payment questions merged while preserving grounded AI wording, and missing auth gap added.
    payment_qs = [q for q in reconciled.questions if "payment" in q.question.casefold()]
    assert len(payment_qs) == 1
    assert payment_qs[0].question == "Which payment provider should handle online checkout?"
    assert payment_qs[0].priority is QuestionPriority.BLOCKING
    assert any("authentication" in q.question.casefold() and q.priority is QuestionPriority.BLOCKING for q in reconciled.questions)

    # Brief open_questions synchronized cleanly with final questions and warnings metadata preserved.
    for q in reconciled.questions:
        assert f"- [{q.priority.value.capitalize()}] {q.question}" in reconciled.project_brief.open_questions
    assert reconciled.ai_draft_used is True
    assert reconciled.partial_fallback is True
    assert reconciled.fallback_details == ["brief:objectives"]


def test_preserves_distinct_ai_questions_with_similar_prefixes():
    requirements = [
        _req(
            "r-search",
            "Product search latency",
            "Search should be fast.",
            category=RequirementCategory.NON_FUNCTIONAL,
            status=RequirementStatus.UNCLEAR,
            outcome=VerificationOutcome.PARTIALLY_SUPPORTED,
            quote="Search should be fast.",
            review=True,
        ),
        _req(
            "r-checkout",
            "Checkout design style",
            "Checkout should look modern.",
            category=RequirementCategory.NON_FUNCTIONAL,
            status=RequirementStatus.UNCLEAR,
            outcome=VerificationOutcome.PARTIALLY_SUPPORTED,
            quote="Checkout should look modern.",
            review=True,
        ),
    ]
    ai_scope = ScopeOutputs(
        questions=[
            ClarificationQuestion(
                id="q1",
                question="Could you clarify what expected response speed applies to product search?",
                priority=QuestionPriority.IMPORTANT,
                related_requirement_id="r-search",
                reason="Performance target missing.",
            ),
            ClarificationQuestion(
                id="q2",
                question="Could you clarify what expected visual branding applies to checkout screens?",
                priority=QuestionPriority.MINOR,
                related_requirement_id="r-checkout",
                reason="Design references missing.",
            ),
        ],
        deliverables=[],
        project_brief=ProjectBrief(),
        ai_draft_used=True,
    )

    reconciled = refine_scope_outputs(requirements, ai_scope)
    assert len(reconciled.questions) == 2
    assert any("product search" in q.question.casefold() for q in reconciled.questions)
    assert any("checkout screens" in q.question.casefold() for q in reconciled.questions)


def test_preserves_valid_ai_question_wording_in_full_scope_pipeline():
    source = "Members must log in before editing drafts. Search results should return fast."
    requirements = [
        _req("r-auth", "Member login", "Members must log in before editing drafts.", quote="Members must log in before editing drafts."),
        _req(
            "r-fast",
            "Fast search",
            "Search results should return fast.",
            category=RequirementCategory.NON_FUNCTIONAL,
            status=RequirementStatus.UNCLEAR,
            outcome=VerificationOutcome.PARTIALLY_SUPPORTED,
            quote="Search results should return fast.",
            review=True,
        ),
        _req(
            "missing-auth",
            "Missing information: Authentication method",
            "Authentication method not specified.",
            category=RequirementCategory.MISSING_INFORMATION,
            status=RequirementStatus.MISSING,
            outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
            review=True,
        ),
    ]
    draft = {
        "questions": [
            {
                "related_requirement_id": "missing-auth",
                "question": "What sign-in flow should members use to access drafts (missing-auth)?",
            },
            {
                "related_requirement_id": "r-fast",
                "question": "What response latency target is expected for search queries under r-fast?",
            },
        ],
        "deliverables": [],
        "project_brief": {
            **ProjectBrief().model_dump(),
            "project_overview": "Authenticated draft portal for members.",
            "project_overview_requirement_ids": ["r-auth"],
        },
    }
    raw_scope = generate_scope_outputs(
        original_text=source,
        requirements=requirements,
        generator=MockTextGenerator(draft),
    )
    reconciled = refine_scope_outputs(requirements, raw_scope)

    assert reconciled.ai_draft_used is True
    assert any(q.question == "What sign-in flow should members use to access drafts?" for q in reconciled.questions)
    assert any("What response latency target is expected for search queries" in q.question for q in reconciled.questions)
    assert not any("requirement-" in q.question or "missing-" in q.question for q in reconciled.questions)


def test_reconciliation_is_idempotent_across_ai_and_deterministic_paths(monkeypatch):
    requirements = [
        _req("requirement-1", "Online storefront", "Customers browse products.", quote="Customers browse products."),
        _req(
            "missing-1",
            "Missing information: Payment provider",
            "No payment provider selected.",
            category=RequirementCategory.MISSING_INFORMATION,
            status=RequirementStatus.MISSING,
            outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
            review=True,
        ),
    ]
    for is_ai in (True, False):
        scope = ScopeOutputs(
            questions=[
                ClarificationQuestion(
                    id="q-initial",
                    question="Which payment provider should we integrate for requirement-1?",
                    priority=QuestionPriority.MINOR,
                    related_requirement_id="missing-1",
                    reason="Blocks checkout.",
                )
            ],
            deliverables=[
                Deliverable(id="d1", title="Storefront catalog (requirement-1)", related_requirement_ids=["requirement-1"]),
            ],
            project_brief=ProjectBrief(project_overview="Build online storefront."),
            ai_draft_used=is_ai,
        )
        once = refine_scope_outputs(requirements, scope)
        twice = refine_scope_outputs(requirements, once)
        assert once == twice

    # Deterministic fallback path via analyze_request preserves confirmed feature alongside missing detail and invents nothing.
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
    response = analysis_service.analyze_request(
        AnalysisRequest(
            original_text="Customers can log in and browse products.",
            domain=Domain.WEB_DEVELOPMENT,
        )
    )
    assert response.execution_mode is ExecutionMode.FALLBACK
    assert any(r.status is RequirementStatus.CONFIRMED and "log in" in (r.evidence_quote or "").casefold() for r in response.requirements)
    assert not any("payment" in r.title.casefold() for r in response.requirements)
