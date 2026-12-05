from enum import Enum


class ExecutionMode(str, Enum):
    AI = "ai"
    FALLBACK = "fallback"
    DEMO = "demo"
