import json

import pytest

from app.providers.base import ProviderRateLimited
from app.providers.mock_provider import MockTextGenerator
from app.schemas.brief import ProjectBrief
from app.schemas.common import Domain
from app.schemas.execution import ExecutionMode
from app.schemas.question import QuestionPriority
from app.schemas.requirement import (
    Requirement,
    RequirementCategory,
    RequirementStatus,
    VerificationOutcome,
)
from app.schemas.request import AnalysisRequest
from app.schemas.response import AnalysisResponse
from app.services import analysis_service
from app.services.deliverable_generation_service import generate_deliverables
from app.services.project_brief_service import build_project_brief
from app.services.question_generation_service import generate_questions
from app.services.scope_output_service import generate_scope_outputs
from app.services.scope_generation_service import generate_scope_draft


def req(
    identifier,
    title,
    description,
    *,
    category=RequirementCategory.FUNCTIONAL,
    status=RequirementStatus.CONFIRMED,
    outcome=VerificationOutcome.SUPPORTED,
    quote=None,
    review=False,
):
    return Requirement(
        id=identifier,
        title=title,
        description=description,
        category=category,
        status=status,
        evidence_quote=quote,
        verification_outcome=outcome,
        verification_explanation="Verified from the source request.",
        needs_human_review=review,
    )


def sample_requirements():
    return [
        req(
            "payment",
            "Payment integration",
            "The project needs payment integration.",
            category=RequirementCategory.INTEGRATION,
            quote="I need payment integration, but I have not selected a payment provider.",
        ),
        req(
            "provider",
            "Missing information: Payment provider",
            "The payment provider was not selected.",
            category=RequirementCategory.MISSING_INFORMATION,
            status=RequirementStatus.MISSING,
        ),
        req(
            "deadline",
            "Target deadline",
            "The target deadline is missing.",
            category=RequirementCategory.TIMELINE,
            status=RequirementStatus.MISSING,
        ),
        req(
            "catalog",
            "Product browsing",
            "Customers should be able to browse products.",
            quote="Customers should be able to browse products.",
        ),
        req(
            "mobile",
            "Mobile experience",
            "The website should work well on mobile.",
            category=RequirementCategory.NON_FUNCTIONAL,
            status=RequirementStatus.UNCLEAR,
            outcome=VerificationOutcome.PARTIALLY_SUPPORTED,
            quote="The website should work well on mobile.",
            review=True,
        ),
    ]


def test_missing_provider_and_unclear_deadline_generate_relevant_questions():
    source = "I need payment integration, but I have not selected a payment provider. The site should be ready soon."
    requirements = sample_requirements()
    requirements[2] = req(
        "deadline", "Delivery timeframe", "The deadline is unclear.",
        category=RequirementCategory.TIMELINE,
        status=RequirementStatus.UNCLEAR,
        outcome=VerificationOutcome.PARTIALLY_SUPPORTED,
        quote="The site should be ready soon.", review=True,
    )
    questions = generate_questions(source, requirements)
    by_id = {item.related_requirement_id: item for item in questions}

    assert "provider" in by_id
    assert "provider" in by_id["provider"].question.lower()
    assert by_id["provider"].priority is QuestionPriority.BLOCKING
    assert "deadline" in by_id
    assert "launch date" in by_id["deadline"].question.lower()
    assert by_id["deadline"].priority is QuestionPriority.IMPORTANT


def test_supported_requirement_generates_no_question_and_references_are_valid():
    requirements = sample_requirements()
    questions = generate_questions("browse products", requirements)
    assert all(question.related_requirement_id in {item.id for item in requirements} for question in questions)
    assert "catalog" not in {question.related_requirement_id for question in questions}
    assert all(question.priority in set(QuestionPriority) for question in questions)


def test_conflicting_requirement_is_flagged_and_duplicates_are_removed():
    requirement = req(
        "conflict", "Offline support", "Offline support is contradictory.",
        category=RequirementCategory.CONSTRAINT,
        status=RequirementStatus.UNCLEAR,
        outcome=VerificationOutcome.CONTRADICTED,
        quote="The app must not work offline.", review=True,
    )
    questions = generate_questions("The app must not work offline.", [requirement, requirement])
    assert len(questions) == 1
    assert "conflicting direction" in questions[0].question
    assert "conflicts" in questions[0].reason
    assert questions[0].needs_human_review is True


