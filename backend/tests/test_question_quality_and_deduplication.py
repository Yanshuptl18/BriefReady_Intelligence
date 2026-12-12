"""Regression tests for clarification question quality, conflict consolidation, and deduplication."""

from types import SimpleNamespace

from app.schemas.brief import ProjectBrief
from app.schemas.common import Domain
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
from app.services.extraction_service import _fallback_title
from app.services.question_generation_service import generate_questions
from app.services.scope_output_service import ScopeOutputs


def _req(
    req_id: str,
    title: str,
    description: str,
    *,
    category: RequirementCategory = RequirementCategory.FUNCTIONAL,
    status: RequirementStatus = RequirementStatus.UNCLEAR,
    outcome: VerificationOutcome = VerificationOutcome.PARTIALLY_SUPPORTED,
    quote: str | None = None,
    spans: list[SourceSpan] | None = None,
    review: bool = True,
) -> Requirement:
    return Requirement(
        id=req_id,
        title=title,
        description=description,
        category=category,
        status=status,
        evidence_quote=quote,
        evidence_spans=spans or [],
        evidence_match_type=EvidenceMatchType.EXACT if quote else EvidenceMatchType.NONE,
        verification_outcome=outcome,
        verification_explanation="Verification explanation.",
        needs_human_review=review,
    )


def test_fallback_title_preserves_phrases_longer_than_eight_words():
    conditional = "Users can download analytics reports only if an administrator approves their request."
    unless_rule = "Payments must be processed unless the transaction is marked as fraudulent."
    auth_rule = "All users must log in before viewing the analytics dashboard."

    assert _fallback_title(conditional) == "Users can download analytics reports only if an administrator approves their request"
    assert _fallback_title(unless_rule) == "Payments must be processed unless the transaction is marked as fraudulent"
    assert _fallback_title(auth_rule) == "All users must log in before viewing the analytics dashboard"


def test_question_recovers_full_meaning_when_title_was_truncated_or_incomplete():
    reqs = [
        _req(
            "req-trunc-1",
            "Users can download analytics reports only if an...",
            "Users can download analytics reports only if an administrator approves their request.",
            quote="Users can download analytics reports only if an administrator approves their request.",
        ),
        _req(
            "req-trunc-2",
            "How will the system handle",
            "How the system should handle failed webhook retries and dead-letter alerts.",
            quote="Handle failed webhook retries and dead-letter alerts.",
        ),
    ]

    questions = generate_questions(
        "Users can download analytics reports only if an administrator approves their request. Handle failed webhook retries and dead-letter alerts.",
        reqs,
    )

    assert len(questions) == 2
    assert "only if an?" not in questions[0].question
    assert "only if an administrator approves their request" in questions[0].question
    assert "failed webhook retries and dead-letter alerts" in questions[1].question
    assert all(q.question.endswith("?") for q in questions)


def test_long_technical_question_is_shortened_cleanly_without_dangling_words():
    long_desc = (
        "Telemetry pipelines ingest OAuth2 token events, RBAC audit records, GDPR retention schedules, "
        "webhook dead-letter retries, and multi-region failover thresholds across enterprise tenants; "
        "ensure low-latency dashboard updates even during peak traffic spikes and third-party outages."
    )
    req = _req(
        "req-tech-1",
        "Telemetry pipeline reliability and GDPR compliance rules",
        long_desc,
        category=RequirementCategory.NON_FUNCTIONAL,
        quote=long_desc,
    )

    questions = generate_questions(long_desc, [req])

    assert len(questions) == 1
    q_text = questions[0].question
    assert q_text.endswith("?")
    assert "OAuth2" in q_text
    assert "GDPR retention schedules" in q_text
    # Ensure no incomplete dangling trailing preposition or article right before the closing quote/question mark.
    assert not q_text.endswith((' with"?', ' and"?', ' the"?', ' an"?', ' should"?'))


