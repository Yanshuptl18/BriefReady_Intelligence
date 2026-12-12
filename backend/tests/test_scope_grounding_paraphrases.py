from types import SimpleNamespace

import pytest

from app.providers.mock_provider import MockTextGenerator
from app.schemas.brief import ProjectBrief
from app.schemas.common import Domain
from app.schemas.execution import ExecutionMode
from app.schemas.request import AnalysisRequest
from app.schemas.requirement import Requirement, RequirementCategory, RequirementStatus, VerificationOutcome
from app.services import analysis_service
from app.services.scope_output_service import generate_scope_outputs


def _req(
    identifier: str,
    title: str,
    description: str,
    *,
    category: RequirementCategory = RequirementCategory.FUNCTIONAL,
    status: RequirementStatus = RequirementStatus.CONFIRMED,
    outcome: VerificationOutcome = VerificationOutcome.SUPPORTED,
    quote: str | None = None,
    review: bool = False,
) -> Requirement:
    return Requirement(
        id=identifier,
        title=title,
        description=description,
        category=category,
        status=status,
        evidence_quote=quote,
        verification_outcome=outcome,
        verification_explanation="Grounded in client source wording.",
        needs_human_review=review,
    )


def test_accepts_valid_synonym_paraphrase_order_tracking():
    source = "Customers should be able to see the status of their orders."
    requirements = [
        _req("r1", "Order status view", source, quote=source),
    ]
    draft = {
        "questions": [],
        "deliverables": [
            {
                "title": "Order-tracking interface",
                "description": "Provide customers with an order-tracking interface.",
                "related_requirement_ids": ["r1"],
                "evidence_quote": source,
            }
        ],
        "project_brief": {
            **ProjectBrief().model_dump(),
            "project_overview": "Provide customers with an order-tracking interface.",
            "objectives": "Enable customer order-tracking visibility.",
            "project_overview_requirement_ids": ["r1"],
            "objectives_requirement_ids": ["r1"],
        },
    }

    result = generate_scope_outputs(
        original_text=source,
        requirements=requirements,
        generator=MockTextGenerator(draft),
    )

    assert result.ai_draft_used is True
    assert result.partial_fallback is False
    assert result.fallback_category is None
    assert result.deliverables[0].title == "Order-tracking interface"
    assert result.project_brief.project_overview == "Provide customers with an order-tracking interface."


def test_accepts_grounded_requirement_and_question_with_different_wording():
    source = "Members must log in before editing their profile details. The mobile view should load fast."
    requirements = [
        _req("r-auth", "Member login", "Members must log in before editing profile details.", quote="Members must log in before editing their profile details."),
        _req(
            "r-speed",
            "Fast mobile loading",
            "Mobile view should load fast.",
            category=RequirementCategory.NON_FUNCTIONAL,
            status=RequirementStatus.UNCLEAR,
            outcome=VerificationOutcome.PARTIALLY_SUPPORTED,
            quote="The mobile view should load fast.",
            review=True,
        ),
    ]
    draft = {
        "questions": [
            {
                "related_requirement_id": "r-speed",
                "question": "What target response time is expected on smartphone screens?",
            }
        ],
        "deliverables": [
            {
                "title": "Authenticated profile management",
                "description": "Allow signed-in shoppers to edit profile details.",
                "related_requirement_ids": ["r-auth"],
            }
        ],
        "project_brief": {
            **ProjectBrief().model_dump(),
            "project_overview": "Build an authenticated member portal for editing profile details.",
            "objectives": "Allow signed-in members to manage their profile workflow.",
            "project_overview_requirement_ids": ["r-auth"],
            "objectives_requirement_ids": ["r-auth"],
        },
    }

    result = generate_scope_outputs(
        original_text=source,
        requirements=requirements,
        generator=MockTextGenerator(draft),
    )

    assert result.ai_draft_used is True
    assert result.fallback_category is None
    assert result.questions[0].question == "What target response time is expected on smartphone screens?"
    assert result.deliverables[0].title == "Authenticated profile management"