def test_missing_provider_deliverable_does_not_invent_a_vendor():
    items = generate_deliverables(sample_requirements())
    provider = next(item for item in items if "provider" in item.title.lower())
    assert provider.title == "Confirm Payment provider"
    assert "stripe" not in provider.title.lower()
    assert provider.needs_confirmation is True
    assert provider.completed is False
    assert provider.related_requirement_ids == ["provider"]


def test_confirmed_and_unclear_requirements_become_traceable_incomplete_deliverables():
    requirements = sample_requirements()
    items = generate_deliverables(requirements)
    catalog = next(item for item in items if "product browsing" in item.title.lower())
    mobile = next(item for item in items if item.related_requirement_ids == ["mobile"])
    assert catalog.needs_confirmation is False
    assert catalog.completed is False
    assert catalog.evidence_quote == requirements[3].evidence_quote
    assert catalog.source_status is RequirementStatus.CONFIRMED
    assert mobile.needs_confirmation is True
    assert mobile.needs_human_review is True
    assert all(set(item.related_requirement_ids) <= {r.id for r in requirements} for item in items)


def test_irrelevant_missing_feature_is_excluded_from_deliverables():
    gps = req(
        "gps", "GPS", "The project has no GPS requirement.",
        category=RequirementCategory.MISSING_INFORMATION,
        status=RequirementStatus.MISSING,
    )
    assert all("gps" not in item.title.lower() for item in generate_deliverables([gps]))


def test_brief_preserves_statuses_quotes_scope_boundaries_and_missing_values():
    requirements = sample_requirements()
    source = (
        "I need payment integration, but I have not selected a payment provider. "
        "Customers should be able to browse products. The website should work well on mobile."
    )
    questions = generate_questions(source, requirements)
    deliverables = generate_deliverables(requirements)
    brief = build_project_brief(source, requirements, deliverables, questions)

    assert "FR-01" in brief.functional_requirements
    assert "Confirmed / supported" not in brief.functional_requirements
    assert "Source:" not in brief.functional_requirements
    assert "To be confirmed" in brief.timeline
    assert brief.budget == "To be confirmed."
    assert "No client-approved assumptions" in brief.assumptions
    assert "payment provider" in brief.open_questions.lower()
    assert "GPS" not in brief.technical_considerations


def test_brief_excludes_only_explicitly_contradicted_items_from_agreed_scope():
    source = "The app must not use GPS."
    excluded = req(
        "gps", "GPS feature", "The app uses GPS.",
        category=RequirementCategory.PLATFORM,
        status=RequirementStatus.UNCLEAR,
        outcome=VerificationOutcome.CONTRADICTED,
        quote=source,
        review=True,
    )
    brief = build_project_brief(source, [excluded], [], [])
    assert "Confirmed / supported" not in brief.functional_requirements
    assert "Explicit exclusions" in brief.functional_requirements
    assert "GPS feature is excluded" in brief.functional_requirements


def test_scope_generation_uses_one_batched_call_and_only_verified_context():
    requirements = [req(
        "catalog", "Product browsing", "Customers can browse products.",
        quote="Customers can browse products.",
    )]
    generated = {
        "questions": [],
        "deliverables": [{
            "title": "Product browsing",
            "description": "Customers can browse products.",
            "related_requirement_ids": ["catalog"],
            "evidence_quote": "Customers can browse products.",
        }],
        "project_brief": {
            **ProjectBrief().model_dump(),
            "project_overview": "Customers can browse products.",
            "objectives": "Customers can browse products.",
            "project_overview_requirement_ids": ["catalog"],
            "objectives_requirement_ids": ["catalog"],
        },
    }
    generator = MockTextGenerator(generated)
    result = generate_scope_outputs(
        original_text="Customers can browse products.",
        requirements=requirements,
        generator=generator,
    )
    assert result.ai_draft_used is True
    assert generator.calls == 1
    assert "Customers can browse products." in result.project_brief.project_overview
    assert result.deliverables[0].completed is False
    assert "verified_requirements" in generator.last_request["user_message"]


