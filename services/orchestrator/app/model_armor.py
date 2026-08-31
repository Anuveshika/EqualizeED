"""Fail-closed Model Armor boundary for all untrusted evidence sent to Gemini."""
from __future__ import annotations

import os
from functools import lru_cache

from google.api_core.client_options import ClientOptions
from google.cloud import modelarmor_v1


class UnsafeEvidenceError(ValueError):
    pass


@lru_cache(maxsize=1)
def _client() -> modelarmor_v1.ModelArmorClient:
    location = os.getenv("MODEL_ARMOR_LOCATION", "us-central1")
    return modelarmor_v1.ModelArmorClient(
        client_options=ClientOptions(api_endpoint=f"modelarmor.{location}.rep.googleapis.com")
    )


def sanitize_evidence(text: str) -> str:
    """Return approved text or fail closed; never silently bypass in production."""
    template = os.getenv("MODEL_ARMOR_TEMPLATE")
    if not template:
        if os.getenv("ENVIRONMENT", "development") == "production":
            raise RuntimeError("MODEL_ARMOR_TEMPLATE is required in production")
        return text
    response = _client().sanitize_user_prompt(request=modelarmor_v1.SanitizeUserPromptRequest(
        name=template,
        user_prompt_data=modelarmor_v1.DataItem(text=text),
    ))
    state = response.sanitization_result.filter_match_state
    state_name = modelarmor_v1.FilterMatchState(state).name
    if state_name != "NO_MATCH_FOUND":
        raise UnsafeEvidenceError("evidence blocked by the configured security policy")
    return text