def test_exact_and_semantically_equivalent_questions_deduplicate_keeping_strongest():
    requirements = [
        _req("req-1", "Payment gateway", "Accept online checkout payments.", category=RequirementCategory.INTEGRATION),
        _req("req-2", "Checkout provider", "Process online customer payments."),
        _req("req-3", "Failed payment handling", "Handle failed payment retries."),
        _req("req-4", "Payment retry behavior", "Retry failed payment attempts."),
    ]
    scope = ScopeOutputs(
        questions=[
            ClarificationQuestion(
                id="q1",
                question="Can you clarify Payment gateway?",
                priority=QuestionPriority.MINOR,
                related_requirement_id="req-1",
            ),
            ClarificationQuestion(
                id="q2",
                question="Which payment gateway should process customer checkouts?",
                priority=QuestionPriority.BLOCKING,
                related_requirement_id="req-2",
                expected_clarification="Named payment gateway.",
            ),
            ClarificationQuestion(
                id="q3",
                question="Which payment gateway should process customer checkouts?",
                priority=QuestionPriority.MINOR,
                related_requirement_id="req-1",
            ),
            ClarificationQuestion(
                id="q4",
                question="How should failed payment attempts be retried automatically?",
                priority=QuestionPriority.IMPORTANT,
                related_requirement_id="req-3",
                expected_clarification="Retry policy and maximum attempts.",
            ),
            ClarificationQuestion(
                id="q5",
                question="How must failed payment retries behave?",
                priority=QuestionPriority.MINOR,
                related_requirement_id="req-4",
            ),
        ],
        deliverables=[],
        project_brief=ProjectBrief(),
    )

    reconciled = refine_scope_outputs(requirements, scope)
    texts = [q.question for q in reconciled.questions]

    assert texts == [
        "Which payment gateway should process customer checkouts?",
        "How should failed payment attempts be retried automatically?",
    ]
    assert reconciled.questions[0].priority is QuestionPriority.BLOCKING
    assert reconciled.questions[0].related_requirement_id == "req-2"


def test_distinct_subtopic_questions_remain_separate_and_are_not_over_merged():
    requirements = [
        _req("req-auth", "Authentication method", "Users create accounts and sign in."),
        _req("req-sess", "Session expiration", "Handle expired user sessions safely."),
        _req("req-pay", "Payment provider", "Online payment integration."),
        _req("req-fail", "Failed payment flow", "Handle declined transactions cleanly."),
        _req("req-metric", "Evaluation criteria", "Define model accuracy metric."),
        _req("req-deploy", "Hosting and deployment", "Deploy the recommendation service."),
    ]
    scope = ScopeOutputs(
        questions=[
            ClarificationQuestion(
                id="q1",
                question="Which authentication method should the application use (email/password, OAuth/SSO, or MFA)?",
                priority=QuestionPriority.BLOCKING,
                related_requirement_id="req-auth",
            ),
            ClarificationQuestion(
                id="q2",
                question="What should happen when a user session expires during checkout?",
                priority=QuestionPriority.IMPORTANT,
                related_requirement_id="req-sess",
            ),
            ClarificationQuestion(
                id="q3",
                question="Which payment provider should process checkout transactions?",
                priority=QuestionPriority.BLOCKING,
                related_requirement_id="req-pay",
            ),
            ClarificationQuestion(
                id="q4",
                question="How should the system handle failed payment attempts and notify customers?",
                priority=QuestionPriority.IMPORTANT,
                related_requirement_id="req-fail",
            ),
            ClarificationQuestion(
                id="q5",
                question="Which model evaluation metric defines launch readiness?",
                priority=QuestionPriority.IMPORTANT,
                related_requirement_id="req-metric",
            ),
            ClarificationQuestion(
                id="q6",
                question="Where should the recommendation service be hosted and deployed?",
                priority=QuestionPriority.IMPORTANT,
                related_requirement_id="req-deploy",
            ),
        ],
        deliverables=[],
        project_brief=ProjectBrief(),
    )

    reconciled = refine_scope_outputs(requirements, scope)
    assert len(reconciled.questions) == 6
    assert {q.related_requirement_id for q in reconciled.questions} == {
        "req-auth",
        "req-sess",
        "req-pay",
        "req-fail",
        "req-metric",
        "req-deploy",
    }


