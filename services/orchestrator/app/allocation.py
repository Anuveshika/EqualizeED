"""Auditable allocation rules. No model output is accepted as an eligibility signal."""
from __future__ import annotations

from .domain import Allocation, AssetBatch, Condition, Need, Policy

RULE_VERSION = "2026-08-24.1"
CONDITION_SCORE = {Condition.EXCELLENT: 20, Condition.GOOD: 15, Condition.REPAIRABLE: 5}


def eligible(asset: AssetBatch, need: Need, policy: Policy) -> tuple[bool, tuple[str, ...]]:
    failures: list[str] = []
    if asset.resource_type != need.resource_type:
        failures.append("resource_type_mismatch")
    if asset.institution_id == need.institution_id:
        failures.append("same_institution")
    if not need.required_tags.issubset(asset.compatible_tags):
        failures.append("incompatible_required_tags")
    if asset.condition == Condition.UNSAFE:
        failures.append("unsafe_condition")
    if asset.distance_km > policy.max_distance_km:
        failures.append("outside_distance_policy")
    if asset.replacement_value_minor <= 0:
        failures.append("missing_replacement_value")
    elif asset.repair_cost_minor / asset.replacement_value_minor > policy.max_repair_ratio:
        failures.append("repair_cost_exceeds_policy")
    if asset.quantity <= 0 or need.quantity <= 0 or need.verified_waiting_learners <= 0:
        failures.append("invalid_or_unverified_quantity")
    return not failures, tuple(failures)


def score(asset: AssetBatch, need: Need) -> int:
    """Integer score with a published, stable tie-break; higher is better."""
    urgency = min(max(need.urgency, 0), 5) * 10
    condition = CONDITION_SCORE.get(asset.condition, 0)
    distance = max(0, 20 - round(asset.distance_km))
    completeness = 10 if asset.quantity >= need.quantity else 5
    return urgency + condition + distance + completeness


def allocate(assets: list[AssetBatch], needs: list[Need], policy: Policy = Policy()) -> list[Allocation]:
    candidates: list[tuple[int, str, str, AssetBatch, Need]] = []
    for asset in assets:
        for need in needs:
            ok, _ = eligible(asset, need, policy)
            if ok:
                candidates.append((-score(asset, need), need.requested_at.isoformat(), asset.id, asset, need))
    candidates.sort(key=lambda row: (row[0], row[1], row[2], row[4].id))

    remaining_assets = {a.id: a.quantity for a in assets}
    remaining_needs = {n.id: min(n.quantity, n.verified_waiting_learners) for n in needs}
    result: list[Allocation] = []
    for negative_score, _, _, asset, need in candidates:
        quantity = min(remaining_assets[asset.id], remaining_needs[need.id])
        if quantity <= 0:
            continue
        result.append(Allocation(
            asset_id=asset.id,
            need_id=need.id,
            quantity=quantity,
            score=-negative_score,
            reasons=("eligible", "compatible", "policy_passed", "deterministic_rank"),
            rule_version=RULE_VERSION,
        ))
        remaining_assets[asset.id] -= quantity
        remaining_needs[need.id] -= quantity
    return result
