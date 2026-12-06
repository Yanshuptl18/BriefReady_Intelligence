from app.schemas.common import Domain
from app.schemas.execution import ExecutionMode
from app.schemas.request import AnalysisRequest
from app.schemas.requirement import NonFunctionalAttribute, RequirementCategory, RequirementStatus
from app.services.analysis_service import analyze_request
from app.services.extraction_service import local_fallback_extract


def _analyze(text: str):
    return analyze_request(AnalysisRequest(original_text=text, domain=Domain.WEB_DEVELOPMENT))


def test_formal_shall_statement_with_common_action_is_retained_as_functional():
    text = "The system shall display the local and exercise time in separate clocks."
    result = local_fallback_extract(AnalysisRequest(original_text=text, domain=Domain.WEB_DEVELOPMENT))

    assert any(candidate.kind == "functional" and candidate.evidence_quote == text for candidate in result.requirements)
    response = _analyze(text)
    assert response.execution_mode is ExecutionMode.FALLBACK
    assert any(item.category is RequirementCategory.FUNCTIONAL and item.evidence_quote == text for item in response.requirements)


def test_explicit_response_time_constraint_is_non_functional_and_grounded():
    text = "The service shall return search results within two seconds."
    response = _analyze(text)

    item = next(item for item in response.requirements if item.evidence_quote == text)
    assert item.category is RequirementCategory.NON_FUNCTIONAL
    assert item.status is RequirementStatus.CONFIRMED
    assert item.evidence_quote == text
    assert item.non_functional_attribute is NonFunctionalAttribute.PERFORMANCE_RESPONSE_TIME


def test_repeated_refresh_interval_is_a_quality_constraint_not_a_functional_feature():
    text = "The system shall refresh the display every 60 seconds."
    response = _analyze(text)
    item = next(item for item in response.requirements if item.evidence_quote == text)
    assert item.category is RequirementCategory.NON_FUNCTIONAL


def test_performance_as_the_object_of_a_user_action_is_not_itself_an_nfr():
    text = "As a researcher, I want to compare the model performance with other methods."
    response = _analyze(text)
    item = next(item for item in response.requirements if item.evidence_quote == text)
    assert item.category is RequirementCategory.FUNCTIONAL


def test_same_user_story_objective_does_not_overwrite_specific_security_category():
    text = "As a data privacy advocate, I want the data collected by this model to be used securely and responsibly."
    response = _analyze(text)

    item = next(item for item in response.requirements if item.evidence_quote == text)
    assert item.category is RequirementCategory.NON_FUNCTIONAL
    assert item.evidence_quote in text


def test_conditional_accessibility_remains_unclear_not_confirmed():
    text = "If budget permits, the portal should support screen readers."
    response = _analyze(text)

    item = next(item for item in response.requirements if item.evidence_quote == text)
    assert item.category is RequirementCategory.NON_FUNCTIONAL
    assert item.status is RequirementStatus.UNCLEAR
    assert "conditional" in item.verification_explanation.lower() or item.needs_human_review


def test_negated_quality_constraint_is_not_returned_as_confirmed():
    text = "The service must not enable encryption for archived records."
    response = _analyze(text)

    item = next(item for item in response.requirements if item.evidence_quote == text)
    assert item.category is RequirementCategory.NON_FUNCTIONAL
    assert item.status is RequirementStatus.UNCLEAR
    assert "negated" in (item.verification_explanation or "").lower()


def test_vague_quality_wording_is_reviewable_but_role_mention_is_not_an_nfr():
    vague = _analyze("The application should be fast.")
    vague_item = next(item for item in vague.requirements if item.evidence_quote == "The application should be fast.")
    assert vague_item.category is RequirementCategory.NON_FUNCTIONAL
    assert vague_item.status is RequirementStatus.UNCLEAR

    role = _analyze("As a security analyst, I want to view customer reports.")
    assert not any(item.category is RequirementCategory.NON_FUNCTIONAL for item in role.requirements)


def test_feature_timeline_is_not_misclassified_as_a_project_deadline():
    text = "The application shall show a timeline of classes and exam dates."
    response = _analyze(text)
    item = next(item for item in response.requirements if item.evidence_quote == text)
    assert item.category is RequirementCategory.FUNCTIONAL


def test_project_delivery_window_is_still_classified_as_a_timeline():
    text = "The project must be delivered within 12 weeks."
    response = _analyze(text)
    item = next(item for item in response.requirements if item.evidence_quote == text)
    assert item.category is RequirementCategory.TIMELINE


