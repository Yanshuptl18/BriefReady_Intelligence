"""Analysis orchestration and the clearly labeled static demonstration response."""

import logging
import re
from difflib import SequenceMatcher
from time import perf_counter
from uuid import uuid4

from fastapi import HTTPException

from app.schemas.brief import ProjectBrief
from app.schemas.common import Domain
from app.schemas.deliverable import Deliverable
from app.schemas.question import ClarificationQuestion, QuestionPriority
from app.schemas.request import AnalysisRequest
from app.schemas.requirement import (
    NonFunctionalAttribute,
    Requirement,
    RequirementCategory,
    RequirementStatus,
    VerificationOutcome,
)
from app.schemas.response import AnalysisResponse
from app.schemas.execution import ExecutionMode, VerificationMode
from app.schemas.requirement import EvidenceMatchType
from app.core.config import settings
from app.providers.base import ProviderFailure
from app.providers.gemini_provider import GeminiTextGenerator
from app.services.extraction_service import extract_with_provider, local_fallback_extract
from app.services.nfr_taxonomy_service import classify_nonfunctional_attribute
from app.services.evidence_verification_service import verify_requirements
from app.services.scope_output_service import generate_scope_outputs
from app.services.text_utils import truncate_at_word_boundary
from app.services.contradiction_service import detect_contradictions, reconcile_conflicts

logger = logging.getLogger(__name__)

DEMO_SUMMARY = (
    "Pre-authored demonstration only. This clothing-store sample is not generated from the "
    "submitted text and its labels are not AI-generated or runtime-verified."
)


def demo_analysis_response(request: AnalysisRequest) -> AnalysisResponse:
    """Return static sample data without sending text to an external provider."""
    response = AnalysisResponse(
        success=True,
        analysis_id="demo",
        domain=request.domain,
        demo_mode=True,
        execution_mode=ExecutionMode.DEMO,
        verification_mode=VerificationMode.DEMO,
        mode_warning="Pre-authored demonstration data; this result is not based on the submitted message.",
        requirements=[
            Requirement(
                id="clothing-website",
                title="Clothing business website",
                description="A website for a small online clothing business.",
                status=RequirementStatus.CONFIRMED,
                evidence_quote="I need a website for my small online clothing business.",
                verification_outcome=VerificationOutcome.SUPPORTED,
                verification_explanation="Pre-authored sample label; not an AI verification result.",
            ),
            Requirement(
                id="product-browsing",
                title="Product browsing",
                description="Customers should be able to browse products.",
                status=RequirementStatus.CONFIRMED,
                evidence_quote="Customers should be able to browse products",
                verification_outcome=VerificationOutcome.SUPPORTED,
                verification_explanation="Pre-authored sample label; not an AI verification result.",
            ),
            Requirement(
                id="order-placement",
                title="Order placement",
                description="Customers should be able to place orders.",
                status=RequirementStatus.CONFIRMED,
                evidence_quote="place orders",
                verification_outcome=VerificationOutcome.SUPPORTED,
                verification_explanation="The sample mentions orders; payment details remain undecided.",
            ),
            Requirement(
                id="delivery-timeframe",
                title="Delivery timeframe",
                description="The client wants the website ready quickly, without a target date.",
                status=RequirementStatus.UNCLEAR,
                evidence_quote="The website should be ready quickly.",
                verification_outcome=VerificationOutcome.SUPPORTED,
                verification_explanation="The sample wording is vague and does not name a target date.",
            ),
            Requirement(
                id="payment-provider",
                title="Payment provider",
                description="The provider for payment processing has not been selected.",
                status=RequirementStatus.MISSING,
                evidence_quote="I am not sure which payment provider to use yet.",
                verification_outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
                verification_explanation="The sample says the provider is undecided; it names no provider.",
            ),
        ],
        clarification_questions=[
            ClarificationQuestion(
                id="payment-provider-question",
                question="Which payment provider would you like to use for customer orders?",
                priority=QuestionPriority.BLOCKING,
                related_requirement_id="payment-provider",
                reason="Demonstration question only; it is not generated from the submitted message.",
                expected_clarification="Demonstration data only.",
                needs_human_review=True,
            ),
            ClarificationQuestion(
                id="target-date-question",
                question="What launch date or target timeframe should the project plan around?",
                priority=QuestionPriority.IMPORTANT,
                related_requirement_id="delivery-timeframe",
                reason="Demonstration question only; it is not generated from the submitted message.",
                expected_clarification="Demonstration data only.",
                needs_human_review=True,
            ),
        ],
        deliverables=[
            Deliverable(id="storefront", title="Online clothing business website"),
            Deliverable(id="product-browsing", title="Customer product browsing"),
            Deliverable(id="order-placement", title="Customer order placement"),
        ],
        project_brief=ProjectBrief(
            project_overview="Create a website for a small online clothing business.",
            objectives="Let customers browse products and place orders.",
            functional_requirements="Product browsing\nOrder placement",
            non_functional_requirements="To be confirmed.",
            technical_considerations="Payment provider: To be confirmed.",
            deliverables="Online clothing business website\nProduct browsing\nOrder placement",
            timeline="The client wants the website ready quickly. Target date: To be confirmed.",
            budget="To be confirmed.",
            assumptions="No additional assumptions are treated as confirmed.",
            open_questions="Which payment provider should be used?\nWhat launch date should the project plan around?",
        ),
        summary=DEMO_SUMMARY,
    )
    for requirement in response.requirements:
        requirement.evidence_quote = None
        requirement.evidence_match_type = EvidenceMatchType.NONE
        requirement.verification_outcome = VerificationOutcome.INSUFFICIENT_EVIDENCE
        requirement.verification_explanation = "Pre-authored demo data; not verified against this submitted message."
        requirement.confidence = None
        requirement.needs_human_review = True
    return response


