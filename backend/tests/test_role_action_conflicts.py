"""Focused regression tests for role-based permission and action contradiction detection."""

from types import SimpleNamespace

from app.schemas.common import Domain
from app.schemas.question import QuestionPriority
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
from app.services.contradiction_service import detect_contradictions
from app.services.pairwise_conflict_service import (
    detect_pairwise_conflicts,
    detect_role_permission_conflict,
)
from app.services.requirement_conflict_service import reconcile_requirement_conflicts


def _offline_settings(monkeypatch):
    monkeypatch.setattr(
        analysis_service,
        "settings",
        SimpleNamespace(
            analysis_mode="fallback",
            llm_enabled=False,
            llm_provider="none",
            gemini_api_key="",
            gemini_model="",
            llm_fallback_to_mock=True,
            llm_timeout_seconds=1,
            llm_max_retries=0,
            llm_max_backoff_seconds=1,
            llm_max_input_chars=12_000,
            llm_max_output_tokens=1_536,
        ),
    )


def _req(
    req_id: str,
    title: str,
    description: str,
    original_text: str,
) -> Requirement:
    start = original_text.index(description)
    end = start + len(description)
    return Requirement(
        id=req_id,
        title=title,
        description=description,
        category=RequirementCategory.FUNCTIONAL,
        status=RequirementStatus.CONFIRMED,
        evidence_quote=description,
        evidence_spans=[
            SourceSpan(
                start=start,
                end=end,
                quote=description,
                match_type=EvidenceMatchType.EXACT,
            )
        ],
        evidence_match_type=EvidenceMatchType.EXACT,
        verification_outcome=VerificationOutcome.SUPPORTED,
        verification_explanation="Exact quote match confirmed.",
        needs_human_review=False,
    )


def test_exclusive_admin_vs_regular_user_export_reports_detected():
    left = "Only administrators can export reports."
    right = "Regular users must be able to export their own reports."
    original_text = f"{left} {right}"

    candidates = detect_pairwise_conflicts(left, right)
    assert len(candidates) == 1
    assert candidates[0].category == "role_permission_conflict"
    assert candidates[0].needs_human_review is True
    assert "may be compatible" not in candidates[0].explanation.lower()

    reqs = [
        _req("req-1", left, left, original_text),
        _req("req-2", right, right, original_text),
    ]
    reconciled = reconcile_requirement_conflicts(reqs, original_text)

    assert len(reconciled) == 2
    for req in reconciled:
        assert req.verification_outcome is VerificationOutcome.CONTRADICTED
        assert req.status is RequirementStatus.UNCLEAR
        assert req.needs_human_review is True
        assert req.description in (left, right)
        assert req.evidence_quote in (left, right)
        assert [(s.quote, s.start, s.end) for s in req.evidence_spans] == [
            (left, 0, len(left)),
            (right, len(left) + 1, len(original_text)),
        ]


def test_same_role_denied_vs_granted_delete_invoices_detected():
    left = "Customers cannot delete invoices."
    right = "Customers must be able to delete invoices."
    original_text = f"{left} {right}"

    candidates = detect_pairwise_conflicts(left, right)
    assert len(candidates) == 1
    assert candidates[0].category == "role_permission_conflict"

    reconciled = reconcile_requirement_conflicts(
        [
            _req("req-1", left, left, original_text),
            _req("req-2", right, right, original_text),
        ],
        original_text,
    )
    assert all(req.verification_outcome is VerificationOutcome.CONTRADICTED for req in reconciled)
    assert all(req.status is RequirementStatus.UNCLEAR for req in reconciled)
    assert all(req.needs_human_review is True for req in reconciled)