@pytest.mark.parametrize("invalid", ["not json", json.dumps({}), json.dumps({"questions": [], "deliverables": [], "project_brief": {"budget": "10k"}})])
def test_invalid_ai_scope_output_uses_grounded_fallback(invalid):
    result = generate_scope_outputs(
        original_text="Customers can browse products.",
        requirements=sample_requirements(),
        generator=MockTextGenerator(invalid),
    )
    assert result.ai_draft_used is False
    assert result.fallback_category == "invalid_model_output"
    assert all(item.completed is False for item in result.deliverables)
    assert result.project_brief.budget == "To be confirmed."


def test_quota_failure_uses_deterministic_scope_without_leaking_provider_message():
    class LimitedGenerator:
        def generate_json(self, **_kwargs):
            raise ProviderRateLimited("SECRET_API_KEY_private quota")

    result = generate_scope_outputs(
        original_text="I need payment integration.",
        requirements=sample_requirements(),
        generator=LimitedGenerator(),
    )
    assert result.ai_draft_used is False
    assert result.fallback_category == "rate_limited"
    assert all("SECRET_API_KEY" not in question.question for question in result.questions)


def test_ai_draft_with_invalid_references_and_unsupported_terms_is_ignored():
    source = "Customers can browse products."
    requirements = [req("catalog", "Product browsing", source, quote=source)]
    draft = {
        "questions": [{"related_requirement_id": "not-real", "question": "Which payment provider do you want?"}],
        "deliverables": [{"title": "GPS tracking platform", "related_requirement_ids": ["catalog"], "evidence_quote": "invented quote"}],
        "project_brief": {
            **ProjectBrief().model_dump(),
            "project_overview": "Use Stripe GPS to browse products.",
            "project_overview_requirement_ids": ["not-real"],
        },
    }
    result = generate_scope_outputs(
        original_text=source,
        requirements=requirements,
        generator=MockTextGenerator(draft),
    )
    assert result.ai_draft_used is False
    assert result.questions == []
    assert result.deliverables[0].title == "Product browsing"
    assert "Stripe" not in result.project_brief.project_overview


@pytest.mark.parametrize("field", ["question", "deliverable", "brief"])
def test_unknown_scope_reference_activates_deterministic_fallback(field):
    source = "Customers can browse products."
    requirements = [req("catalog", "Product browsing", source, quote=source)]
    draft = {
        "questions": [],
        "deliverables": [{"title": "Product browsing", "description": source, "related_requirement_ids": ["catalog"]}],
        "project_brief": {
            **ProjectBrief().model_dump(),
            "project_overview": source,
            "objectives": source,
            "project_overview_requirement_ids": ["catalog"],
            "objectives_requirement_ids": ["catalog"],
        },
    }
    if field == "question":
        draft["questions"] = [{"related_requirement_id": "unknown", "question": "Which products should customers browse?"}]
    elif field == "deliverable":
        draft["deliverables"][0]["related_requirement_ids"] = ["unknown"]
    else:
        draft["project_brief"]["objectives_requirement_ids"] = ["unknown"]

    result = generate_scope_outputs(original_text=source, requirements=requirements, generator=MockTextGenerator(draft))
    assert result.ai_draft_used is False
    assert result.fallback_category == "invalid_model_output"
    assert result.deliverables[0].completed is False


def test_grounded_multi_requirement_deliverable_is_preserved_and_incomplete():
    requirements = [
        req("browse", "Product browsing", "Customers can browse products.", quote="Customers can browse products."),
        req("orders", "Order placement", "Customers can place orders.", quote="Customers can place orders."),
    ]
    draft = {
        "questions": [],
        "deliverables": [{
            "title": "Product browsing and order placement",
            "description": "Customers can browse products and place orders.",
            "related_requirement_ids": ["browse", "orders"],
        }],
        "project_brief": {
            **ProjectBrief().model_dump(),
            "project_overview": "Customers can browse products.",
            "objectives": "Customers can place orders.",
            "project_overview_requirement_ids": ["browse"],
            "objectives_requirement_ids": ["orders"],
        },
    }
    result = generate_scope_outputs(
        original_text="Customers can browse products. Customers can place orders.", requirements=requirements,
        generator=MockTextGenerator(draft),
    )
    assert result.fallback_category is None
    assert result.deliverables[0].related_requirement_ids == ["browse", "orders"]
    assert result.deliverables[0].completed is False


def test_execution_mode_enum_remains_backward_compatible():
    assert ExecutionMode.FALLBACK.value == "fallback"


