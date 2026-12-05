from enum import Enum


class ExecutionMode(str, Enum):
    AI = "ai"
    FALLBACK = "fallback"
    DEMO = "demo"


class VerificationMode(str, Enum):
    SEMANTIC = "semantic"
    DETERMINISTIC = "deterministic"
    HYBRID = "hybrid"
    DEMO = "demo"
