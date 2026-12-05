"""Small deterministic text generator used by adapter and extraction tests."""

import json

class MockTextGenerator:
    def __init__(self, output: str | dict) -> None:
        self.output = json.dumps(output) if isinstance(output, dict) else output
        self.calls = 0
        self.last_request: dict | None = None

    def generate_json(self, **kwargs) -> str:
        self.calls += 1
        self.last_request = kwargs
        return self.output