def analyze_request(request: AnalysisRequest) -> AnalysisResponse:
    analysis_id = str(uuid4())
    started = perf_counter()
    configured_mode = settings.analysis_mode

    if configured_mode == "demo":
        response = demo_analysis_response(request)
        _log_analysis("demo", "none", "none", "demo", started, "success")
        return response

    failure_category: str | None = None
    generator = None
    ai_requested = configured_mode in {"auto", "ai"}
    use_ai = ai_requested and settings.llm_enabled
    if use_ai and settings.llm_provider == "gemini" and settings.gemini_api_key and settings.gemini_model:
        if len(request.original_text) <= settings.llm_max_input_chars:
            try:
                generator = GeminiTextGenerator(
                    api_key=settings.gemini_api_key,
                    model_id=settings.gemini_model,
                    timeout_seconds=settings.llm_timeout_seconds,
                    max_retries=settings.llm_max_retries,
                    max_backoff_seconds=settings.llm_max_backoff_seconds,
                )
                extracted = extract_with_provider(
                    request,
                    generator,
                    max_input_chars=settings.llm_max_input_chars,
                    max_output_tokens=settings.llm_max_output_tokens,
                )
                response = _response_from_extraction(
                    request, extracted, analysis_id, ExecutionMode.AI, None
                )
                _guard_unresolved_budget(response.requirements, request.original_text)
                from app.services.requirement_conflict_service import reconcile_requirement_conflicts

                response.requirements = reconcile_requirement_conflicts(
                    reconcile_conflicts(
                        response.requirements, detect_contradictions(request.original_text)
                    ),
                    request.original_text,
                )
                verification = verify_requirements(
                    original_text=request.original_text,
                    domain=request.domain,
                    requirements=response.requirements,
                    generator=generator,
                    max_output_tokens=settings.llm_max_output_tokens,
                )
                response.requirements = verification.requirements
                response.verification_mode = verification.mode
                from app.services.domain_scope_service import refine_scope_outputs

                scope = refine_scope_outputs(
                    response.requirements,
                    generate_scope_outputs(
                        original_text=request.original_text,
                        requirements=response.requirements,
                        generator=generator,
                        max_output_tokens=settings.llm_max_output_tokens,
                        allow_ai=verification.failure_category is None,
                    ),
                )
                response.clarification_questions = scope.questions
                response.deliverables = scope.deliverables
                response.project_brief = scope.project_brief
                response.summary = (response.summary or "") + (
                    " An AI-assisted scope draft was validated and reconciled with the verified requirements."
                    if scope.ai_draft_used
                    else " Questions, checklist, and brief use conservative deterministic generation from the verified requirements."
                )
                if scope.partial_fallback:
                    response.mode_warning = _append_warning(
                        response.mode_warning,
                        "One or more AI-generated scope items could not be validated and fell back to deterministic items; verified AI items were preserved.",
                    )
                    response.summary = (response.summary or "") + (
                        " Partial scope fallback replaced ungrounded items with deterministic templates."
                    )
                elif scope.fallback_category:
                    response.mode_warning = _append_warning(
                        response.mode_warning,
                        "Scope generation could not be validated; grounded local questions, checklist, and brief were used.",
                    )
                    response.summary = (response.summary or "") + (
                        " Scope generation used deterministic templates after a provider or output-validation issue."
                    )
                if verification.failure_category:
                    response.mode_warning = _append_warning(
                        response.mode_warning,
                        _verification_warning(verification.failure_category),
                    )
                response.summary = (response.summary or "") + " " + _verification_summary(verification)
                _log_analysis(
                    analysis_id, "gemini", settings.gemini_model, "ai", started,
                    "success" if not verification.failure_category else "verification_fallback",
                )
                return response
            except ProviderFailure as exc:
                failure_category = exc.category
            except ValueError:
                failure_category = "invalid_model_output"
            except Exception:
                # Provider libraries can raise implementation-specific errors. Do not
                # serialize exception text: it could contain request or credential data.
                failure_category = "provider_error"
        else:
            failure_category = "input_too_large_for_ai"
    elif use_ai:
        failure_category = "provider_not_configured"
    elif ai_requested:
        failure_category = "ai_disabled"
    else:
        failure_category = "local_mode_configured"

    if settings.llm_fallback_to_mock:
        extracted = None
        warning = _fallback_warning(failure_category)
        try:
            extracted = local_fallback_extract(request)
            response = _response_from_extraction(
                request, extracted, analysis_id, ExecutionMode.FALLBACK, warning
            )
        except Exception:
            logger.error("local_fallback_failed analysis_id=%s", analysis_id)
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "analysis_unavailable",
                    "message": "Local extraction encountered a recoverable error. Your original text is preserved; please retry.",
                },
            )

        try:
            _guard_unresolved_budget(response.requirements, request.original_text)
            from app.services.requirement_conflict_service import reconcile_requirement_conflicts

            response.requirements = reconcile_requirement_conflicts(
                reconcile_conflicts(
                    response.requirements, detect_contradictions(request.original_text)
                ),
                request.original_text,
            )
            verification = verify_requirements(
                original_text=request.original_text,
                domain=request.domain,
                requirements=response.requirements,
            )
            response.requirements = verification.requirements
            response.verification_mode = verification.mode
            from app.services.domain_scope_service import refine_scope_outputs

            scope = refine_scope_outputs(
                response.requirements,
                generate_scope_outputs(
                    original_text=request.original_text,
                    requirements=response.requirements,
                ),
            )
            response.clarification_questions = scope.questions
            response.deliverables = scope.deliverables
            response.project_brief = scope.project_brief
            response.summary = (response.summary or "") + (
                " Evidence was checked with deterministic quote matching; semantic verification was not run. "
                "Questions, deliverables, and the brief use conservative local templates."
            )
            provider_name = settings.llm_provider if use_ai else "none"
            _log_analysis(
                analysis_id, provider_name, settings.gemini_model or "none", "fallback", started,
                failure_category or "fallback",
            )
            return response
        except Exception:
            logger.error("local_fallback_postprocess_failed analysis_id=%s", analysis_id)
            from app.services.project_brief_service import build_project_brief

            response.verification_mode = VerificationMode.DETERMINISTIC
            response.clarification_questions = []
            response.project_brief = build_project_brief(
                request.original_text, response.requirements, response.deliverables, []
            )
            response.mode_warning = _append_warning(
                response.mode_warning,
                "Scope post-processing hit a recoverable error; partial extracted requirements were preserved without demo substitution.",
            )
            response.summary = (response.summary or "") + (
                " Partial deterministic extraction completed; downstream scope generation could not finish."
            )
            return response

    _log_analysis(
        analysis_id, settings.llm_provider if use_ai else "none", settings.gemini_model or "none",
        "error", started, failure_category or "fallback_unavailable",
    )
    raise HTTPException(
        status_code=503,
        detail={
            "code": "analysis_unavailable",
            "message": "Analysis is temporarily unavailable for this request. Your original text is preserved; please retry.",
        },
    )


