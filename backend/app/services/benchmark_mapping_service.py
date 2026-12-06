"""Shared label-mapping helpers for benchmark evaluation and regression tests."""

from __future__ import annotations

PROMISE_SOURCE_TO_BINARY = {
    "F": "positive",
    "A": "negative",
    "FT": "negative",
    "L": "negative",
    "LF": "negative",
    "MN": "negative",
    "O": "negative",
    "PE": "negative",
    "PO": "negative",
    "SC": "negative",
    "SE": "negative",
    "US": "negative",
}


def map_promise_prediction(categories: list[str]) -> str:
    """Map supported binary classes and abstain on mixed or missing type output."""
    substantive = set(categories) - {"missing_information", "unclear"}
    if not substantive or {"functional", "non_functional"}.issubset(substantive):
        return "unmapped"
    return "positive" if "functional" in substantive else "negative"


def map_nfr_prediction(categories: list[str], attributes: list[str]) -> str:
    """Map predicted requirement categories and quality attributes to binary NFR presence."""
    return "positive" if "non_functional" in categories or bool(attributes) else "negative"
