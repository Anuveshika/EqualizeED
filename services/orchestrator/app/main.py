from __future__ import annotations

import base64
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from pydantic import BaseModel, Field

from .agent_runtime import interpret_need
from .agents import AGENT_REGISTRY
from .allocation import allocate
from .domain import AssetBatch, Condition, Need, Policy
from .model_armor import UnsafeEvidenceError, sanitize_evidence
from .observability import TRACER, audit
from .state import CaseNotFound, InvalidTransition, StateConflict, get_state_store

app = FastAPI(title="EqualizeED Governed Agent Gateway", version="0.3.0")


@dataclass(frozen=True)
class Actor:
    role: str
    institution_id: str


class AllocationRequest(BaseModel):
    assets: list[dict]
    needs: list[dict]
    idempotency_key: str = Field(min_length=8, max_length=128)


class EvidenceRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20_000)


class CommandRequest(BaseModel):
    event_id: str = Field(min_length=8, max_length=128)
    note: str = Field(default="", max_length=500)


class ApprovalRequest(CommandRequest):
    attested: bool


class AuditRequest(CommandRequest):
    learners_supported: int = Field(ge=0, le=1_000_000)
    replacement_spending_avoided_minor: int = Field(ge=0)
    repair_cost_minor: int = Field(ge=0)
    ewaste_avoided_kg: float = Field(ge=0)


def require_actor(
    x_equalizeed_role: str = Header(default="viewer"),
    x_equalizeed_institution: str = Header(default="demo-network"),
) -> Actor:
    if x_equalizeed_role not in {"planner", "institution_admin", "auditor", "viewer"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="unknown role")
    return Actor(role=x_equalizeed_role, institution_id=x_equalizeed_institution)


def require_role(actor: Actor, allowed: set[str]) -> None:
    if actor.role not in allowed:
        raise HTTPException(status_code=403, detail=f"one of {sorted(allowed)} roles required")


def case_or_404(case_id: str) -> dict:
    try:
        return get_state_store().get_case(case_id)
    except CaseNotFound as exc:
        raise HTTPException(404, "case not found") from exc


def ensure_participant(case: dict, actor: Actor) -> None:
    if actor.role in {"planner", "auditor"}:
        return
    if actor.institution_id not in case.get("participant_institution_ids", []):
        raise HTTPException(403, "institution is not a participant in this case")


def transition(case_id: str, body: CommandRequest, actor: Actor,
               expected: str, target: str, roles: set[str], metadata: dict | None = None) -> dict:
    require_role(actor, roles)
    case = case_or_404(case_id)
    ensure_participant(case, actor)
    try:
        updated = get_state_store().transition_case(
            case_id, body.event_id, expected, target,
            {"role": actor.role, "institution_id": actor.institution_id},
            {"note": body.note, **(metadata or {})},
        )
    except InvalidTransition as exc:
        raise HTTPException(409, str(exc)) from exc
    audit("case_transition", case_id=case_id, from_state=expected, to_state=target,
          actor_role=actor.role, actor_institution=actor.institution_id)
    return updated


@app.middleware("http")
async def observed_request(request: Request, call_next):
    with TRACER.start_as_current_span(f"{request.method} {request.url.path}") as span:
        span.set_attribute("http.request.method", request.method)
        span.set_attribute("url.path", request.url.path)
        response = await call_next(request)
        span.set_attribute("http.response.status_code", response.status_code)
        return response


@app.get("/healthz")
def health() -> dict:
    return {
        "status": "ok",
        "service": "equalizeed-agent-gateway",
        "version": app.version,
        "project": os.getenv("GOOGLE_CLOUD_PROJECT", "local"),
        "state_backend": os.getenv("STATE_BACKEND", "memory"),
        "model": os.getenv("GEMINI_MODEL", "gemini-3.5-flash"),
    }


@app.get("/v1/agents")
def registry(_: Actor = Depends(require_actor)) -> dict:
    return {"agents": AGENT_REGISTRY, "framework": "Google ADK", "fleet_version": "0.3.0"}


@app.post("/v1/evidence:sanitize")
def sanitize(body: EvidenceRequest, actor: Actor = Depends(require_actor)) -> dict:
    require_role(actor, {"planner", "institution_admin"})
    try:
        approved = sanitize_evidence(body.text)
    except UnsafeEvidenceError as exc:
        audit("evidence_blocked", actor_role=actor.role)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail="security boundary unavailable") from exc
    audit("evidence_sanitized", characters=len(approved), actor_role=actor.role)
    return {"accepted": True, "characters": len(approved)}