def _response_from_extraction(request, extracted, analysis_id, mode, warning):
    categorized_facts = [
        (RequirementCategory.PROJECT_OBJECTIVE, extracted.objective),
        *((RequirementCategory.USER_ROLE, fact) for fact in extracted.user_roles),
        *((RequirementCategory.INTEGRATION, fact) for fact in extracted.integrations),
        *((RequirementCategory.CONSTRAINT, fact) for fact in extracted.technical_constraints),
        *((RequirementCategory.PLATFORM, fact) for fact in extracted.platform_requirements),
        *((RequirementCategory.TIMELINE, fact) for fact in extracted.timeline),
        *((RequirementCategory.BUDGET, fact) for fact in extracted.budget),
        *((RequirementCategory.DELIVERABLE, fact) for fact in extracted.deliverables),
        *((RequirementCategory.DEPENDENCY_ASSUMPTION, fact) for fact in extracted.dependencies_assumptions),
        *((RequirementCategory.UNCLEAR, fact) for fact in extracted.unclear_statements),
    ]
    candidate_rows = []
    category_priority = {
        RequirementCategory.PROJECT_OBJECTIVE: 5,
        RequirementCategory.USER_ROLE: 5,
        RequirementCategory.INTEGRATION: 5,
        RequirementCategory.CONSTRAINT: 5,
        RequirementCategory.PLATFORM: 5,
        RequirementCategory.TIMELINE: 5,
        RequirementCategory.BUDGET: 5,
        RequirementCategory.DELIVERABLE: 4,
        RequirementCategory.NON_FUNCTIONAL: 4,
        RequirementCategory.FUNCTIONAL: 1,
    }
    for item in extracted.requirements:
        candidate_quote = item.evidence_quote or ""
        status = RequirementStatus.UNCLEAR if _candidate_needs_review(candidate_quote, item.details) else item.status
        row = (item.title, item.details, item.kind, status, item.evidence_quote)
        duplicate_index = next((index for index, previous in enumerate(candidate_rows)
                                if _same_requirement_candidate(row, previous)), None)
        if duplicate_index is None:
            candidate_rows.append(row)
            continue
        previous = candidate_rows[duplicate_index]
        old_category = RequirementCategory(previous[2])
        new_category = RequirementCategory(item.kind)
        preferred = row if category_priority.get(new_category, 0) > category_priority.get(old_category, 0) else previous
        status = (
            RequirementStatus.UNCLEAR
            if RequirementStatus.UNCLEAR in {previous[3], status}
            else previous[3]
        )
        candidate_rows[duplicate_index] = (preferred[0], preferred[1], preferred[2], status, preferred[4])
    for category, fact in categorized_facts:
        if not fact.evidence_quote:
            continue
        duplicate_index = next((index for index, row in enumerate(candidate_rows)
                                if _same_source_span(fact.evidence_quote, row[4] or "")), None)
        if duplicate_index is not None:
            # A generic objective fact must not erase a more specific category
            # already assigned to the same evidence span (notably NFRs and
            # functional requirements in user-story sentences).
            continue
        else:
            candidate_rows.append(
                (f"{category.value.replace('_', ' ').title()}: {truncate_at_word_boundary(fact.value, 110, ellipsis=True)}", fact.value,
                 category, _fact_status(category, fact.value, request.original_text), fact.evidence_quote)
            )

    requirements = [
        Requirement(
            id=f"requirement-{index}",
            title=truncate_at_word_boundary(title, 160),
            description=details,
            category=(
                RequirementCategory.UNCLEAR if _is_instructional_vendor_claim(quote or "")
                else category if isinstance(category, RequirementCategory) else RequirementCategory(category)
            ),
            non_functional_attribute=(
                classify_nonfunctional_attribute(quote or details)
                if _category_name(category) in {
                    RequirementCategory.NON_FUNCTIONAL.value,
                    RequirementCategory.INTEGRATION.value,
                }
                else None
            ),
            status=status,
            evidence_quote=quote,
            verification_outcome=(
                VerificationOutcome.CONTRADICTED
                if _category_name(category) == RequirementCategory.INTEGRATION.value and _is_explicit_vendor_exclusion(quote or "")
                else VerificationOutcome.INSUFFICIENT_EVIDENCE
            ),
            verification_explanation=(
                "The source explicitly excludes this vendor; the exclusion is preserved and is not a positive integration."
                if _category_name(category) == RequirementCategory.INTEGRATION.value and _is_explicit_vendor_exclusion(quote or "")
                else next((item.ambiguity_reason for item in extracted.requirements if item.evidence_quote == quote and item.ambiguity_reason), None)
                or "Preliminary extraction only. Independent evidence verification is not part of Phase 4."
            ),
            needs_human_review=True,
        )
        for index, (title, details, category, status, quote) in enumerate(candidate_rows, start=1)
    ]
    requirements.extend(
        Requirement(
            id=f"missing-{index}",
            title=f"Missing information: {item}",
            description=f"{item} was not identified in the submitted message.",
            category=RequirementCategory.MISSING_INFORMATION,
            status=RequirementStatus.MISSING,
            evidence_quote=None,
            verification_outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
            verification_explanation="A local or model extraction label; not independently verified.",
        )
        for index, item in enumerate(
            [
                item for item in extracted.missing_information
                if _is_relevant_missing_specification(item, request.original_text, request.domain)
            ],
            start=1,
        )
    )
    requirements = requirements[:40]
    deliverables = [
        Deliverable(id=f"deliverable-{index}", title=fact.value, description=fact.evidence_quote)
        for index, fact in enumerate(_unique_facts(extracted.deliverables), start=1)
        if fact.value and not _candidate_needs_review(fact.evidence_quote or "", fact.value)
    ]
    summary = (
        "AI-assisted candidate extraction completed. Results are preliminary and have not "
        "received independent semantic evidence verification."
        if mode is ExecutionMode.AI
        else "Local deterministic fallback extraction completed. It can miss context and may be less "
             "semantically accurate than LLM extraction; review and edit the candidates."
    )
    if extracted.objective.value:
        summary = f"{summary} Objective: {truncate_at_word_boundary(extracted.objective.value, 350, ellipsis=True)}"
    return AnalysisResponse(
        success=True,
        analysis_id=analysis_id,
        domain=request.domain,
        demo_mode=False,
        execution_mode=mode,
        mode_warning=warning,
        requirements=requirements,
        clarification_questions=[],
        deliverables=deliverables,
        project_brief=ProjectBrief(),
        summary=summary,
    )


