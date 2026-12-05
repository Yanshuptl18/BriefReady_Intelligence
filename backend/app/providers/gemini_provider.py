"""Gemini REST adapter. Provider-specific HTTP details stay inside this module."""

import random
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Callable

import httpx

from app.providers.base import (
    InvalidProviderResponse,
    ProviderConfigurationError,
    ProviderFailure,
    ProviderRateLimited,
    ProviderTimeout,
    ProviderUnavailable,
)

GEMINI_API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"


class GeminiTextGenerator:
    def __init__(
        self,
        *,
        api_key: str,
        model_id: str,
        timeout_seconds: float = 20,
        max_retries: int = 1,
        max_backoff_seconds: float = 8,
        client_factory: Callable = httpx.Client,
        sleep: Callable[[float], None] = time.sleep,
        random_value: Callable[[], float] = random.random,
    ) -> None:
        self._api_key = api_key
        self._model_id = model_id
        self._timeout_seconds = timeout_seconds
        self._max_retries = max(0, min(max_retries, 2))
        self._max_backoff_seconds = max(0, max_backoff_seconds)
        self._client_factory = client_factory
        self._sleep = sleep
        self._random_value = random_value

    def generate_json(
        self,
        *,
        system_instruction: str,
        user_message: str,
        response_schema: dict,
        max_output_tokens: int,
    ) -> str:
        if not self._api_key:
            raise ProviderConfigurationError("Gemini is not configured.")
        if not self._model_id:
            raise ProviderConfigurationError("Gemini model is not configured.")

        url = f"{GEMINI_API_ROOT}/{self._model_id}:generateContent"
        payload = {
            "systemInstruction": {"parts": [{"text": system_instruction}]},
            "contents": [{"role": "user", "parts": [{"text": user_message}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseJsonSchema": response_schema,
                "maxOutputTokens": max_output_tokens,
                "temperature": 0,
            },
        }
        try:
            with self._client_factory(timeout=self._timeout_seconds) as client:
                return self._request_with_retry(client, url, payload)
        except (ProviderFailure, ProviderUnavailable):
            raise
        except httpx.TimeoutException as exc:
            raise ProviderTimeout("Gemini request timed out.") from exc
        except httpx.RequestError as exc:
            raise ProviderUnavailable("Gemini could not be reached.") from exc

    def _request_with_retry(self, client: httpx.Client, url: str, payload: dict) -> str:
        for attempt in range(self._max_retries + 1):
            try:
                response = client.post(
                    url,
                    headers={"x-goog-api-key": self._api_key},
                    json=payload,
                )
            except httpx.TimeoutException as exc:
                if self._wait_before_retry(attempt, None):
                    continue
                raise ProviderTimeout("Gemini request timed out.") from exc
            except httpx.RequestError as exc:
                if self._wait_before_retry(attempt, None):
                    continue
                raise ProviderUnavailable("Gemini could not be reached.") from exc

            if response.status_code in (429, 500, 502, 503, 504):
                retry_after = response.headers.get("Retry-After")
                if self._wait_before_retry(attempt, retry_after):
                    continue
                if response.status_code == 429:
                    raise ProviderRateLimited("Gemini rate limit reached.")
                raise ProviderUnavailable("Gemini is temporarily unavailable.")
            if response.status_code in (401, 403):
                raise ProviderConfigurationError("Gemini credentials were rejected.")
            if response.status_code >= 400:
                raise ProviderFailure("Gemini rejected the generation request.")

            try:
                body = response.json()
                text = body["candidates"][0]["content"]["parts"][0]["text"]
                if not isinstance(text, str) or not text.strip():
                    raise ValueError("empty model response")
                return text
            except (ValueError, KeyError, IndexError, TypeError) as exc:
                raise InvalidProviderResponse("Gemini returned an invalid response shape.") from exc

        raise ProviderUnavailable("Gemini is temporarily unavailable.")

    def _wait_before_retry(self, attempt: int, retry_after_header: str | None) -> bool:
        if attempt >= self._max_retries:
            return False
        retry_after = _retry_after_seconds(retry_after_header)
        if retry_after is not None:
            # Do not retry earlier than the server asks. If its delay is too long,
            # fail over immediately instead of blocking the local workflow.
            if retry_after > self._max_backoff_seconds:
                return False
            delay = retry_after
        else:
            jitter = self._random_value() * 0.25
            delay = min(self._max_backoff_seconds, (0.5 * (2**attempt)) + jitter)
        self._sleep(delay)
        return True


def _retry_after_seconds(value: str | None) -> float | None:
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        try:
            parsed = parsedate_to_datetime(value)
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return max(0.0, (parsed - datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            return None
