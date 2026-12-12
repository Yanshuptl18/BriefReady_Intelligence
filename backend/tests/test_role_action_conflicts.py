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


def test_step6b_case_b_project_owner_conflict_requires_review_and_never_confirms(monkeypatch):
    _offline_settings(monkeypatch)
    left = "Users cannot delete projects."
    right = "Project owners can delete their own projects."
    original_text = f"{left} {right}"

    candidate = detect_role_permission_conflict(left, right)
    assert candidate is not None
    assert candidate.category == "role_permission_scope"
    assert "may be compatible" in candidate.explanation.lower()

    reconciled = reconcile_requirement_conflicts(
        [
            _req("req-owner-1", left, left, original_text),
            _req("req-owner-2", right, right, original_text),
        ],
        original_text,
    )
    assert [req.id for req in reconciled] == ["req-owner-1", "req-owner-2"]
    for req in reconciled:
        assert req.status is not RequirementStatus.CONFIRMED
        assert req.status is RequirementStatus.UNCLEAR
        assert req.verification_outcome is VerificationOutcome.PARTIALLY_SUPPORTED
        assert req.needs_human_review is True
        assert [(s.start, s.end, s.quote) for s in req.evidence_spans] == [
            (0, len(left), left),
            (len(left) + 1, len(original_text), right),
        ]

    response = analysis_service.analyze_request(
        AnalysisRequest(original_text=original_text, domain=Domain.WEB_DEVELOPMENT)
    )
    matched = [
        req for req in response.requirements if req.description in {left, right}
    ]
    assert len(matched) == 2
    assert all(req.status is RequirementStatus.UNCLEAR for req in matched)
    assert all(req.verification_outcome is VerificationOutcome.PARTIALLY_SUPPORTED for req in matched)
    assert all(req.needs_human_review is True for req in matched)
    scope_qs = [
        q for q in response.clarification_questions if "delete project" in q.question.lower()
    ]
    assert len(scope_qs) == 1


def test_step6b_case_c_manager_vs_employee_approve_payments_contradicted(monkeypatch):
    _offline_settings(monkeypatch)
    text = (
        "Only managers can approve payments. "
        "Employees must be able to approve payments."
    )
    response = analysis_service.analyze_request(
        AnalysisRequest(original_text=text, domain=Domain.WEB_DEVELOPMENT)
    )

    contradicted = [
        req
        for req in response.requirements
        if req.verification_outcome is VerificationOutcome.CONTRADICTED
    ]
    assert len(contradicted) == 2
    assert {req.description for req in contradicted} == {
        "Only managers can approve payments.",
        "Employees must be able to approve payments.",
    }
    blocking_qs = [
        q
        for q in response.clarification_questions
        if q.priority is QuestionPriority.BLOCKING
        and "approve payment" in q.question.lower()
    ]
    assert len(blocking_qs) == 1
    expected_lines = "\n".join(
        f"- [{q.priority.value.capitalize()}] {q.question}"
        for q in response.clarification_questions
    )
    assert response.project_brief.open_questions == expected_lines


def test_step6b_case_d_broad_vs_only_assigned_export_preserved_for_review(monkeypatch):
    _offline_settings(monkeypatch)
    left = "Administrators can export all reports."
    right = "Regular users can export only their assigned reports."
    original_text = f"{left} {right}"

    candidate = detect_role_permission_conflict(left, right)
    assert candidate is not None
    assert candidate.category == "role_permission_scope"
    assert "may be compatible" in candidate.explanation.lower()

    response = analysis_service.analyze_request(
        AnalysisRequest(original_text=original_text, domain=Domain.WEB_DEVELOPMENT)
    )
    assert not any(
        req.verification_outcome is VerificationOutcome.CONTRADICTED
        for req in response.requirements
    )
    matched = [
        req for req in response.requirements if req.description in {left, right}
    ]
    assert len(matched) == 2
    for req in matched:
        assert req.status is RequirementStatus.UNCLEAR
        assert req.verification_outcome is VerificationOutcome.PARTIALLY_SUPPORTED
        assert req.needs_human_review is True
        assert [(s.start, s.end, s.quote) for s in req.evidence_spans] == [
            (0, len(left), left),
            (len(left) + 1, len(original_text), right),
        ]
    scope_qs = [
        q for q in response.clarification_questions if "export report" in q.question.lower()
    ]
    assert len(scope_qs) == 1


def test_step6b_extended_role_singular_plural_and_boundary_safety():
    # Singular & plural variations of owner, project owner, lead, and author
    assert detect_role_permission_conflict(
        "Only a project owner can delete projects.",
        "Regular users can delete projects.",
    ).category == "role_permission_conflict"
    assert detect_role_permission_conflict(
        "Owners cannot edit invoices.",
        "An owner must be able to edit invoices.",
    ).category == "role_permission_conflict"
    assert detect_role_permission_conflict(
        "Only leads can approve milestones.",
        "Employees can approve milestones.",
    ).category == "role_permission_conflict"
    assert detect_role_permission_conflict(
        "Authors cannot delete articles.",
        "An author can delete articles.",
    ).category == "role_permission_conflict"

    # Substrings in unrelated words must NOT trigger role detection
    assert detect_role_permission_conflict(
        "The ownership audit workflow can delete records.",
        "Users cannot delete records.",
    ) is None
    assert detect_role_permission_conflict(
        "Leadership reports can export logs.",
        "Regular users cannot export logs.",
    ) is None
    assert detect_role_permission_conflict(
        "Authorized sessions can export records.",
        "Guests cannot export records.",
    ) is None


def test_step6b_negative_non_conflicting_roles_actions_resources_and_legitimate_scopes():
    non_conflicting = [
        # Different actions on same resource
        ("Project owners can edit projects.", "Regular users can view projects."),
        # Different resources with same action
        ("Project owners can delete projects.", "Regular users can delete drafts."),
        # Non-overlapping roles with denied vs granted
        ("Authors cannot delete invoices.", "Managers can delete invoices."),
        # Non-overlapping roles should not be treated as identical
        ("Leads can approve reports.", "Project owners can approve reports."),
        # Legitimate broad permissions across two administrative/management roles
        ("Administrators can export all reports.", "Managers can export all reports."),
        # Legitimate scoped permissions on non-overlapping actions/resources
        ("Regular users can export their own reports.", "Project owners can delete their own projects."),
    ]
    for left, right in non_conflicting:
        assert detect_pairwise_conflicts(left, right) == [], f"Unexpected conflict for {left!r} vs {right!r}"

    # Conditional exception stays conservative (scope review, not CONTRADICTED)
    cond = detect_role_permission_conflict(
        "Users can export reports.",
        "Users can export reports only if approved by an owner.",
    )
    assert cond is not None
    assert cond.category == "role_permission_scope"
    assert "may be compatible" in cond.explanation.lower()
