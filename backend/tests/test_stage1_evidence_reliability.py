from types import SimpleNamespace

import pytest

from app.providers.mock_provider import MockTextGenerator
from app.schemas.common import Domain
from app.schemas.request import AnalysisRequest
from app.schemas.requirement import EvidenceMatchType, Requirement, RequirementCategory, RequirementStatus, VerificationOutcome
from app.services import analysis_service
from app.services.evidence_matcher import match_evidence_spans
from app.services.evidence_verification_service import verify_requirements
from app.services.extraction_service import local_fallback_extract
from app.services.requirement_conflict_service import reconcile_requirement_conflicts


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


def test_atomic_compound_clauses_preserve_exact_source_offsets():
    source = (
        "Customers can browse products, and admins can manage inventory; "
        "warehouse staff should export stock reports, while auditors view read-only logs."
    )
    extracted = local_fallback_extract(AnalysisRequest(original_text=source, domain=Domain.WEB_DEVELOPMENT))
    quotes = [item.evidence_quote for item in extracted.requirements if item.evidence_quote]

    assert any("browse products" in quote for quote in quotes)
    assert any("admins can manage inventory" in quote for quote in quotes)
    assert any("export stock reports" in quote for quote in quotes)
    assert any("auditors view read-only logs" in quote for quote in quotes)
    for quote in quotes:
        spans = match_evidence_spans(source, quote)
        assert spans
        for span in spans:
            assert source[span.start : span.end] == span.quote


@pytest.mark.parametrize(
    "source",
    [
        "Users can export invoices only if approved by an admin.",
        "Guests can view previews unless the workspace is private.",
        "Support all modern browsers except Internet Explorer.",
        "Auto-save drafts provided that the session stays active.",
    ],
)
def test_restrictive_conditions_and_exclusions_are_never_split_from_governed_clause(source, monkeypatch):
    _force_fallback(monkeypatch)
    response = analysis_service.analyze_request(AnalysisRequest(original_text=source, domain=Domain.WEB_DEVELOPMENT))
    req = next(item for item in response.requirements if item.evidence_quote)

    assert req.evidence_quote == source
    assert len(req.evidence_spans) == 1
    assert source[req.evidence_spans[0].start : req.evidence_spans[0].end] == source
    assert req.needs_human_review is True


def test_double_negation_is_never_auto_confirmed(monkeypatch):
    _force_fallback(monkeypatch)
    source = "It is not uncommon for payments to retry offline; records cannot be saved without audit logs."
    response = analysis_service.analyze_request(AnalysisRequest(original_text=source, domain=Domain.WEB_DEVELOPMENT))
    flagged = [item for item in response.requirements if item.evidence_quote]

    assert flagged
    assert all(item.status is not RequirementStatus.CONFIRMED for item in flagged)
    assert all(item.verification_outcome is VerificationOutcome.PARTIALLY_SUPPORTED for item in flagged)
    assert all(item.needs_human_review is True for item in flagged)


def test_semantic_verifier_downgrades_dropped_condition_and_dropped_negation():
    source = "Customers can export orders only if approved by an admin. Do not store raw card numbers."
    cond_req = Requirement(
        id="r1",
        title="Order export",
        description="Customers can export orders anytime.",
        status=RequirementStatus.CONFIRMED,
        evidence_quote="Customers can export orders only if approved by an admin.",
        verification_outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
    )
    neg_req = Requirement(
        id="r2",
        title="Store card numbers",
        description="The system should store raw card numbers.",
        status=RequirementStatus.CONFIRMED,
        evidence_quote="Do not store raw card numbers.",
        verification_outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
    )
    generator = MockTextGenerator(
        {
            "decisions": [
                {
                    "requirement_id": "r1",
                    "verification_outcome": "supported",
                    "verification_explanation": "Customers can export orders.",
                    "supporting_quote": "Customers can export orders only if approved by an admin.",
                    "confidence": 0.9,
                    "needs_human_review": False,
                },
                {
                    "requirement_id": "r2",
                    "verification_outcome": "supported",
                    "verification_explanation": "Stores card numbers.",
                    "supporting_quote": "Do not store raw card numbers.",
                    "confidence": 0.9,
                    "needs_human_review": False,
                },
            ]
        }
    )

    result = verify_requirements(
        original_text=source,
        domain=Domain.WEB_DEVELOPMENT,
        requirements=[cond_req, neg_req],
        generator=generator,
    )
    first, second = result.requirements

    assert first.verification_outcome is VerificationOutcome.PARTIALLY_SUPPORTED
    assert first.status is RequirementStatus.UNCLEAR
    assert first.needs_human_review is True
    assert second.verification_outcome is VerificationOutcome.CONTRADICTED
    assert second.status is RequirementStatus.UNCLEAR
    assert second.needs_human_review is True