def test_fallback_analysis_integrates_questions_checklist_and_schema_valid_brief(monkeypatch):
    monkeypatch.setattr(
        analysis_service,
        "settings",
        type("Settings", (), {
            "analysis_mode": "fallback",
            "llm_enabled": False,
            "llm_provider": "gemini",
            "gemini_api_key": "",
            "gemini_model": "",
            "llm_fallback_to_mock": True,
            "llm_max_input_chars": 12_000,
            "llm_max_output_tokens": 1_536,
            "llm_timeout_seconds": 20,
            "llm_max_retries": 0,
            "llm_max_backoff_seconds": 0,
        })(),
    )
    source = "I need payment integration, but I have not selected a payment provider. Customers can browse products."
    response = analysis_service.analyze_request(
        AnalysisRequest(original_text=source, domain=Domain.WEB_DEVELOPMENT)
    )
    parsed = AnalysisResponse.model_validate(response.model_dump())

    assert parsed.execution_mode is ExecutionMode.FALLBACK
    assert parsed.demo_mode is False
    assert any("provider" in q.question.lower() for q in parsed.clarification_questions)
    assert any(item.needs_confirmation and "provider" in item.title.lower() for item in parsed.deliverables)
    assert parsed.project_brief.budget == "To be confirmed."
    assert parsed.project_brief.open_questions != "To be confirmed."


def test_project_brief_surfaces_conflicts_unclear_nfr_and_blocking_risks():
    from app.schemas.question import ClarificationQuestion, QuestionPriority
    from app.services.project_brief_service import build_project_brief

    requirements = [
        req(
            "fr-public",
            "Public website access",
            "Every page must stay openly accessible to visitors.",
            status=RequirementStatus.UNCLEAR,
            outcome=VerificationOutcome.CONTRADICTED,
            quote="Every page must stay openly accessible to visitors.",
        ),
        req(
            "nfr-fast",
            "Fast loading speed",
            "Site should load fast under traffic.",
            category=RequirementCategory.NON_FUNCTIONAL,
            status=RequirementStatus.UNCLEAR,
            outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
            quote="should load fast",
        ),
        req(
            "dep-crm",
            "External CRM API dependency",
            "Requires client-provided CRM credentials before launch.",
            category=RequirementCategory.DEPENDENCY_ASSUMPTION,
            status=RequirementStatus.CONFIRMED,
            outcome=VerificationOutcome.SUPPORTED,
            quote="integrate with our CRM",
        ),
    ]
    questions = [
        ClarificationQuestion(
            id="q-access",
            question="Should pages be completely public or restricted to approved members?",
            priority=QuestionPriority.BLOCKING,
            related_requirement_id="fr-public",
        )
    ]

    brief = build_project_brief(
        "Anyone can view every page without logging in. Only approved members can log in. Site should load fast and integrate with our CRM.",
        requirements,
        [],
        questions,
    )

    assert "Conflicts to resolve" in brief.functional_requirements
    assert "Unclear quality expectations (To be confirmed)" in brief.non_functional_requirements
    assert "Requires client-provided CRM credentials before launch." in brief.technical_considerations
    assert "Blocking decision: Should pages be completely public or restricted to approved members?" in brief.technical_considerations