def test_exclusive_restriction_phrases_and_prohibitions_detected():
    cases = [
        (
            "Report exports are restricted to administrators.",
            "Managers are allowed to export reports.",
        ),
        (
            "Report exports are limited to administrators.",
            "Employees may export reports.",
        ),
        (
            "Only managers can approve expenses.",
            "Regular users should be able to approve expenses.",
        ),
        (
            "Guests are prohibited from deleting documents.",
            "Guests are allowed to delete documents.",
        ),
        (
            "Employees are not allowed to download records.",
            "Employees can download records.",
        ),
    ]
    for left, right in cases:
        candidate = detect_role_permission_conflict(left, right)
        assert candidate is not None, f"Expected role-permission conflict for: {left!r} vs {right!r}"
        assert candidate.category == "role_permission_conflict"


def test_different_actions_on_same_resource_do_not_conflict():
    left = "Only administrators can export reports."
    right = "Regular users can view reports."

    assert detect_pairwise_conflicts(left, right) == []


def test_different_resources_with_same_action_do_not_conflict():
    left = "Only administrators can export reports."
    right = "Regular users can export invoices."

    assert detect_pairwise_conflicts(left, right) == []


def test_scoped_exception_all_vs_assigned_flagged_as_partial_review_not_contradiction():
    left = "Only administrators can export all reports."
    right = "Regular users can export reports assigned to them."
    original_text = f"{left} {right}"

    candidates = detect_pairwise_conflicts(left, right)
    assert len(candidates) == 1
    assert candidates[0].category == "role_permission_scope"
    assert "may be compatible" in candidates[0].explanation.lower()

    reconciled = reconcile_requirement_conflicts(
        [
            _req("req-1", left, left, original_text),
            _req("req-2", right, right, original_text),
        ],
        original_text,
    )
    assert all(req.verification_outcome is VerificationOutcome.PARTIALLY_SUPPORTED for req in reconciled)
    assert all(req.status is RequirementStatus.UNCLEAR for req in reconciled)
    assert all(req.needs_human_review is True for req in reconciled)


def test_conditional_permission_flagged_conservatively_for_review():
    left = "Only administrators can export reports."
    right = "Regular users can export reports only if approved by an administrator."
    original_text = f"{left} {right}"

    candidates = detect_pairwise_conflicts(left, right)
    assert len(candidates) == 1
    assert candidates[0].category == "role_permission_scope"
    assert "may be compatible" in candidates[0].explanation.lower()

    reconciled = reconcile_requirement_conflicts(
        [
            _req("req-1", left, left, original_text),
            _req("req-2", right, right, original_text),
        ],
        original_text,
    )
    assert all(req.verification_outcome is VerificationOutcome.PARTIALLY_SUPPORTED for req in reconciled)
    assert all(req.needs_human_review is True for req in reconciled)


def test_different_roles_with_complementary_or_unrelated_permissions_do_not_conflict():
    complementary_pairs = [
        (
            "Customers can browse public products.",
            "Administrators can manage product inventory.",
        ),
        (
            "Guests cannot delete invoices.",
            "Administrators can delete invoices.",
        ),
        (
            "Managers can approve invoices.",
            "Moderators can view dashboards.",
        ),
    ]
    for left, right in complementary_pairs:
        assert detect_pairwise_conflicts(left, right) == []


def test_single_sentence_contrast_clause_and_passive_restriction_detected():
    text = (
        "Exporting reports is restricted to administrators, "
        "whereas regular users can export reports."
    )
    contradictions = detect_contradictions(text)

    assert len(contradictions) == 2
    assert {req.evidence_quote for req in contradictions} == {
        "Exporting reports is restricted to administrators",
        "regular users can export reports",
    }
    reconciled = reconcile_requirement_conflicts(contradictions, text)
    for req in reconciled:
        assert req.verification_outcome is VerificationOutcome.CONTRADICTED
        assert req.status is RequirementStatus.UNCLEAR
        assert req.needs_human_review is True
        assert len(req.evidence_spans) == 2
        for span in req.evidence_spans:
            assert text[span.start:span.end] == span.quote


