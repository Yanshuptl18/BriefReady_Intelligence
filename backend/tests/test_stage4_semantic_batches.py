import json

import pytest

from app.providers.base import ProviderTimeout
from app.schemas.common import Domain
from app.schemas.execution import VerificationMode
from app.schemas.requirement import EvidenceMatchType, Requirement, RequirementCategory, RequirementStatus, VerificationOutcome
from app.services.evidence_verification_service import (
    GEMINI_VERIFICATION_JSON_SCHEMA,
    MAX_SEMANTIC_BATCH,
    verify_requirements,
)


def _make_dataset(count: int) -> tuple[str, list[Requirement]]:
    clauses = [f"The system provides module {i}." for i in range(1, count + 1)]
    source = " ".join(clauses)
    reqs = [
        Requirement(
            id=f"req-{i}",
            title=f"Module {i}",
            # Distinct description from quote so every candidate requires semantic verification.
            description=f"Capability for module {i} is active.",
            category=RequirementCategory.FUNCTIONAL,
            status=RequirementStatus.CONFIRMED,
            evidence_quote=clauses[i - 1],
            verification_outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
        )
        for i in range(1, count + 1)
    ]
    return source, reqs


class ChunkTrackingGenerator:
    def __init__(self, *, fail_batch_indices: set[int] | None = None, malformed_batch_indices: set[int] | None = None, reverse_ids: bool = False):
        self.fail_batch_indices = fail_batch_indices or set()
        self.malformed_batch_indices = malformed_batch_indices or set()
        self.reverse_ids = reverse_ids
        self.calls: list[list[str]] = []

    def generate_json(self, *, user_message: str, response_schema=None, **_kwargs) -> str:
        assert response_schema == GEMINI_VERIFICATION_JSON_SCHEMA
        payload = json.loads(user_message)
        batch_index = len(self.calls)
        batch_reqs = payload["requirements"]
        self.calls.append([item["id"] for item in batch_reqs])

        if batch_index in self.fail_batch_indices:
            raise ProviderTimeout("Simulated provider timeout for batch")
        if batch_index in self.malformed_batch_indices:
            return "{not-valid-json"

        items = list(reversed(batch_reqs)) if self.reverse_ids else batch_reqs
        decisions = [
            {
                "requirement_id": item["id"],
                "verification_outcome": "supported",
                "verification_explanation": f"Verified {item['id']} from client text.",
                "supporting_quote": item["candidate_quote"],
                "confidence": 0.92,
                "needs_human_review": False,
            }
            for item in items
        ]
        return json.dumps({"decisions": decisions})


@pytest.mark.parametrize(
    "count,expected_batches",
    [
        (12, [12]),
        (13, [12, 1]),
        (25, [12, 12, 1]),
        (40, [12, 12, 12, 4]),
    ],
)
def test_chunked_verification_processes_all_candidates_and_preserves_order(count, expected_batches):
    source, reqs = _make_dataset(count)
    generator = ChunkTrackingGenerator(reverse_ids=True)

    result = verify_requirements(
        original_text=source,
        domain=Domain.WEB_DEVELOPMENT,
        requirements=reqs,
        generator=generator,
    )

    assert [len(batch) for batch in generator.calls] == expected_batches
    assert all(len(batch) <= MAX_SEMANTIC_BATCH for batch in generator.calls)
    assert result.mode is VerificationMode.SEMANTIC
    assert result.failure_category is None
    assert [item.id for item in result.requirements] == [f"req-{i}" for i in range(1, count + 1)]
    assert len({item.id for item in result.requirements}) == count
    assert all(item.verification_outcome is VerificationOutcome.SUPPORTED for item in result.requirements)
    assert all(item.status is RequirementStatus.CONFIRMED for item in result.requirements)


def test_preserves_order_across_mixed_missing_exact_and_batched_semantic_candidates():
    source, sem_reqs = _make_dataset(14)
    missing_req = Requirement(
        id="missing-1",
        title="Missing information: Budget range",
        description="Budget range not given.",
        category=RequirementCategory.MISSING_INFORMATION,
        status=RequirementStatus.MISSING,
        verification_outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
    )
    direct_req = Requirement(
        id="exact-1",
        title="Exact statement",
        description="The system provides module 1.",
        category=RequirementCategory.FUNCTIONAL,
        status=RequirementStatus.CONFIRMED,
        evidence_quote="The system provides module 1.",
        verification_outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
    )
    mixed = [missing_req, *sem_reqs[:7], direct_req, *sem_reqs[7:]]
    generator = ChunkTrackingGenerator()

    result = verify_requirements(
        original_text=source,
        domain=Domain.WEB_DEVELOPMENT,
        requirements=mixed,
        generator=generator,
    )

    assert [len(batch) for batch in generator.calls] == [12, 2]
    assert [item.id for item in result.requirements] == [item.id for item in mixed]
    assert result.requirements[0].status is RequirementStatus.MISSING
    assert result.requirements[8].verification_outcome is VerificationOutcome.SUPPORTED
    assert result.mode is VerificationMode.SEMANTIC


