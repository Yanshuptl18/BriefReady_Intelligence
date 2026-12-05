import json

import pytest

from app.providers.base import ProviderRateLimited, ProviderTimeout, ProviderUnavailable
from app.providers.mock_provider import MockTextGenerator
from app.schemas.common import Domain
from app.schemas.execution import VerificationMode
from app.schemas.requirement import Requirement, RequirementStatus, VerificationOutcome
from app.services.evidence_verification_service import verify_requirements


def make_requirement(
    *,
    identifier="r1",
    title="Browse catalog",
    description="Customers can browse the full product catalog.",
    quote="Customers can browse products.",
    status=RequirementStatus.CONFIRMED,
):
    return Requirement(
        id=identifier,
        title=title,
        description=description,
        status=status,
        evidence_quote=quote,
        verification_outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
    )


def decision(
    *,
    identifier="r1",
    outcome="supported",
    quote="Customers can browse products.",
    confidence=0.91,
    review=False,
    explanation="The source directly states that customers can browse products.",
):
    return {
        "requirement_id": identifier,
        "verification_outcome": outcome,
        "verification_explanation": explanation,
        "supporting_quote": quote,
        "confidence": confidence,
        "needs_human_review": review,
    }


def run_semantic(requirement, model_decision):
    generator = MockTextGenerator({"decisions": [model_decision]})
    result = verify_requirements(
        original_text="Customers can browse products.",
        domain=Domain.WEB_DEVELOPMENT,
        requirements=[requirement],
        generator=generator,
    )
    return result, generator


def test_fully_supported_requirement_is_confirmed_with_source_quote():
    result, generator = run_semantic(make_requirement(), decision())
    verified = result.requirements[0]

    assert result.mode is VerificationMode.SEMANTIC
    assert verified.status is RequirementStatus.CONFIRMED
    assert verified.verification_outcome is VerificationOutcome.SUPPORTED
    assert verified.evidence_quote == "Customers can browse products."
    assert verified.confidence == 0.91
    assert verified.needs_human_review is False
    assert generator.calls == 1


def test_normalized_quote_is_replaced_with_original_source_slice_and_marked():
    source = "Customers can browse products."
    requirement = make_requirement(quote="customers  can browse products.")
    generator = MockTextGenerator(
        {"decisions": [decision(quote=source, explanation="The source directly states product browsing.")]}
    )
    result = verify_requirements(
        original_text=source,
        domain=Domain.WEB_DEVELOPMENT,
        requirements=[requirement],
        generator=generator,
    )

    verified = result.requirements[0]
    assert verified.evidence_quote == source
    assert verified.evidence_match_type.value == "normalized"
    assert verified.verification_outcome is VerificationOutcome.SUPPORTED


@pytest.mark.parametrize(
    "outcome,expected_status",
    [
        ("partially_supported", RequirementStatus.UNCLEAR),
        ("insufficient_evidence", RequirementStatus.UNCLEAR),
    ],
)
def test_partial_contradicted_and_insufficient_outcomes_require_review(outcome, expected_status):
    model_decision = decision(
        outcome=outcome,
        review=outcome != "supported",
        explanation="The source does not fully substantiate the requested scope.",
    )
    result, _ = run_semantic(make_requirement(), model_decision)
    verified = result.requirements[0]

    assert verified.status is expected_status
    assert verified.verification_outcome.value == outcome
    assert verified.needs_human_review is True


def test_explicit_source_conflict_is_reported_as_contradicted():
    source = "The app must not use GPS."
    requirement = make_requirement(
        title="GPS use",
        description="The app uses GPS.",
        quote=source,
    )
    generator = MockTextGenerator(
        {
            "decisions": [
                decision(
                    outcome="contradicted",
                    quote=source,
                    explanation="The source explicitly says the app must not use GPS.",
                    review=True,
                )
            ]
        }
    )
    result = verify_requirements(
        original_text=source,
        domain=Domain.MOBILE_APPLICATIONS,
        requirements=[requirement],
        generator=generator,
    )

    assert result.requirements[0].verification_outcome is VerificationOutcome.CONTRADICTED
    assert result.requirements[0].status is RequirementStatus.UNCLEAR
    assert result.requirements[0].needs_human_review is True


def test_unmatched_quote_blocks_high_confidence_supported_output_without_provider_call():
    requirement = make_requirement(quote="The shop includes a GPS map.")
    generator = MockTextGenerator({"decisions": [decision(confidence=1.0)]})
    result = verify_requirements(
        original_text="Customers can browse products.",
        domain=Domain.MOBILE_APPLICATIONS,
        requirements=[requirement],
        generator=generator,
    )
    verified = result.requirements[0]

    assert verified.evidence_quote is None
    assert verified.status is RequirementStatus.UNCLEAR
    assert verified.verification_outcome is VerificationOutcome.INSUFFICIENT_EVIDENCE
    assert verified.confidence is None
    assert verified.needs_human_review is True
    assert generator.calls == 0


def test_missing_quote_on_nonmissing_candidate_is_unclear_not_missing():
    requirement = make_requirement(quote=None, status=RequirementStatus.CONFIRMED)
    result = verify_requirements(
        original_text="Customers can browse products.",
        domain=Domain.WEB_DEVELOPMENT,
        requirements=[requirement],
    )

    verified = result.requirements[0]
    assert verified.status is RequirementStatus.UNCLEAR
    assert verified.evidence_match_type.value == "none"
    assert verified.verification_outcome is VerificationOutcome.INSUFFICIENT_EVIDENCE
    assert verified.needs_human_review is True