def test_exact_evidence_quotes_and_offsets_preserved_across_merged_spans():
    left = "Users must not delete records."
    right = "Users can delete records."
    prefix = "Client notes: "
    original_text = f"{prefix}{left} Also note that {right}"

    reconciled = reconcile_requirement_conflicts(
        [
            _req("req-a", left, left, original_text),
            _req("req-b", right, right, original_text),
        ],
        original_text,
    )

    assert len(reconciled) == 2
    for req in reconciled:
        assert req.id in {"req-a", "req-b"}
        assert len(req.evidence_spans) == 2
        for span in req.evidence_spans:
            assert original_text[span.start:span.end] == span.quote


def test_end_to_end_admin_vs_regular_user_produces_single_clear_conflict_question(monkeypatch):
    _offline_settings(monkeypatch)
    text = (
        "Only administrators can export reports. "
        "Regular users must be able to export their own reports."
    )
    response = analysis_service.analyze_request(
        AnalysisRequest(original_text=text, domain=Domain.WEB_DEVELOPMENT)
    )

    contradicted = [
        req
        for req in response.requirements
        if req.verification_outcome is VerificationOutcome.CONTRADICTED
    ]
    assert len(contradicted) >= 2
    assert {req.description for req in contradicted} >= {
        "Only administrators can export reports.",
        "Regular users must be able to export their own reports.",
    }
    for req in contradicted:
        assert len(req.evidence_spans) == 2
        for span in req.evidence_spans:
            assert text[span.start:span.end] == span.quote

    blocking_export_questions = [
        q
        for q in response.clarification_questions
        if q.priority is QuestionPriority.BLOCKING
        and "export" in q.question.lower()
        and "report" in q.question.lower()
    ]
    assert len(blocking_export_questions) == 1
    assert "req-" not in blocking_export_questions[0].question.lower()
    expected_lines = "\n".join(
        f"- [{q.priority.value.capitalize()}] {q.question}"
        for q in response.clarification_questions
    )
    assert response.project_brief.open_questions == expected_lines


def test_distinct_role_action_conflicts_stay_separate_without_duplicates(monkeypatch):
    _offline_settings(monkeypatch)
    text = (
        "Only administrators can export reports. "
        "Regular users must be able to export their own reports. "
        "Customers cannot delete invoices. "
        "Customers must be able to delete invoices."
    )
    response = analysis_service.analyze_request(
        AnalysisRequest(original_text=text, domain=Domain.WEB_DEVELOPMENT)
    )

    blocking = [
        q
        for q in response.clarification_questions
        if q.priority is QuestionPriority.BLOCKING
    ]
    export_qs = [
        q for q in blocking if "export" in q.question.lower() and "report" in q.question.lower()
    ]
    delete_qs = [
        q for q in blocking if "delete" in q.question.lower() and "invoice" in q.question.lower()
    ]

    assert len(export_qs) == 1
    assert len(delete_qs) == 1
    expected_lines = "\n".join(
        f"- [{q.priority.value.capitalize()}] {q.question}"
        for q in response.clarification_questions
    )
    assert response.project_brief.open_questions == expected_lines


def test_end_to_end_scoped_exception_stays_partial_and_uncontradicted(monkeypatch):
    _offline_settings(monkeypatch)
    text = (
        "Only administrators can export all reports. "
        "Regular users can export reports assigned to them."
    )
    response = analysis_service.analyze_request(
        AnalysisRequest(original_text=text, domain=Domain.WEB_DEVELOPMENT)
    )

    assert not any(
        req.verification_outcome is VerificationOutcome.CONTRADICTED
        for req in response.requirements
    )
    partial_reqs = [
        req
        for req in response.requirements
        if req.verification_outcome is VerificationOutcome.PARTIALLY_SUPPORTED
    ]
    assert len(partial_reqs) >= 2
    assert all(req.needs_human_review is True for req in partial_reqs)
    assert len(response.clarification_questions) >= 1
    assert "may be compatible" in " ".join(req.verification_explanation.lower() for req in partial_reqs)
