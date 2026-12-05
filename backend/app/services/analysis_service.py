"""Deterministic Phase 3 response; real extraction belongs to Phase 4."""

from app.schemas.brief import ProjectBrief
from app.schemas.common import Domain
from app.schemas.deliverable import Deliverable
from app.schemas.question import ClarificationQuestion, QuestionPriority
from app.schemas.request import AnalysisRequest
from app.schemas.requirement import Requirement, RequirementStatus, VerificationOutcome
from app.schemas.response import AnalysisResponse

DEMO_SUMMARY = (
    "Pre-authored demonstration only. This clothing-store sample is not generated from the "
    "submitted text and its labels are not AI-generated or runtime-verified."
)


def analyze_request(request: AnalysisRequest) -> AnalysisResponse:
    """Return static sample data without sending text to an external provider."""
    return AnalysisResponse(
        success=True,
        analysis_id="demo",
        domain=request.domain,
        demo_mode=True,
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
            ),
            ClarificationQuestion(
                id="target-date-question",
                question="What launch date or target timeframe should the project plan around?",
                priority=QuestionPriority.IMPORTANT,
                related_requirement_id="delivery-timeframe",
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
