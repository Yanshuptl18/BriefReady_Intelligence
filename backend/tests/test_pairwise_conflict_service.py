from app.services.contradiction_service import detect_contradictions
from app.services.pairwise_conflict_service import detect_pairwise_conflicts


def test_detects_incompatible_paired_and_unpaired_data_assumptions_with_both_sources():
    left = "Train the digital twin with paired data from templates and printed images."
    right = "The model must also support unpaired data without matching pairs."

    candidates = detect_pairwise_conflicts(left, right)

    assert len(candidates) == 1
    item = candidates[0]
    assert item.category == "paired_data_assumption"
    assert item.left_text == left and item.right_text == right
    assert item.left_evidence == left and item.right_evidence == right
    assert item.needs_human_review is True
    assert 0 < item.confidence < 1


def test_flags_privacy_and_sensitive_monitoring_as_reviewable_tension_not_fact():
    left = "Patients must have control over their data and their privacy must be protected."
    right = "The system should monitor children's activity and collect behavior data."

    candidate = detect_pairwise_conflicts(left, right)[0]

    assert candidate.category == "privacy_data_use_tension"
    assert "may be compatible" in candidate.explanation
    assert candidate.needs_human_review is True


def test_secure_data_handling_can_make_collection_and_privacy_compatible():
    assert detect_pairwise_conflicts(
        "The monitoring system detects unusual login behavior.",
        "Login data must be handled securely and in compliance with data protection regulations.",
    ) == []


def test_does_not_call_complementary_or_different_actor_stories_conflicts():
    assert detect_pairwise_conflicts(
        "Customers can browse a public product catalog.",
        "Administrators can manage product inventory.",
    ) == []
    assert detect_pairwise_conflicts(
        "Send a glucose alert when the level drops.",
        "Reduce false alarms with a calibrated threshold.",
    ) == []


def test_empty_inputs_return_no_conflict():
    assert detect_pairwise_conflicts("", "A story") == []
    assert detect_pairwise_conflicts("A story", "   ") == []


def test_detects_different_explicit_project_budgets():
    candidates = detect_pairwise_conflicts(
        "The project budget is USD 50,000.",
        "The project budget must not exceed USD 25,000.",
    )
    assert len(candidates) == 1
    assert candidates[0].category == "budget"


def test_detects_same_project_deadline_conflict_but_does_not_compare_milestones():
    conflict = detect_pairwise_conflicts(
        "The project deadline is June 1, 2027.",
        "The project deadline is June 15, 2027.",
    )
    assert len(conflict) == 1
    assert conflict[0].category == "project_deadline"

    different_milestones = detect_pairwise_conflicts(
        "The beta deadline is June 1, 2027.",
        "The production launch is June 15, 2027.",
    )
    assert different_milestones == []


def test_detects_incompatible_explicit_performance_bounds():
    candidates = detect_pairwise_conflicts(
        "The response time must be within 2 seconds.",
        "The response time must be at least 5 seconds.",
    )
    assert len(candidates) == 1
    assert candidates[0].category == "performance_bound"


def test_existing_within_request_detector_keeps_its_own_scope():
    text = "The site is public to everyone, but only approved members can access it."
    assert len(detect_contradictions(text)) == 2
    assert detect_pairwise_conflicts(text, "Administrators can manage products.") == []