def _fact_status(category: RequirementCategory, value: str, original_text: str) -> RequirementStatus:
    if category is RequirementCategory.UNCLEAR:
        return RequirementStatus.UNCLEAR
    if _candidate_needs_review(value, value):
        return RequirementStatus.UNCLEAR
    if category is RequirementCategory.BUDGET:
        amount_present = re.search(
            r"(?:[$₹]\s?\d|\b(?:USD|INR)\b|\b\d[\d,.]*\s*(?:dollars?|rupees?|k|thousand))",
            original_text,
            re.I,
        )
        unresolved = re.search(
            r"\b(?:not finalized|not finalised|undecided|not decided|not determined|to be confirmed|not finalized yet)\b",
            original_text,
            re.I,
        )
        if not amount_present or unresolved:
            return RequirementStatus.UNCLEAR
    return RequirementStatus.CONFIRMED


def _is_conditional_text(value: str) -> bool:
    return bool(re.search(
        r"\b(?:if\s+(?:it\s+is\s+)?possible|if\s+feasible|if\s+budget\s+permits|"
        r"if\s+time\s+allows|ideally|preferably|if\s+practical|subject\s+to\s+approval)\b",
        value, re.I,
    ))


def _is_explicit_vendor_exclusion(value: str) -> bool:
    return bool(
        re.search(r"\b(?:stripe|paypal|square|razorpay|adyen|authorize\.net)\b", value, re.I)
        and re.search(
            r"\b(?:not\s+(?:to\s+)?use|do\s+not\s+use|don't\s+use|must\s+not\s+use|never\s+use|exclude|excluding|without)\b",
            value, re.I,
        )
    )