@pytest.mark.parametrize(
    "risky_title,risky_desc",
    [
        ("Stripe payment setup", "Integrate Stripe for online checkout."),
        ("Fixed-price checkout", "Deliver checkout module for USD 5,000."),
        ("June deadline milestone", "Launch online storefront by June 15, 2027."),
        ("React and PostgreSQL stack", "Build storefront using React and PostgreSQL."),
        ("Guaranteed SLA target", "Guarantee 99.9% uptime under 200ms latency."),
    ],
)
def test_rejects_high_risk_hallucinated_claims(risky_title, risky_desc):
    source = "Customers can browse products and pay online."
    requirements = [_req("r1", "Browse and pay", source, quote=source)]
    draft = {
        "questions": [],
        "deliverables": [
            {
                "title": risky_title,
                "description": risky_desc,
                "related_requirement_ids": ["r1"],
            }
        ],
        "project_brief": {
            **ProjectBrief().model_dump(),
            "project_overview": risky_desc,
            "objectives": risky_desc,
            "project_overview_requirement_ids": ["r1"],
            "objectives_requirement_ids": ["r1"],
        },
    }

    result = generate_scope_outputs(
        original_text=source,
        requirements=requirements,
        generator=MockTextGenerator(draft),
    )

    assert result.ai_draft_used is False
    assert result.fallback_category == "invalid_model_output"
    assert "stripe" not in result.deliverables[0].title.casefold()
    assert "5,000" not in result.project_brief.project_overview
    assert "react" not in result.project_brief.project_overview.casefold()
    assert "99.9%" not in result.project_brief.project_overview


def test_partial_fallback_replaces_only_ungrounded_item_and_preserves_valid_paraphrases():
    source = (
        "Customers should be able to see the status of their orders. "
        "Customers need online payments."
    )
    requirements = [
        _req("r-orders", "Order status", "Customers should be able to see the status of their orders.", quote="Customers should be able to see the status of their orders."),
        _req("r-pay", "Online payments", "Customers need online payments.", category=RequirementCategory.INTEGRATION, quote="Customers need online payments."),
    ]
    draft = {
        "questions": [],
        "deliverables": [
            {
                "title": "Order-tracking interface",
                "description": "Provide customers with an order-tracking interface.",
                "related_requirement_ids": ["r-orders"],
                "evidence_quote": "Customers should be able to see the status of their orders.",
            },
            {
                "title": "Stripe checkout integration",
                "description": "Configure Stripe billing for online payments.",
                "related_requirement_ids": ["r-pay"],
            },
        ],
        "project_brief": {
            **ProjectBrief().model_dump(),
            "project_overview": "Provide an online storefront with order-tracking visibility.",
            "objectives": "Guarantee 99.9% uptime and launch by August 1 for USD 8,000.",
            "project_overview_requirement_ids": ["r-orders"],
            "objectives_requirement_ids": ["r-orders"],
        },
    }

    result = generate_scope_outputs(
        original_text=source,
        requirements=requirements,
        generator=MockTextGenerator(draft),
    )

    assert result.ai_draft_used is True
    assert result.partial_fallback is True
    assert result.fallback_category == "partial_scope_fallback"
    assert any(d.title == "Order-tracking interface" for d in result.deliverables)
    assert all("stripe" not in d.title.casefold() for d in result.deliverables)
    assert result.project_brief.project_overview == "Provide an online storefront with order-tracking visibility."
    assert "99.9%" not in result.project_brief.objectives
    assert "8,000" not in result.project_brief.objectives


def test_invalid_json_or_fabricated_quote_triggers_atomic_fallback():
    source = "Customers can browse products."
    requirements = [_req("r1", "Browse products", source, quote=source)]

    malformed = generate_scope_outputs(
        original_text=source,
        requirements=requirements,
        generator=MockTextGenerator("{invalid-json"),
    )
    assert malformed.ai_draft_used is False
    assert malformed.fallback_category == "invalid_model_output"

    fabricated_quote = generate_scope_outputs(
        original_text=source,
        requirements=requirements,
        generator=MockTextGenerator(
            {
                "questions": [],
                "deliverables": [
                    {
                        "title": "Storefront browsing view",
                        "related_requirement_ids": ["r1"],
                        "evidence_quote": "Client confirmed mobile and desktop offline support.",
                    }
                ],
                "project_brief": {
                    **ProjectBrief().model_dump(),
                    "project_overview": "Storefront browsing experience.",
                    "project_overview_requirement_ids": ["r1"],
                },
            }
        ),
    )
    assert fabricated_quote.ai_draft_used is False
    assert fabricated_quote.fallback_category == "invalid_model_output"


def test_analysis_service_surfaces_partial_scope_fallback_warning_and_preserves_deterministic_fallback(monkeypatch):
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
    fallback_response = analysis_service.analyze_request(
        AnalysisRequest(
            original_text="Customers should be able to see the status of their orders. Payment provider is undecided.",
            domain=Domain.WEB_DEVELOPMENT,
        )
    )
    assert fallback_response.execution_mode is ExecutionMode.FALLBACK
    assert fallback_response.project_brief.budget == "To be confirmed."
    assert any("provider" in q.question.casefold() for q in fallback_response.clarification_questions)