@pytest.mark.parametrize(
    "fail_indices,malformed_indices",
    [
        ({1}, set()),
        (set(), {1}),
        ({0}, set()),
    ],
)
def test_failed_or_malformed_batch_is_isolated_to_deterministic_fallback(fail_indices, malformed_indices):
    source, reqs = _make_dataset(25)
    generator = ChunkTrackingGenerator(
        fail_batch_indices=fail_indices,
        malformed_batch_indices=malformed_indices,
    )

    result = verify_requirements(
        original_text=source,
        domain=Domain.WEB_DEVELOPMENT,
        requirements=reqs,
        generator=generator,
    )

    failed_ids = set()
    for idx in fail_indices | malformed_indices:
        failed_ids.update(generator.calls[idx])

    assert len(generator.calls) == 3
    assert result.mode is VerificationMode.HYBRID
    assert result.failure_category == "semantic_verification_unavailable"
    assert len(result.requirements) == 25

    for item in result.requirements:
        if item.id in failed_ids:
            assert item.verification_outcome is VerificationOutcome.INSUFFICIENT_EVIDENCE
            assert item.status is RequirementStatus.UNCLEAR
            assert item.needs_human_review is True
        else:
            assert item.verification_outcome is VerificationOutcome.SUPPORTED
            assert item.status is RequirementStatus.CONFIRMED


def test_verification_json_schema_exposes_optional_supporting_quotes():
    item_schema = GEMINI_VERIFICATION_JSON_SCHEMA["properties"]["decisions"]["items"]
    assert "supporting_quotes" in item_schema["properties"]
    assert item_schema["properties"]["supporting_quotes"] == {"type": "array", "items": {"type": "string"}}
    assert "supporting_quotes" not in item_schema["required"]


def test_supporting_quotes_accepts_valid_spans_and_discards_fabricated_quotes():
    source = (
        "Customers can log in with email. Inventory updates are nightly. "
        "Orders generate a receipt."
    )
    req = Requirement(
        id="r-multi",
        title="Login and receipt",
        description="Customers log in with email and orders generate a receipt.",
        status=RequirementStatus.CONFIRMED,
        evidence_quote="Customers can log in with email.",
        verification_outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
    )

    class MultiQuoteGenerator:
        def generate_json(self, **_kwargs):
            return json.dumps({
                "decisions": [
                    {
                        "requirement_id": "r-multi",
                        "verification_outcome": "supported",
                        "verification_explanation": "Both login and receipt statements appear in the source.",
                        "supporting_quote": "Customers can log in with email.",
                        "supporting_quotes": [
                            "Customers can log in with email.",
                            "Orders generate a receipt.",
                            "Clients also confirmed Stripe subscriptions.",
                        ],
                        "confidence": 0.9,
                        "needs_human_review": False,
                    }
                ]
            })

    verified = verify_requirements(
        original_text=source,
        domain=Domain.WEB_DEVELOPMENT,
        requirements=[req],
        generator=MultiQuoteGenerator(),
    ).requirements[0]

    assert verified.verification_outcome is VerificationOutcome.SUPPORTED
    assert [span.quote for span in verified.evidence_spans] == [
        "Customers can log in with email.",
        "Orders generate a receipt.",
    ]
    assert all(source[s.start : s.end] == s.quote for s in verified.evidence_spans)
    assert not any("Stripe" in span.quote for span in verified.evidence_spans)


def test_all_fabricated_supporting_quotes_are_rejected_without_overwriting_evidence():
    source = "Customers can log in with email."
    req = Requirement(
        id="r1",
        title="Customer login",
        description="Customers authenticate via email login.",
        status=RequirementStatus.CONFIRMED,
        evidence_quote="Customers can log in with email.",
        evidence_match_type=EvidenceMatchType.EXACT,
        verification_outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
    )

    class HallucinatingVerifier:
        def generate_json(self, **_kwargs):
            return json.dumps({
                "decisions": [
                    {
                        "requirement_id": "r1",
                        "verification_outcome": "supported",
                        "verification_explanation": "Client confirmed OAuth2 and biometrics.",
                        "supporting_quote": "The client confirmed OAuth2 biometrics.",
                        "supporting_quotes": ["Enable 2FA via hardware keys."],
                        "confidence": 0.99,
                        "needs_human_review": False,
                    }
                ]
            })

    verified = verify_requirements(
        original_text=source,
        domain=Domain.WEB_DEVELOPMENT,
        requirements=[req],
        generator=HallucinatingVerifier(),
    ).requirements[0]

    assert verified.evidence_quote == "Customers can log in with email."
    assert verified.verification_outcome is VerificationOutcome.INSUFFICIENT_EVIDENCE
    assert verified.status is RequirementStatus.UNCLEAR
    assert verified.needs_human_review is True
