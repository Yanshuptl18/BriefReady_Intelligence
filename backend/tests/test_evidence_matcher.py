import pytest

from app.schemas.requirement import EvidenceMatchType
from app.services.evidence_matcher import match_evidence_quote, source_substring


def test_exact_quote_is_found_with_original_offsets():
    source = "Please build a website for the clinic."
    quote = "build a website"
    result = match_evidence_quote(source, quote)

    assert result.exact_match is True
    assert result.normalized_match is False
    assert source_substring(source, result) == quote
    assert source[result.evidence_start : result.evidence_end] == quote


@pytest.mark.parametrize(
    "source,quote",
    [
        ("Customers can browse products.", "Customers  can browse products."),
        ("Customers can browse\nproducts.", "Customers can browse products."),
        ("The site supports mobile users.", "the site supports mobile users."),
    ],
)
def test_safe_whitespace_and_ascii_case_normalization(source, quote):
    result = match_evidence_quote(source, quote)

    assert result.exact_match is False
    assert result.normalized_match is True
    assert source_substring(source, result) in source


@pytest.mark.parametrize(
    "source,quote",
    [
        ("The app uses GPS.", "The app uses location services."),
        ("Website should be fast.", "Website loads within one second."),
        ("Payment integration is required.", "Payment is required."),
    ],
)
def test_fabricated_or_paraphrased_quotes_are_not_exact_evidence(source, quote):
    result = match_evidence_quote(source, quote)

    assert result.exact_match is False
    assert result.normalized_match is False
    assert result.evidence_start is None
    assert source_substring(source, result) is None


def test_empty_quote_is_not_matched():
    result = match_evidence_quote("Need a website", "  ")

    assert result.found is False
    assert result.validation_message == "No supporting quote was provided."


def test_match_types_remain_separate_from_requirement_status():
    exact = match_evidence_quote("Need an app", "Need an app")
    normalized = match_evidence_quote("Need an app", "need an app")

    assert EvidenceMatchType.EXACT.value == "exact"
    assert exact.exact_match
    assert normalized.normalized_match
