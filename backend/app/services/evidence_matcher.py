"""Literal and safe-normalization quote matching; never treats paraphrases as quotes."""

import re

from app.schemas.evidence import EvidenceQuoteMatch
from app.schemas.requirement import EvidenceMatchType, SourceSpan


_MULTI_SPAN_SPLIT = re.compile(r"\s*(?:\|\||\.\.\.|…)\s*")


def match_evidence_quote(original_text: str, quote: str | None) -> EvidenceQuoteMatch:
    if not quote or not quote.strip():
        return EvidenceQuoteMatch(
            quote=quote,
            exact_match=False,
            normalized_match=False,
            validation_message="No supporting quote was provided.",
        )

    start = original_text.find(quote)
    if start >= 0:
        return EvidenceQuoteMatch(
            quote=quote,
            exact_match=True,
            normalized_match=False,
            evidence_start=start,
            evidence_end=start + len(quote),
            validation_message="Exact quote found in the original message.",
        )

    source_normalized, source_starts, source_ends = _collapse_whitespace(original_text)
    quote_normalized, _, _ = _collapse_whitespace(quote)
    position = source_normalized.find(quote_normalized)

    # Case-insensitive matching is restricted to ASCII quotes. This avoids Unicode
    # case-fold expansions changing evidence boundaries or meaning.
    if position < 0 and quote_normalized.isascii():
        source_ascii_folded = _ascii_lower(source_normalized)
        quote_ascii_folded = _ascii_lower(quote_normalized)
        position = source_ascii_folded.find(quote_ascii_folded)

    if position >= 0 and quote_normalized:
        start = source_starts[position]
        end = source_ends[position + len(quote_normalized) - 1]
        return EvidenceQuoteMatch(
            quote=quote,
            exact_match=False,
            normalized_match=True,
            evidence_start=start,
            evidence_end=end,
            validation_message=(
                "Quote matched after safe whitespace or ASCII case normalization; "
                "display the source substring at the returned offsets."
            ),
        )

    return EvidenceQuoteMatch(
        quote=quote,
        exact_match=False,
        normalized_match=False,
        validation_message="Quote was not found in the original message; it is not verified evidence.",
    )


def source_substring(original_text: str, match: EvidenceQuoteMatch) -> str | None:
    if not match.found or match.evidence_start is None or match.evidence_end is None:
        return None
    return original_text[match.evidence_start : match.evidence_end]


def _collapse_whitespace(text: str) -> tuple[str, list[int], list[int]]:
    chars: list[str] = []
    starts: list[int] = []
    ends: list[int] = []
    for index, char in enumerate(text):
        if char.isspace():
            if not chars or chars[-1] == " ":
                if chars and chars[-1] == " ":
                    ends[-1] = index + 1
                continue
            chars.append(" ")
            starts.append(index)
            ends.append(index + 1)
        else:
            chars.append(char)
            starts.append(index)
            ends.append(index + 1)
    while chars and chars[0] == " ":
        chars.pop(0)
        starts.pop(0)
        ends.pop(0)
    while chars and chars[-1] == " ":
        chars.pop()
        starts.pop()
        ends.pop()
    return "".join(chars), starts, ends


def _ascii_lower(value: str) -> str:
    return "".join(chr(ord(char) + 32) if "A" <= char <= "Z" else char for char in value)


def _match_to_span(original_text: str, match: EvidenceQuoteMatch) -> SourceSpan | None:
    if not match.found or match.evidence_start is None or match.evidence_end is None:
        return None
    excerpt = original_text[match.evidence_start : match.evidence_end]
    if not excerpt:
        return None
    return SourceSpan(
        start=match.evidence_start,
        end=match.evidence_end,
        quote=excerpt,
        match_type=EvidenceMatchType.EXACT if match.exact_match else EvidenceMatchType.NORMALIZED,
    )


def merge_source_spans(spans: list[SourceSpan]) -> list[SourceSpan]:
    """Deduplicate identical spans and return ordered normalized source ranges."""
    unique: list[SourceSpan] = []
    seen: set[tuple[int, int]] = set()
    for span in sorted(spans, key=lambda item: (item.start, item.end)):
        if span.end <= span.start:
            continue
        key = (span.start, span.end)
        if key in seen:
            continue
        seen.add(key)
        unique.append(span)
    return unique


def match_evidence_spans(original_text: str, quotes: list[str] | str | None) -> list[SourceSpan]:
    """Return ordered exact or normalized source spans for single or delimited multi-part quotes."""
    if not original_text or not quotes:
        return []
    candidates = [quotes] if isinstance(quotes, str) else [item for item in quotes if item and item.strip()]
    spans: list[SourceSpan] = []
    for candidate in candidates:
        single = _match_to_span(original_text, match_evidence_quote(original_text, candidate))
        if single is not None:
            spans.append(single)
            continue
        parts = [part.strip() for part in _MULTI_SPAN_SPLIT.split(candidate) if part and part.strip()]
        if len(parts) < 2 or any(len(part) < 6 or len(part.split()) < 2 for part in parts):
            continue
        part_spans = [
            span for part in parts if (span := _match_to_span(original_text, match_evidence_quote(original_text, part))) is not None
        ]
        if len(part_spans) == len(parts):
            spans.extend(part_spans)
    return merge_source_spans(spans)