def test_duplicate_conflict_questions_consolidate_while_distinct_conflicts_stay_separate(monkeypatch):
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

    # 1. Single access/auth conflict + distinct platform conflict + conditional rule
    text = (
        "All users must log in before viewing the analytics dashboard. "
        "The analytics dashboard must be publicly accessible without authentication. "
        "The mobile client must be Android-only for field staff. "
        "The mobile client must be iOS-only for store managers. "
        "Users can download analytics reports only if an administrator approves their request."
    )
    response = analysis_service.analyze_request(
        AnalysisRequest(original_text=text, domain=Domain.MOBILE_APPLICATIONS)
    )

    blocking = [q for q in response.clarification_questions if q.priority is QuestionPriority.BLOCKING]
    access_questions = [q for q in blocking if "publicly accessible" in q.question.lower() or "log in" in q.question.lower()]
    platform_questions = [q for q in blocking if "android" in q.question.lower() or "ios" in q.question.lower()]

    assert len(access_questions) == 1
    assert len(platform_questions) == 1
    # Conditional question must keep the full restrictive clause rather than cutting at "only if an?"
    conditional_qs = [q for q in response.clarification_questions if "administrator approves" in q.question.lower()]
    assert len(conditional_qs) == 1
    assert "only if an?" not in conditional_qs[0].question

    # 2. Verify ProjectBrief.open_questions matches final deduplicated clarification_questions line-for-line
    expected_lines = "\n".join(f"- [{q.priority.value.capitalize()}] {q.question}" for q in response.clarification_questions)
    assert response.project_brief.open_questions == expected_lines

    # 3. Also test two contradicted requirements sharing evidence_spans in refine_scope_outputs directly
    shared_spans = [
        SourceSpan(start=0, end=30, quote="All users must log in.", match_type=EvidenceMatchType.EXACT),
        SourceSpan(start=35, end=75, quote="Dashboard must be publicly accessible.", match_type=EvidenceMatchType.EXACT),
    ]
    c_reqs = [
        _req("r1", "Auth rule", "All users must log in.", outcome=VerificationOutcome.CONTRADICTED, spans=shared_spans),
        _req("r2", "Public rule", "Dashboard must be publicly accessible.", outcome=VerificationOutcome.CONTRADICTED, spans=shared_spans),
    ]
    dup_conflict_scope = ScopeOutputs(
        questions=[
            ClarificationQuestion(id="q-a", question="Conflicting rule for r1?", priority=QuestionPriority.IMPORTANT, related_requirement_id="r1"),
            ClarificationQuestion(id="q-b", question="Should dashboard be public without login or restricted?", priority=QuestionPriority.BLOCKING, related_requirement_id="r2"),
        ],
        deliverables=[],
        project_brief=ProjectBrief(),
    )
    consolidated = refine_scope_outputs(c_reqs, dup_conflict_scope)
    assert len(consolidated.questions) == 1
    assert consolidated.questions[0].question == "Should dashboard be public without login or restricted?"
    assert consolidated.project_brief.open_questions == "- [Blocking] Should dashboard be public without login or restricted?"


def test_step6c_natural_wording_for_budget_timeline_tech_acceptance_and_vague_inputs():
    budget_req = _req(
        "missing-budget-range",
        "Missing information: Budget range",
        "The budget range has not been finalized.",
        category=RequirementCategory.MISSING_INFORMATION,
        status=RequirementStatus.MISSING,
        outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
    )
    timeline_req = _req(
        "missing-timeline",
        "Missing information: Target deadline",
        "No target deadline was stated.",
        category=RequirementCategory.TIMELINE,
        status=RequirementStatus.MISSING,
        outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
    )
    tech_req = _req(
        "missing-tech",
        "Missing information: Technology stack",
        "No target technology stack or framework was selected.",
        category=RequirementCategory.PLATFORM,
        status=RequirementStatus.MISSING,
        outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
    )
    acceptance_req = _req(
        "missing-acceptance",
        "Missing information: Acceptance criteria",
        "Acceptance criteria for final sign-off are missing.",
        category=RequirementCategory.MISSING_INFORMATION,
        status=RequirementStatus.MISSING,
        outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
    )
    vague_empty_req = _req(
        "unclear-empty",
        "   ",
        "",
        category=RequirementCategory.UNCLEAR,
        status=RequirementStatus.UNCLEAR,
        outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
    )
    dangling_req = _req(
        "unclear-dangling",
        "User onboarding flow with",
        "User onboarding flow with",
        category=RequirementCategory.FUNCTIONAL,
        status=RequirementStatus.UNCLEAR,
        outcome=VerificationOutcome.PARTIALLY_SUPPORTED,
        quote="User onboarding flow with",
    )
    vague_perf_req = _req(
        "unclear-perf",
        "Storefront design and speed",
        "The storefront design should feel modern and pages must load fast",
        category=RequirementCategory.NON_FUNCTIONAL,
        status=RequirementStatus.UNCLEAR,
        outcome=VerificationOutcome.PARTIALLY_SUPPORTED,
        quote="The storefront design should feel modern and pages must load fast",
    )

    reqs = [
        budget_req,
        timeline_req,
        tech_req,
        acceptance_req,
        vague_empty_req,
        dangling_req,
        vague_perf_req,
    ]
    raw_questions = generate_questions(
        "The storefront design should feel modern and pages must load fast. User onboarding flow with",
        reqs,
    )
    # Also simulate a missing synthetic gap falling back through refine_scope_outputs directly.
    scope = refine_scope_outputs(
        reqs,
        ScopeOutputs(
            questions=[q for q in raw_questions if q.related_requirement_id != "missing-budget-range"],
            deliverables=[],
            project_brief=ProjectBrief(),
        ),
    )
    by_req = {q.related_requirement_id: q.question for q in scope.questions}

    assert by_req["missing-budget-range"] == "What budget range should we plan for?"
    assert by_req["missing-timeline"] == "What is the expected project timeline or target launch date?"
    assert by_req["missing-tech"] == "Which technologies or platforms should be used?"
    assert by_req["missing-acceptance"] == "Which measurable acceptance criteria must be met before sign-off?"
    assert "What exact conditions, rules, or acceptance criteria apply to" not in by_req["unclear-perf"]
    assert "measurable performance" in by_req["unclear-perf"].casefold()
    assert not any(q.casefold().startswith("can you clarify ") for q in by_req.values())
    assert not by_req["unclear-dangling"].endswith((' with"?', ' for"?', ' to"?', ' with?', ' for?'))
    assert "this requirement" not in by_req["unclear-empty"].casefold()
    assert by_req["unclear-empty"].endswith("?")


