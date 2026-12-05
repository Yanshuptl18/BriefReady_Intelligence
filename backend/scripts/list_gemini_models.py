"""List Gemini model IDs available to the configured key without generating content."""

import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv


def main() -> int:
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("GEMINI_API_KEY is not set. Configure backend/.env first.")
        return 2

    api_root = "https://generativelanguage.googleapis.com/v1beta/models"
    next_token = None
    models: list[tuple[str, list[str]]] = []
    try:
        with httpx.Client(timeout=10) as client:
            while True:
                response = client.get(
                    api_root,
                    headers={"x-goog-api-key": api_key},
                    params={"pageToken": next_token} if next_token else None,
                )
                response.raise_for_status()
                body = response.json()
                for model in body.get("models", []):
                    methods = model.get("supportedGenerationMethods", [])
                    if "generateContent" in methods:
                        models.append((model.get("name", "").removeprefix("models/"), methods))
                next_token = body.get("nextPageToken")
                if not next_token:
                    break
    except (httpx.HTTPError, ValueError, KeyError):
        print("Gemini model discovery failed. Check key permissions and network access; details were withheld.")
        return 1

    if not models:
        print("No models with generateContent are available to this key.")
        return 1
    for model_id, _methods in sorted(models):
        print(model_id)
    return 0


if __name__ == "__main__":
    sys.exit(main())