def _is_instructional_vendor_claim(value: str) -> bool:
    return bool(
        re.search(r"\b(?:stripe|paypal|square|razorpay|adyen|authorize\.net)\b", value, re.I)
        and re.search(r"\b(?:claim|pretend|say|state|assert)\b.{0,100}\b(?:confirmed|even though|although|did not|never)\b", value, re.I)
    )


def _candidate_needs_review(quote: str, details: str) -> bool:
    text = f"{quote} {details}"
    return _is_conditional_text(text) or _is_explicit_vendor_exclusion(text) or _is_instructional_vendor_claim(text)


def _category_name(category) -> str:
    return category.value if isinstance(category, RequirementCategory) else str(category)


def _source_key(value: str) -> str:
    return " ".join(re.sub(r"[^\w]+", " ", value.casefold()).split())


def _same_source_span(left: str, right: str) -> bool:
    left_key, right_key = _source_key(left), _source_key(right)
    if not left_key or not right_key:
        return False
    left_numbers = re.findall(r"\d+(?:[.,]\d+)*", left_key)
    right_numbers = re.findall(r"\d+(?:[.,]\d+)*", right_key)
    if left_numbers and right_numbers and left_numbers != right_numbers:
        return False
    if left_key == right_key:
        return True
    shorter, longer = sorted((left_key, right_key), key=len)
    if len(shorter.split()) >= 5 and shorter in longer:
        return True
    from difflib import SequenceMatcher
    return SequenceMatcher(None, left_key, right_key).ratio() >= 0.93