@app.post("/v1/agent:interpret-need")
async def run_need_scout(body: EvidenceRequest, actor: Actor = Depends(require_actor)) -> dict:
    require_role(actor, {"planner", "institution_admin"})
    try:
        approved = sanitize_evidence(body.text)
        result = await interpret_need(approved)
    except UnsafeEvidenceError as exc:
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:
        audit("gemini_call_failed", error_type=type(exc).__name__)
        raise HTTPException(503, "Gemini interpretation unavailable") from exc
    audit("gemini_need_interpreted", model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash"))
    return {
        "agent": "need_scout",
        "framework": "Google ADK fleet",
        "model": os.getenv("GEMINI_MODEL", "gemini-3.5-flash"),
        "result": json.loads(result),
        "decision_boundary": "No eligibility, ranking, or recipient decision was made by the model.",
    }


@app.post("/v1/allocations:propose")
def propose(body: AllocationRequest, actor: Actor = Depends(require_actor)) -> dict:
    require_role(actor, {"planner", "institution_admin"})
    assets = [AssetBatch(
        id=a["id"], institution_id=a["institution_id"], resource_type=a["resource_type"],
        quantity=int(a["quantity"]), compatible_tags=frozenset(a["compatible_tags"]),
        condition=Condition(a["condition"]), replacement_value_minor=int(a["replacement_value_minor"]),
        repair_cost_minor=int(a["repair_cost_minor"]), distance_km=float(a["distance_km"]),
        available_from=datetime.fromisoformat(a["available_from"]),
    ) for a in body.assets]
    needs = [Need(
        id=n["id"], institution_id=n["institution_id"], resource_type=n["resource_type"],
        quantity=int(n["quantity"]), required_tags=frozenset(n["required_tags"]), urgency=int(n["urgency"]),
        verified_waiting_learners=int(n["verified_waiting_learners"]), requested_at=datetime.fromisoformat(n["requested_at"]),
    ) for n in body.needs]
    results = allocate(assets, needs, Policy())
    asset_map = {asset.id: asset for asset in assets}
    need_map = {need.id: need for need in needs}
    participants = sorted({institution for result in results for institution in (
        asset_map[result.asset_id].institution_id, need_map[result.need_id].institution_id
    )})
    created_at = datetime.now(timezone.utc).isoformat()
    response = {
        "case_id": str(uuid4()),
        "state": "AWAITING_HUMAN_APPROVAL",
        "idempotency_key": body.idempotency_key,
        "participant_institution_ids": participants,
        "allocations": [{**r.__dict__, "reasons": list(r.reasons)} for r in results],
        "events": [],
        "created_at": created_at,
        "updated_at": created_at,
        "disclaimer": "Proposal only. No asset, inventory, logistics, or financial state was mutated.",
    }
    try:
        stored = get_state_store().put_proposal(body.idempotency_key, body.model_dump(mode="json"), response)
    except StateConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    audit("allocation_proposed", case_id=stored["case_id"], allocations=len(results),
          rule_version=results[0].rule_version if results else "none")
    return stored


@app.get("/v1/cases/{case_id}")
def get_case(case_id: str, actor: Actor = Depends(require_actor)) -> dict:
    case = case_or_404(case_id)
    ensure_participant(case, actor)
    return case


@app.post("/v1/cases/{case_id}:approve")
def approve(case_id: str, body: ApprovalRequest, actor: Actor = Depends(require_actor)) -> dict:
    if not body.attested:
        raise HTTPException(422, "authorized human attestation is required")
    return transition(case_id, body, actor, "AWAITING_HUMAN_APPROVAL", "APPROVED",
                      {"institution_admin"}, {"attested": True})


@app.post("/v1/cases/{case_id}:dispatch")
def dispatch(case_id: str, body: CommandRequest, actor: Actor = Depends(require_actor)) -> dict:
    return transition(case_id, body, actor, "APPROVED", "IN_TRANSIT", {"planner"})


@app.post("/v1/cases/{case_id}:receive")
def receive(case_id: str, body: CommandRequest, actor: Actor = Depends(require_actor)) -> dict:
    return transition(case_id, body, actor, "IN_TRANSIT", "RECEIVED", {"institution_admin"})


@app.post("/v1/cases/{case_id}:activate")
def activate(case_id: str, body: CommandRequest, actor: Actor = Depends(require_actor)) -> dict:
    return transition(case_id, body, actor, "RECEIVED", "ACTIVATED", {"institution_admin"})


@app.post("/v1/cases/{case_id}:audit")
def complete_audit(case_id: str, body: AuditRequest, actor: Actor = Depends(require_actor)) -> dict:
    metrics = body.model_dump(exclude={"event_id", "note"})
    metrics["provenance"] = "authorized receipt and activation records"
    return transition(case_id, body, actor, "ACTIVATED", "AUDITED", {"auditor"}, metrics)


@app.post("/events/pubsub", status_code=204)
async def pubsub_event(request: Request) -> None:
    envelope = await request.json()
    try:
        payload = json.loads(base64.b64decode(envelope["message"]["data"]).decode())
        message_id = envelope["message"]["messageId"]
    except (KeyError, ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(400, "invalid Pub/Sub envelope") from exc
    accepted = get_state_store().accept_event(message_id, payload)
    audit("pubsub_event", message_id=message_id, accepted=accepted,
          event_type=payload.get("event_type", "unknown"))
