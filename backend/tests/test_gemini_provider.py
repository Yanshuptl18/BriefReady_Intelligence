import httpx
import pytest

from app.providers.base import (
    InvalidProviderResponse,
    ProviderRateLimited,
    ProviderTimeout,
    ProviderUnavailable,
)
from app.providers.gemini_provider import GeminiTextGenerator


class Response:
    def __init__(self, status_code, body=None, headers=None):
        self.status_code = status_code
        self._body = body or {}
        self.headers = headers or {}

    def json(self):
        return self._body


class Client:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def post(self, url, **kwargs):
        self.calls.append((url, kwargs))
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def make_generator(client, *, retries=0, delays=None):
    return GeminiTextGenerator(
        api_key="secret-test-key",
        model_id="verified-test-model",
        timeout_seconds=1,
        max_retries=retries,
        max_backoff_seconds=5,
        client_factory=lambda **_kwargs: client,
        sleep=(delays if delays is not None else []).append,
        random_value=lambda: 0,
    )


def success_response(text='{"ok":true}'):
    return Response(200, {"candidates": [{"content": {"parts": [{"text": text}]}}]})


def test_gemini_adapter_sends_structured_json_request_without_leaking_key_in_url():
    client = Client([success_response()])
    generator = make_generator(client)

    result = generator.generate_json(
        system_instruction="Extract facts.",
        user_message='{"original_client_message":"Build a site."}',
        response_schema={"type": "object"},
        max_output_tokens=256,
    )

    assert result == '{"ok":true}'
    url, request = client.calls[0]
    assert "secret-test-key" not in url
    assert request["headers"]["x-goog-api-key"] == "secret-test-key"
    assert request["json"]["generationConfig"]["responseMimeType"] == "application/json"
    assert request["json"]["generationConfig"]["maxOutputTokens"] == 256


@pytest.mark.parametrize("status", [500, 503])
def test_server_errors_retry_once_then_succeed(status):
    client = Client([Response(status), success_response()])
    generator = make_generator(client, retries=1)

    assert generator.generate_json(
        system_instruction="",
        user_message="{}",
        response_schema={},
        max_output_tokens=256,
    ) == '{"ok":true}'
    assert len(client.calls) == 2


def test_429_respects_retry_after_then_uses_bounded_retry():
    client = Client([Response(429, headers={"Retry-After": "2"}), success_response()])
    delays = []
    generator = make_generator(client, retries=1, delays=delays)

    generator.generate_json(
        system_instruction="",
        user_message="{}",
        response_schema={},
        max_output_tokens=256,
    )

    assert delays == [2.0]
    assert len(client.calls) == 2


def test_long_retry_after_fails_over_without_retrying_early():
    client = Client([Response(429, headers={"Retry-After": "30"})])
    generator = make_generator(client, retries=1)

    with pytest.raises(ProviderRateLimited):
        generator.generate_json(
            system_instruction="",
            user_message="{}",
            response_schema={},
            max_output_tokens=256,
        )
    assert len(client.calls) == 1


def test_timeout_is_reported_as_safe_provider_error():
    client = Client([httpx.ReadTimeout("private diagnostic")])
    generator = make_generator(client)

    with pytest.raises(ProviderTimeout) as error:
        generator.generate_json(
            system_instruction="",
            user_message="{}",
            response_schema={},
            max_output_tokens=256,
        )
    assert "private diagnostic" not in str(error.value)


def test_network_failure_is_reported_as_safe_provider_error():
    client = Client([httpx.ConnectError("private diagnostic")])
    generator = make_generator(client)

    with pytest.raises(ProviderUnavailable) as error:
        generator.generate_json(
            system_instruction="",
            user_message="{}",
            response_schema={},
            max_output_tokens=256,
        )
    assert "private diagnostic" not in str(error.value)


def test_malformed_provider_response_is_rejected():
    client = Client([Response(200, {"candidates": []})])
    generator = make_generator(client)

    with pytest.raises(InvalidProviderResponse):
        generator.generate_json(
            system_instruction="",
            user_message="{}",
            response_schema={},
            max_output_tokens=256,
        )