def test_unsupported_numeric_specificity_downgrades_semantic_support():
    source = "The website should load quickly."
    requirement = make_requirement(
        description="Every page must load within 1 second.",
        quote="The website should load quickly.",
    )
    generator = MockTextGenerator({"decisions": [decision(quote=source, confidence=0.99)]})
    result = verify_requirements(
        original_text=source,
        domain=Domain.WEB_DEVELOPMENT,
        requirements=[requirement],
        generator=generator,
    )

    verified = result.requirements[0]
    assert verified.status is RequirementStatus.UNCLEAR
    assert verified.verification_outcome is VerificationOutcome.PARTIALLY_SUPPORTED
    assert verified.needs_human_review is True
    assert "specific detail" in verified.verification_explanation


def test_mobile_app_does_not_acquire_unsupported_gps_claim():
    source = "Build a mobile app for customers."
    requirement = make_requirement(
        description="The mobile app will use GPS location services.",
        quote=source,
    )
    generator = MockTextGenerator({"decisions": [decision(quote=source, confidence=0.99)]})
    result = verify_requirements(
        original_text=source,
        domain=Domain.MOBILE_APPLICATIONS,
        requirements=[requirement],
        generator=generator,
    )

    assert result.requirements[0].verification_outcome is VerificationOutcome.PARTIALLY_SUPPORTED
    assert result.requirements[0].status is RequirementStatus.UNCLEAR


@pytest.mark.parametrize(
    "invalid_output",
    [
        "not json",
        '{"decisions": [{"requirement_id":"r1", "verification_outcome":"made_up"}]}',
        json.dumps({"decisions": [decision(identifier="unexpected-id")]}),
    ],
)
def test_invalid_json_enum_or_incomplete_semantic_response_uses_deterministic_review(invalid_output):
    generator = MockTextGenerator(invalid_output)
    result = verify_requirements(
        original_text="Customers can browse products.",
        domain=Domain.WEB_DEVELOPMENT,
        requirements=[make_requirement()],
        generator=generator,
    )
    verified = result.requirements[0]

    assert result.mode is VerificationMode.DETERMINISTIC
    assert result.failure_category == "semantic_verification_unavailable"
    assert verified.status is RequirementStatus.UNCLEAR
    assert verified.verification_outcome is VerificationOutcome.INSUFFICIENT_EVIDENCE
    assert verified.needs_human_review is True


@pytest.mark.parametrize(
    "error",
    [
        ProviderRateLimited("private quota detail"),
        ProviderTimeout("private timeout detail"),
        ProviderUnavailable("private network detail"),
    ],
)
def test_semantic_provider_failure_falls_back_to_deterministic_matching(error):
    class FailedGenerator:
        def generate_json(self, **_kwargs):
            raise error

    result = verify_requirements(
        original_text="Customers can browse products.",
        domain=Domain.WEB_DEVELOPMENT,
        requirements=[make_requirement()],
        generator=FailedGenerator(),
    )
    verified = result.requirements[0]

    assert result.mode is VerificationMode.DETERMINISTIC
    assert verified.verification_outcome is VerificationOutcome.INSUFFICIENT_EVIDENCE
    assert verified.status is RequirementStatus.UNCLEAR
    assert verified.needs_human_review is True
    assert "private" not in (verified.verification_explanation or "")


def test_exact_description_uses_deterministic_support_without_llm():
    source = "I need payment integration."
    integration = make_requirement(
        identifier="payment-integration", title="Payment integration", description=source,
        quote=source,
    )
    provider_missing = make_requirement(
        identifier="payment-provider", title="Payment provider", description="Payment provider",
        quote=None, status=RequirementStatus.MISSING,
    )
    generator = MockTextGenerator({})
    result = verify_requirements(
        original_text=source,
        domain=Domain.WEB_DEVELOPMENT,
        requirements=[integration, provider_missing],
        generator=generator,
    )

    feature, specification = result.requirements
    assert feature.status is RequirementStatus.CONFIRMED
    assert feature.verification_outcome is VerificationOutcome.SUPPORTED
    assert feature.needs_human_review is False
    assert specification.status is RequirementStatus.MISSING
    assert specification.verification_outcome is VerificationOutcome.INSUFFICIENT_EVIDENCE
    assert specification.evidence_quote is None
    assert generator.calls == 0


def test_ambiguous_exact_wording_stays_unclear_and_flagged():
    source = "The website should be ready soon."
    requirement = make_requirement(
        description=source,
        quote=source,
        status=RequirementStatus.UNCLEAR,
    )
    result = verify_requirements(
        original_text=source,
        domain=Domain.WEB_DEVELOPMENT,
        requirements=[requirement],
    )

    assert result.requirements[0].status is RequirementStatus.UNCLEAR
    assert result.requirements[0].verification_outcome is VerificationOutcome.PARTIALLY_SUPPORTED
    assert result.requirements[0].needs_human_review is True


def test_vague_performance_word_cannot_remain_confirmed_after_exact_match():
    source = "The website should be fast."
    requirement = make_requirement(
        title="Website performance",
        description=source,
        quote=source,
        status=RequirementStatus.CONFIRMED,
    )
    result = verify_requirements(
        original_text=source,
        domain=Domain.WEB_DEVELOPMENT,
        requirements=[requirement],
    )

    assert result.requirements[0].status is RequirementStatus.UNCLEAR
    assert result.requirements[0].verification_outcome is VerificationOutcome.PARTIALLY_SUPPORTED
    assert result.requirements[0].needs_human_review is True