def test_product_fastness_is_vague_and_requires_review():
    text = "The product should respond fast."
    response = _analyze(text)
    item = next(item for item in response.requirements if item.evidence_quote == text)
    assert item.category is RequirementCategory.NON_FUNCTIONAL
    assert item.status is RequirementStatus.UNCLEAR


def test_authorized_user_access_is_classified_as_security_quality():
    text = "Only authorized users shall access confidential reports."
    response = _analyze(text)
    item = next(item for item in response.requirements if item.evidence_quote == text)
    assert item.category is RequirementCategory.NON_FUNCTIONAL
    assert item.non_functional_attribute is NonFunctionalAttribute.SECURITY_PRIVACY


def test_nfr_taxonomy_covers_privacy_availability_reliability_accessibility_capacity_compatibility_maintainability_and_compliance():
    cases = [
        ("User data must remain private and encrypted at rest.", NonFunctionalAttribute.SECURITY_PRIVACY),
        ("The service must remain available 99.9% of the time.", NonFunctionalAttribute.AVAILABILITY_UPTIME),
        ("The system must recover after a server failure.", NonFunctionalAttribute.RELIABILITY_FAULT_TOLERANCE),
        ("The portal shall support screen readers and keyboard navigation.", NonFunctionalAttribute.ACCESSIBILITY),
        ("The product shall support 1000 concurrent users.", NonFunctionalAttribute.SCALABILITY_CAPACITY),
        ("The application must be compatible with existing browsers.", NonFunctionalAttribute.COMPATIBILITY_INTEROPERABILITY),
        ("The software should be modular and easy to maintain.", NonFunctionalAttribute.MAINTAINABILITY_EXTENSIBILITY),
        ("The service must comply with HIPAA and retain an audit trail.", NonFunctionalAttribute.COMPLIANCE_AUDITABILITY),
        ("The interface should be user-friendly and easy to learn.", NonFunctionalAttribute.USABILITY_UX),
        ("The service should respond quickly under normal load.", NonFunctionalAttribute.PERFORMANCE_RESPONSE_TIME),
        ("The ML-ACS should adapt to different image formats and resolutions.", NonFunctionalAttribute.COMPATIBILITY_INTEROPERABILITY),
    ]
    for text, expected_attribute in cases:
        response = _analyze(text)
        item = next(item for item in response.requirements if item.evidence_quote == text)
        assert item.category is RequirementCategory.NON_FUNCTIONAL, text
        assert item.non_functional_attribute is expected_attribute, text


def test_contextual_compatibility_phrase_is_tagged_as_interoperability():
    text = "The product should support different image formats and devices."
    response = _analyze(text)
    item = next(item for item in response.requirements if item.evidence_quote == text)
    assert item.category is RequirementCategory.NON_FUNCTIONAL
    assert item.non_functional_attribute is NonFunctionalAttribute.COMPATIBILITY_INTEROPERABILITY


def test_integration_to_an_existing_device_gets_an_interoperability_quality_tag_without_losing_its_category():
    text = "The product should integrate with existing printing devices."
    response = _analyze(text)
    item = next(item for item in response.requirements if item.evidence_quote == text)
    assert item.category is RequirementCategory.INTEGRATION
    assert item.non_functional_attribute is NonFunctionalAttribute.COMPATIBILITY_INTEROPERABILITY


def test_functional_request_to_compare_performance_is_not_tagged_as_nfr():
    text = "As a researcher, I want to compare model performance reports across methods."
    response = _analyze(text)
    item = next(item for item in response.requirements if item.evidence_quote == text)
    assert item.category is RequirementCategory.FUNCTIONAL
    assert item.non_functional_attribute is None


def test_quality_word_in_a_feature_label_does_not_create_an_nfr():
    text = "Users should be able to display uptime reports on the dashboard."
    response = _analyze(text)
    item = next(item for item in response.requirements if item.evidence_quote == text)
    assert item.category is RequirementCategory.FUNCTIONAL
    assert item.non_functional_attribute is None


def test_functional_integration_without_interoperability_constraint_is_not_tagged_as_nfr():
    text = "The app should integrate a payment provider."
    response = _analyze(text)
    item = next(item for item in response.requirements if item.evidence_quote == text)
    assert item.category is RequirementCategory.INTEGRATION
    assert item.non_functional_attribute is None


def test_simple_functional_requirement_and_no_nfr_has_no_quality_attribute():
    text = "Customers can browse the product catalog."
    response = _analyze(text)
    item = next(item for item in response.requirements if item.evidence_quote == text)
    assert item.category is RequirementCategory.FUNCTIONAL
    assert item.non_functional_attribute is None
