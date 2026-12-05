from typing import Protocol


class TextGenerator(Protocol):
    def generate_json(
        self,
        *,
        system_instruction: str,
        user_message: str,
        response_schema: dict,
        max_output_tokens: int,
    ) -> str: ...


class ProviderFailure(Exception):
    """Safe, categorized provider failure. Never carries request or key values."""

    category = "provider_error"


class ProviderConfigurationError(ProviderFailure):
    category = "configuration"


class ProviderUnavailable(ProviderFailure):
    category = "unavailable"


class ProviderTimeout(ProviderUnavailable):
    category = "timeout"


class ProviderRateLimited(ProviderUnavailable):
    category = "rate_limited"


class InvalidProviderResponse(ProviderFailure):
    category = "invalid_response"
