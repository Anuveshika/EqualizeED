import unittest
from datetime import datetime, timezone

from app.allocation import allocate, eligible
from app.domain import AssetBatch, Condition, Need, Policy


NOW = datetime(2026, 8, 24, tzinfo=timezone.utc)


class AllocationRulesTest(unittest.TestCase):
    def asset(self, **changes):
        values = dict(id="a1", institution_id="school-a", resource_type="laptop", quantity=25,
                      compatible_tags=frozenset({"wifi", "usb-c"}), condition=Condition.GOOD,
                      replacement_value_minor=1_000_000, repair_cost_minor=50_000,
                      distance_km=4.8, available_from=NOW)
        values.update(changes)
        return AssetBatch(**values)

    def need(self, **changes):
        values = dict(id="n1", institution_id="school-b", resource_type="laptop", quantity=18,
                      required_tags=frozenset({"wifi"}), urgency=4, verified_waiting_learners=18,
                      requested_at=NOW)
        values.update(changes)
        return Need(**values)

    def test_allocates_only_requested_quantity(self):
        result = allocate([self.asset()], [self.need()])
        self.assertEqual(result[0].quantity, 18)
        self.assertTrue(result[0].requires_human_approval)

    def test_unsafe_asset_is_ineligible(self):
        ok, reasons = eligible(self.asset(condition=Condition.UNSAFE), self.need(), Policy())
        self.assertFalse(ok)
        self.assertIn("unsafe_condition", reasons)

    def test_missing_compatibility_is_ineligible(self):
        ok, reasons = eligible(self.asset(), self.need(required_tags=frozenset({"cellular"})), Policy())
        self.assertFalse(ok)
        self.assertIn("incompatible_required_tags", reasons)

    def test_expensive_repair_is_ineligible(self):
        ok, reasons = eligible(self.asset(repair_cost_minor=500_000), self.need(), Policy())
        self.assertFalse(ok)
        self.assertIn("repair_cost_exceeds_policy", reasons)

    def test_never_exceeds_verified_learner_demand(self):
        result = allocate([self.asset()], [self.need(quantity=18, verified_waiting_learners=12)])
        self.assertEqual(result[0].quantity, 12)

    def test_same_institution_is_not_a_transfer(self):
        ok, reasons = eligible(self.asset(), self.need(institution_id="school-a"), Policy())
        self.assertFalse(ok)
        self.assertIn("same_institution", reasons)


if __name__ == "__main__":
    unittest.main()
