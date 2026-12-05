"""Keep the automated suite offline even when a developer has backend/.env configured."""

import os

os.environ["ANALYSIS_MODE"] = "fallback"
os.environ["GEMINI_API_KEY"] = ""