def test_step6c_confirmed_details_not_questioned_while_role_scope_and_domains_work(monkeypatch):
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

    # 1. Web example with confirmed Stripe, USD 8,000 budget, and 15 January deadline -> no redundant questions
    confirmed_web = analysis_service.analyze_request(
        AnalysisRequest(
            original_text=(
                "Customers must be able to place orders using Stripe payments. "
                "The project budget is USD 8000 and launch must complete by 15 January 2027."
            ),
            domain=Domain.WEB_DEVELOPMENT,
        )
    )
    confirmed_qs = " ".join(q.question.casefold() for q in confirmed_web.clarification_questions)
    assert "payment provider" not in confirmed_qs
    assert "budget range" not in confirmed_qs
    assert "target launch date" not in confirmed_qs

    # 2. AI/Data Science domain example + role-permission scope boundaries
    ai_and_roles = analysis_service.analyze_request(
        AnalysisRequest(
            original_text=(
                "We need a machine learning model to forecast demand. "
                "Administrators can export all reports. "
                "Regular users can export only their assigned reports."
            ),
            domain=Domain.AI_DATA_SCIENCE,
        )
    )
    ai_qs = [q.question for q in ai_and_roles.clarification_questions]
    assert not any(q.startswith("Can you clarify ") for q in ai_qs)
    assert any("prediction target" in q.casefold() for q in ai_qs)
    assert any("data source" in q.casefold() for q in ai_qs)
    assert any("evaluation metric" in q.casefold() for q in ai_qs)
    role_scope_qs = [q for q in ai_qs if "export report" in q.casefold()]
    assert len(role_scope_qs) == 1
    assert "bounded" in role_scope_qs[0].casefold()

    # 3. Open questions in brief stay synced line-for-line and duplicate wording stays merged
    dup_scope = refine_scope_outputs(
        [
            _req("m-budget", "Missing information: Budget range", "Budget undecided.", category=RequirementCategory.MISSING_INFORMATION, status=RequirementStatus.MISSING),
            _req("m-budget-2", "Project funding", "Budget undecided.", category=RequirementCategory.BUDGET, status=RequirementStatus.MISSING),
        ],
        ScopeOutputs(
            questions=[
                ClarificationQuestion(id="q1", question="Can you clarify Budget range?", priority=QuestionPriority.MINOR, related_requirement_id="m-budget"),
                ClarificationQuestion(id="q2", question="What budget range should we plan around?", priority=QuestionPriority.IMPORTANT, related_requirement_id="m-budget-2"),
            ],
            deliverables=[],
            project_brief=ProjectBrief(),
        ),
    )
    assert len(dup_scope.questions) == 1
    assert dup_scope.project_brief.open_questions == f"- [Important] {dup_scope.questions[0].question}"
