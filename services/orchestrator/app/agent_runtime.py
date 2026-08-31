"""Bounded Google ADK execution used by the governed HTTP tool service."""
from __future__ import annotations

import json
from uuid import uuid4

from google.adk.runners import InMemoryRunner

from .agents import need_scout


async def interpret_need(text: str) -> str:
    """Run the ADK Need Scout without producing eligibility or recipient decisions."""
    prompt = (
        "Normalize the supplied synthetic note. "
        "Extract only resource type, requested quantity, compatibility requirements, "
        "institutional context, missing evidence, and uncertainty from the supplied synthetic note. "
        "Never rank people or institutions, never decide eligibility, and never choose a recipient. "
        "Return only valid JSON with keys resource_type, quantity, compatibility, missing_evidence, "
        f"and uncertainty.\n\nSynthetic note:\n{text}"
    )
    async with InMemoryRunner(agent=need_scout, app_name="equalizeed_need_scout") as runner:
        events = await runner.run_debug(
            prompt,
            user_id="governed-api",
            session_id=str(uuid4()),
            quiet=True,
        )
    for event in reversed(events):
        if event.author != need_scout.name or not event.is_final_response() or not event.content:
            continue
        raw = "".join(part.text or "" for part in (event.content.parts or []))
        if not raw:
            continue
        start, end = raw.find("{"), raw.rfind("}")
        if start < 0 or end < start:
            raise ValueError("ADK Need Scout did not return JSON")
        return json.dumps(json.loads(raw[start:end + 1]))
    raise RuntimeError("ADK Need Scout produced no final response")