def test_scope_generation_accepts_grounded_inflections_and_strips_internal_ids():
    requirements = [
        req(
            "requirement-1",
            "Project Objective: Online clinic appointment portal",
            "Build an online clinic appointment portal.",
            category=RequirementCategory.PROJECT_OBJECTIVE,
            quote="Build an online clinic appointment portal.",
        ),
        req(
            "requirement-2",
            "User Role: visitors",
            "Visitors without login",
            category=RequirementCategory.USER_ROLE,
            quote="visitors without login",
        ),
        req(
            "requirement-3",
            "Fast loading speed",
            "Application should load fast.",
            category=RequirementCategory.NON_FUNCTIONAL,
            status=RequirementStatus.UNCLEAR,
            outcome=VerificationOutcome.PARTIALLY_SUPPORTED,
            quote="should load fast",
            review=True,
        ),
        req(
            "requirement-4",
            "Online payments",
            "Support online payments.",
            category=RequirementCategory.INTEGRATION,
            quote="support online payments",
        ),
        req(
            "requirement-5",
            "Missing information: Payment provider",
            "Specific payment provider selection is missing.",
            category=RequirementCategory.MISSING_INFORMATION,
            status=RequirementStatus.MISSING,
            outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
            review=True,
        ),
    ]
    draft = {
        "questions": [
            {
                "related_requirement_id": "requirement-3",
                "question": "Can you specify what load time target is expected for fast loading under requirement-3?",
            },
            {
                "related_requirement_id": "requirement-5",
                "question": "Which payment provider should be used for online payments (requirement-5)?",
            },
        ],
        "deliverables": [
            {
                "title": "Visitor access setup",
                "description": "Configure visitors access confirmation.",
                "related_requirement_ids": ["requirement-2"],
                "evidence_quote": "visitors without login",
            },
            {
                "title": "Online payments module confirmation",
                "description": "Support online payments pending confirmation.",
                "related_requirement_ids": ["requirement-4"],
                "evidence_quote": "Support online payments.",
            },
        ],
        "project_brief": {
            **ProjectBrief().model_dump(),
            "project_overview": "Build an online clinic appointment portal supporting online payments.",
            "objectives": "Build an online clinic appointment portal.",
            "project_overview_requirement_ids": ["requirement-1", "requirement-4"],
            "objectives_requirement_ids": ["requirement-1"],
        },
    }

    result = generate_scope_outputs(
        original_text="Build an online clinic appointment portal. Visitors without login, application should load fast, and support online payments.",
        requirements=requirements,
        generator=MockTextGenerator(draft),
    )

    assert result.fallback_category is None
    assert result.ai_draft_used is True
    question_texts = [q.question for q in result.questions]
    assert all("requirement-3" not in text and "requirement-5" not in text for text in question_texts)
    assert any(text.endswith("for fast loading?") for text in question_texts)
    assert any(text.endswith("online payments?") for text in question_texts)
    assert {q.related_requirement_id for q in result.questions} == {"requirement-3", "requirement-5"}
    assert any("Online payments module confirmation" in item.title for item in result.deliverables)


def test_scope_generation_rollback_is_atomic_on_validation_failure():
    requirements = [
        req(
            "requirement-3",
            "Fast loading speed",
            "Application should load fast.",
            category=RequirementCategory.NON_FUNCTIONAL,
            status=RequirementStatus.UNCLEAR,
            outcome=VerificationOutcome.PARTIALLY_SUPPORTED,
            quote="should load fast",
            review=True,
        ),
        req(
            "requirement-4",
            "Online payments",
            "Support online payments.",
            category=RequirementCategory.FUNCTIONAL,
            quote="Support online payments.",
        ),
    ]
    draft = {
        "questions": [
            {
                "related_requirement_id": "requirement-3",
                "question": "Can you specify what load time target is expected for fast loading under requirement-3?",
            }
        ],
        "deliverables": [
            {
                "title": "Stripe GPS tracker",
                "description": "Add Stripe GPS tracking.",
                "related_requirement_ids": ["requirement-4"],
                "evidence_quote": "invented quote",
            }
        ],
        "project_brief": {
            **ProjectBrief().model_dump(),
            "project_overview": "Support online payments.",
            "project_overview_requirement_ids": ["requirement-4"],
        },
    }

    source = "Application should load fast. Support online payments."
    expected_questions = generate_questions(source, requirements)
    result = generate_scope_outputs(
        original_text=source,
        requirements=requirements,
        generator=MockTextGenerator(draft),
    )

    assert result.ai_draft_used is False
    assert result.fallback_category == "invalid_model_output"
    assert result.questions == expected_questions
    assert all("requirement-3" not in q.question for q in result.questions)


def test_project_brief_maps_confirmed_user_roles_beyond_fixed_list():
    requirements = [
        req(
            "role-1",
            "User Role: visitors",
            "Visitors can browse public clinic information.",
            category=RequirementCategory.USER_ROLE,
            quote="public to visitors without login",
        ),
        req(
            "role-2",
            "User Role: approved members",
            "approved members",
            category=RequirementCategory.USER_ROLE,
            quote="only approved members can access pages",
        ),
    ]
    brief = build_project_brief(
        "Every page must be public to visitors without login, and only approved members can access pages.",
        requirements,
        [],
        [],
    )

    assert brief.user_roles_responsibilities != "To be confirmed."
    assert "Visitors can browse public clinic information" in brief.user_roles_responsibilities
    assert "Approved members" in brief.user_roles_responsibilities

