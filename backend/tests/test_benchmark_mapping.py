import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmark" / "scripts"))

from run_phase2_evaluation import PROMISE_SOURCE_TO_BINARY, map_nfr_prediction, map_promise_prediction


def test_promise_source_mapping_preserves_all_twelve_classes_in_binary_scope():
    assert len(PROMISE_SOURCE_TO_BINARY) == 12
    assert PROMISE_SOURCE_TO_BINARY["F"] == "positive"
    assert sum(value == "negative" for value in PROMISE_SOURCE_TO_BINARY.values()) == 11


def test_mixed_and_missing_prediction_types_are_unmapped():
    assert map_promise_prediction(["functional", "non_functional"]) == "unmapped"
    assert map_promise_prediction(["missing_information"]) == "unmapped"
    assert map_promise_prediction([]) == "unmapped"


def test_single_supported_type_uses_explicit_binary_mapping():
    assert map_promise_prediction(["functional", "missing_information"]) == "positive"
    assert map_promise_prediction(["non_functional", "missing_information"]) == "negative"
    assert map_promise_prediction(["timeline", "missing_information"]) == "negative"


def test_nfr_mapping_counts_explicit_quality_taxonomy_beside_integration_category():
    assert map_nfr_prediction(["integration"], ["compatibility_interoperability"]) == "positive"
    assert map_nfr_prediction(["functional"], []) == "negative"
