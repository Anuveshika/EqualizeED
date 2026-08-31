import os
import unittest
from unittest.mock import patch

from app.agents import AGENT_REGISTRY, root_agent
from app.model_armor import sanitize_evidence


class SecurityAndAgentContractsTest(unittest.TestCase):
    def test_production_fails_closed_without_model_armor_template(self):
        with patch.dict(os.environ, {"ENVIRONMENT": "production"}, clear=False):
            os.environ.pop("MODEL_ARMOR_TEMPLATE", None)
            with self.assertRaises(RuntimeError):
                sanitize_evidence("synthetic evidence")

    def test_all_eight_specialists_are_registered(self):
        self.assertEqual(len(AGENT_REGISTRY), 8)
        self.assertEqual(
            set(AGENT_REGISTRY),
            {"need_scout", "inventory_scout", "condition_inspector", "governance_agent",
             "allocation_planner", "repair_coordinator", "logistics_coordinator", "impact_auditor"},
        )

    def test_preapproval_fleet_cannot_run_logistics_or_impact_agents(self):
        names = {agent.name for agent in root_agent.sub_agents}
        self.assertNotIn("logistics_coordinator", names)
        self.assertNotIn("repair_coordinator", names)
        self.assertNotIn("impact_auditor", names)


if __name__ == "__main__":
    unittest.main()
