"""Google ADK fleet: Gemini interprets and plans; tools remain bounded and governed."""
import os

from google.adk.agents import Agent, SequentialAgent
from google.adk.agents.callback_context import CallbackContext
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.tools.preload_memory_tool import PreloadMemoryTool
from google.genai import types

os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "true")
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "global")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")


def model() -> Gemini:
    return Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3))


async def persist_sanitized_case_memory(callback_context: CallbackContext) -> None:
    """Persist the pre-sanitized case session to Agent Runtime Memory Bank."""
    await callback_context.add_session_to_memory()

need_scout = Agent(
    name="need_scout", model=model(),
    instruction=("Extract requested resource type, quantity, compatibility requirements and missing evidence. "
                 "Never rank people or institutions. When asked for structured output, return only valid JSON."),
    output_key="normalized_need",
    tools=[PreloadMemoryTool()],
)
inventory_scout = Agent(
    name="inventory_scout", model=model(),
    instruction="Normalize inventory evidence into candidate asset facts. Do not claim eligibility or choose a recipient.",
    output_key="normalized_inventory",
)
condition_inspector = Agent(
    name="condition_inspector", model=model(),
    instruction="Interpret supplied photographs and inspection notes. Report observations, confidence and required human checks. Never certify electrical safety.",
    output_key="condition_report",
)
governance_agent = Agent(
    name="governance_agent", model=model(),
    instruction="Explain applicable institutional policies and identify required approvals. Never bypass an approval or mutate inventory.",
    output_key="governance_report",
)
allocation_planner = Agent(
    name="allocation_planner", model=model(),
    instruction="Summarize the deterministic allocation engine result. Do not alter scores, eligibility, quantities or tie-breaks.",
    output_key="allocation_explanation",
    after_agent_callback=persist_sanitized_case_memory,
)
repair_coordinator = Agent(
    name="repair_coordinator", model=model(),
    instruction="Prepare a supervised repair work-order draft for repairable items. Never mark work safe or complete without a qualified approver.",
    output_key="repair_plan",
)
logistics_coordinator = Agent(
    name="logistics_coordinator", model=model(),
    instruction="Draft collection, chain-of-custody and handover steps after approval. Never book or transfer before the approval event.",
    output_key="logistics_plan",
)
impact_auditor = Agent(
    name="impact_auditor", model=model(),
    instruction="Reconcile receipt and activation evidence. Only report measured values derived from signed records; label estimates.",
    output_key="audit_report",
)

root_agent = SequentialAgent(
    name="equalizeed_fleet",
    description="Governed cross-institutional resource redistribution fleet",
    sub_agents=[need_scout, inventory_scout, condition_inspector, governance_agent, allocation_planner],
)

adk_app = App(name="app", root_agent=root_agent)

# These lifecycle stages are selected by deterministic case state after approval/receipt.
# Keeping them outside root_agent prevents a model from crossing the approval boundary.
post_approval_agent = SequentialAgent(
    name="post_approval_fleet",
    description="Approved repair and logistics coordination",
    sub_agents=[repair_coordinator, logistics_coordinator],
)
audit_agent = SequentialAgent(
    name="audit_fleet",
    description="Receipt, activation and measured-impact verification",
    sub_agents=[impact_auditor],
)

ADK_APPS_BY_CASE_STATE = {
    "REPORTED": adk_app,
    "APPROVED": App(name="post_approval", root_agent=post_approval_agent),
    "RECEIVED": App(name="audit", root_agent=audit_agent),
}

AGENT_REGISTRY = {
    agent.name: {"version": "0.3.0", "owner": "equalizeed", "model": MODEL, "status": "approved"}
    for agent in [need_scout, inventory_scout, condition_inspector, governance_agent, allocation_planner,
                  repair_coordinator, logistics_coordinator, impact_auditor]
}
