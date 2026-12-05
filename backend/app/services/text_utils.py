"""Small text helpers shared by local fallback and client-facing output builders."""


def truncate_at_word_boundary(value: str, max_chars: int, *, ellipsis: bool = False) -> str:
    """Bound display text without cutting a word or leaving dangling punctuation."""
    if max_chars <= 0:
        return ""
    if len(value) <= max_chars:
        return value

    prefix = value[:max_chars]
    if max_chars < len(value) and _is_word_char(prefix[-1]) and _is_word_char(value[max_chars]):
        prefix = prefix[:prefix.rfind(" ")]
    result = prefix.rstrip().rstrip(",;:—–-").rstrip()
    if not result:
        return ""
    return f"{result}…" if ellipsis else result


def _is_word_char(char: str) -> bool:
    return char.isalnum() or char == "_"
