from app.core.config import _read_float, _read_int


def test_invalid_numeric_settings_use_safe_defaults(monkeypatch):
    monkeypatch.setenv("TEST_LLM_LIMIT", "not-a-number")

    assert _read_int("TEST_LLM_LIMIT", 1, 0, 2) == 1
    assert _read_float("TEST_LLM_LIMIT", 2.5, 0.1, 20) == 2.5


def test_numeric_settings_are_clamped(monkeypatch):
    monkeypatch.setenv("TEST_LLM_LIMIT", "999")

    assert _read_int("TEST_LLM_LIMIT", 1, 0, 2) == 2
    assert _read_float("TEST_LLM_LIMIT", 2.5, 0.1, 20) == 20