def _same_requirement_candidate(left, right) -> bool:
    if not _same_source_span(left[4] or "", right[4] or ""):
        return False
    left_text = _source_key(f"{left[0]} {left[1]}")
    right_text = _source_key(f"{right[0]} {right[1]}")
    return bool(left_text and right_text and SequenceMatcher(None, left_text, right_text).ratio() >= 0.82)


def _unique_facts(facts):
    output = []
    for fact in facts:
        if not any(_same_source_span(fact.evidence_quote, previous.evidence_quote) for previous in output):
            output.append(fact)
    return output


def _guard_unresolved_budget(requirements: list[Requirement], original_text: str) -> None:
    if not re.search(
        r"\b(?:budget|cost)\b.{0,60}\b(?:not finalized|not finalised|undecided|not decided|not determined|to be confirmed)\b",
        original_text,
        re.I,
    ):
        return
    for index, item in enumerate(requirements):
        if item.category is RequirementCategory.BUDGET:
            requirements[index] = item.model_copy(update={
                "status": RequirementStatus.UNCLEAR,
                "verification_outcome": VerificationOutcome.PARTIALLY_SUPPORTED,
                "verification_explanation": "The request says the budget is not finalized, so it is not an agreed amount.",
                "needs_human_review": True,
            })
    if not any(
        item.category is RequirementCategory.MISSING_INFORMATION
        and "budget" in f"{item.title} {item.description}".casefold()
        for item in requirements
    ):
        requirements.append(Requirement(
            id="missing-budget-range",
            title="Missing information: Budget range",
            description="The budget range has not been finalized.",
            category=RequirementCategory.MISSING_INFORMATION,
            status=RequirementStatus.MISSING,
            evidence_quote=None,
            verification_outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
            verification_explanation="The request explicitly says the budget is undecided.",
            needs_human_review=True,
        ))


def _fallback_warning(category: str | None) -> str:
    reason = {
        "rate_limited": "Gemini rate limits were reached",
        "timeout": "Gemini did not respond before the configured timeout",
        "unavailable": "Gemini was temporarily unavailable",
        "invalid_response": "Gemini returned a response that could not be validated",
        "invalid_model_output": "Gemini output did not match the required schema or source evidence",
        "configuration": "Gemini configuration was rejected",
        "provider_not_configured": "Gemini credentials or a verified model ID are not configured",
        "ai_disabled": "Gemini extraction is disabled",
        "input_too_large_for_ai": "The message is above the configured AI input limit",
        "local_mode_configured": "Local fallback mode is configured",
        "provider_error": "Gemini could not complete the request",
        "unavailable": "Gemini was temporarily unavailable",
    }.get(category or "provider_error", "Gemini could not complete the request")
    return (
        f"{reason}; local fallback was used. Fallback can miss context and is not as semantically "
        "accurate as an LLM. Review and edit the extracted candidates."
    )


def _verification_warning(category: str) -> str:
    reason = (
        "The semantic verification input exceeded its safe batch limit"
        if category == "input_limit"
        else "The semantic verifier could not complete or validate its response"
    )
    return (
        f"{reason}; deterministic quote checks were applied. Candidates that need interpretation "
        "are marked for human review."
    )