def test_multiple_source_spans_are_preserved_with_exact_offsets():
    source = (
        "Customers can log in with email. Inventory updates are nightly. "
        "Orders require a confirmation receipt."
    )
    spans = match_evidence_spans(
        source,
        "Customers can log in with email. ... Orders require a confirmation receipt.",
    )
    assert len(spans) == 2
    assert source[spans[0].start : spans[0].end] == "Customers can log in with email."
    assert source[spans[1].start : spans[1].end] == "Orders require a confirmation receipt."

    req = Requirement(
        id="r-multi",
        title="Login and receipt flow",
        description="Customers log in with email and receive confirmation receipts.",
        status=RequirementStatus.CONFIRMED,
        evidence_quote="Customers can log in with email.",
        verification_outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
    )
    generator = MockTextGenerator(
        {
            "decisions": [
                {
                    "requirement_id": "r-multi",
                    "verification_outcome": "supported",
                    "verification_explanation": "Both login and confirmation receipt statements appear in source.",
                    "supporting_quote": "Customers can log in with email.",
                    "supporting_quotes": [
                        "Customers can log in with email.",
                        "Orders require a confirmation receipt.",
                    ],
                    "confidence": 0.88,
                    "needs_human_review": False,
                }
            ]
        }
    )
    verified = verify_requirements(
        original_text=source,
        domain=Domain.WEB_DEVELOPMENT,
        requirements=[req],
        generator=generator,
    ).requirements[0]

    assert len(verified.evidence_spans) == 2
    assert all(source[span.start : span.end] == span.quote for span in verified.evidence_spans)
    assert verified.evidence_match_type is EvidenceMatchType.EXACT


def test_pairwise_conflicts_catch_access_offline_exclusion_and_skip_complementary_stories(monkeypatch):
    _force_fallback(monkeypatch)
    source = (
        "The site must be completely public without logging in. "
        "Only approved members can access any page. "
        "The app must run offline-only without network access. "
        "It requires continuous cloud sync. "
        "Customers can browse the catalog. "
        "Administrators can manage product inventory."
    )
    response = analysis_service.analyze_request(AnalysisRequest(original_text=source, domain=Domain.WEB_DEVELOPMENT))
    contradicted = [item for item in response.requirements if item.verification_outcome is VerificationOutcome.CONTRADICTED]
    browse = next(item for item in response.requirements if "browse the catalog" in (item.evidence_quote or ""))
    admin = next(item for item in response.requirements if "manage product inventory" in (item.evidence_quote or ""))

    assert len(contradicted) >= 2
    assert all(len(item.evidence_spans) >= 2 for item in contradicted if item.evidence_spans)
    assert browse.verification_outcome is VerificationOutcome.SUPPORTED
    assert admin.verification_outcome is VerificationOutcome.SUPPORTED


def test_reconcile_requirement_conflicts_flags_inclusion_vs_exclusion_across_requirements():
    source = "Use Redis for session caching. Do not use Redis in deployment."
    reqs = [
        Requirement(
            id="r1",
            title="Use Redis",
            description="Use Redis for session caching.",
            category=RequirementCategory.CONSTRAINT,
            status=RequirementStatus.CONFIRMED,
            evidence_quote="Use Redis for session caching.",
            verification_outcome=VerificationOutcome.SUPPORTED,
        ),
        Requirement(
            id="r2",
            title="Exclude Redis",
            description="Do not use Redis in deployment.",
            category=RequirementCategory.CONSTRAINT,
            status=RequirementStatus.UNCLEAR,
            evidence_quote="Do not use Redis in deployment.",
            verification_outcome=VerificationOutcome.PARTIALLY_SUPPORTED,
        ),
    ]
    reconciled = reconcile_requirement_conflicts(reqs, source)
    assert all(item.verification_outcome is VerificationOutcome.CONTRADICTED for item in reconciled)
    assert all(len(item.evidence_spans) == 2 for item in reconciled)
    assert all(item.needs_human_review is True for item in reconciled)


def test_invalid_or_missing_source_offsets_produce_unmatched_and_empty_spans():
    source = "Customers can view open orders."
    assert match_evidence_spans(source, "Customers can delete all invoices.") == []
    req = Requirement(
        id="r1",
        title="Delete invoices",
        description="Customers can delete all invoices.",
        status=RequirementStatus.CONFIRMED,
        evidence_quote="Customers can delete all invoices.",
        verification_outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
    )
    result = verify_requirements(original_text=source, domain=Domain.WEB_DEVELOPMENT, requirements=[req]).requirements[0]
    assert result.evidence_match_type is EvidenceMatchType.UNMATCHED
    assert result.evidence_spans == []
    assert result.status is RequirementStatus.UNCLEAR