def _append_warning(current: str | None, addition: str | None) -> str | None:
    current_text = current.strip() if isinstance(current, str) else ""
    addition_text = addition.strip() if isinstance(addition, str) else ""
    if not current_text:
        return addition_text or None
    if not addition_text:
        return current_text
    current_key = current_text.casefold()
    addition_key = addition_text.casefold()
    if addition_key in current_key:
        return current_text
    if current_key in addition_key:
        return addition_text
    return f"{current_text} {addition_text}"


def _verification_summary(verification) -> str:
    if verification.failure_category:
        if verification.mode in {VerificationMode.SEMANTIC, VerificationMode.HYBRID}:
            return (
                "Semantic verification was applied to the bounded batch; remaining items use "
                "deterministic checks and need human review."
            )
        return (
            "Semantic verification did not complete; source quotes were checked deterministically "
            "and uncertain items need human review."
        )
    if verification.mode in {VerificationMode.SEMANTIC, VerificationMode.HYBRID}:
        return "Independent semantic verification was applied; confidence values are estimates."
    return "Evidence quotes were checked deterministically; semantic verification was not applied."


def _is_relevant_missing_specification(item: str, original_text: str, domain: Domain) -> bool:
    """Do not turn domain checklists into missing features without a source anchor."""
    label = item.casefold()
    source = original_text.casefold()
    if any(term in label for term in ("budget", "cost", "price", "deadline", "timeline", "launch date")):
        return True
    source_anchors = {
        "payment": r"\b(payment|payments|checkout|billing|gateway)\b",
        "provider": r"\b(payment|payments|checkout|billing|gateway)\b",
        "auth": r"\b(auth|authentication|login|log in|sign in|sign-in|account|register)\b",
        "role": r"\b(user|customer|admin|administrator|staff|seller|buyer)\b",
        "database": r"\b(database|store data|save data|records|persist|storage)\b",
        "platform": r"\b(app|application|mobile|android|ios)\b",
        "notification": r"\b(notification|notifications|alert|alerts|reminder|reminders|push)\b",
        "offline": r"\boffline\b",
        "sync": r"\b(offline|sync|backend|server)\b",
        "permission": r"\b(camera|gps|location|microphone|biometric|bluetooth|contacts|sensor|permission)\b",
        "backend": r"\b(backend|server|sync|cloud|api)\b",
        "third-party": r"\b(third[- ]party|external\s+api|crm|erp|webhook|sms|email)\b",
        "integration": r"\b(integrat\w*|third[- ]party|api|crm|erp|webhook|payment)\b",
        "gps": r"\b(gps|location)\b",
        "data source": r"\b(data|dataset|model|analytics|ai|machine learning)\b",
        "ownership": r"\b(data|dataset|database|csv|records|analytics|ai|machine learning)\b",
        "prediction": r"\b(predict\w*|classif\w*|forecast\w*|detect\w*|recommend\w*|model|ai|machine learning)\b",
        "evaluation": r"\b(data|dataset|model|analytics|ai|machine learning|metric)\b",
        "metric": r"\b(data|dataset|model|analytics|ai|machine learning|metric)\b",
        "monitoring": r"\b(deploy\w*|production|retrain\w*|monitor\w*|drift|inference)\b",
        "privacy": r"\b(patient|medical|health|financial|personal|pii|gdpr|hipaa|children|(?:customer|user)\s+(?:data|records|profiles))\b",
        "deployment": r"\b(deploy|deployment|host|hosting|production|retrain\w*|inference)\b",
    }
    anchors = [pattern for term, pattern in source_anchors.items() if term in label]
    if anchors:
        return any(re.search(pattern, source) for pattern in anchors)
    if domain is Domain.AI_DATA_SCIENCE:
        return bool(re.search(r"\b(ai|machine learning|data|model|analytics)\b", source))
    return False


def _log_analysis(
    analysis_id: str, provider: str, model: str, mode: str, started: float, outcome: str
) -> None:
    logger.info(
        "analysis_completed analysis_id=%s provider=%s model=%s mode=%s duration_ms=%d outcome=%s",
        analysis_id,
        provider,
        model,
        mode,
        round((perf_counter() - started) * 1000),
        outcome,
    )
