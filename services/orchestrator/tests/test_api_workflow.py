import unittest

from fastapi.testclient import TestClient

from app.main import app
from app.state import get_state_store


class ApiWorkflowTest(unittest.TestCase):
    def setUp(self):
        get_state_store.cache_clear()
        self.client = TestClient(app)
        self.payload = {
            "idempotency_key": "workflow-test-0001",
            "assets": [{
                "id": "asset-1", "institution_id": "school-a", "resource_type": "laptop",
                "quantity": 10, "compatible_tags": ["wifi"], "condition": "good",
                "replacement_value_minor": 100000, "repair_cost_minor": 1000,
                "distance_km": 5, "available_from": "2026-08-31T00:00:00+00:00",
            }],
            "needs": [{
                "id": "need-1", "institution_id": "school-b", "resource_type": "laptop",
                "quantity": 4, "required_tags": ["wifi"], "urgency": 4,
                "verified_waiting_learners": 4, "requested_at": "2026-08-31T00:00:00+00:00",
            }],
        }

    def headers(self, role, institution="demo-network"):
        return {"X-EqualizeED-Role": role, "X-EqualizeED-Institution": institution}

    def test_proposal_requires_human_before_dispatch(self):
        proposal = self.client.post(
            "/v1/allocations:propose", json=self.payload,
            headers=self.headers("planner"),
        ).json()
        case_id = proposal["case_id"]
        premature = self.client.post(
            f"/v1/cases/{case_id}:dispatch", json={"event_id": "dispatch-0001"},
            headers=self.headers("planner"),
        )
        self.assertEqual(premature.status_code, 409)
        approved = self.client.post(
            f"/v1/cases/{case_id}:approve",
            json={"event_id": "approval-0001", "attested": True},
            headers=self.headers("institution_admin", "school-b"),
        )
        self.assertEqual(approved.status_code, 200)
        self.assertEqual(approved.json()["state"], "APPROVED")

    def test_nonparticipant_cannot_approve(self):
        payload = {**self.payload, "idempotency_key": "workflow-test-0002"}
        proposal = self.client.post(
            "/v1/allocations:propose", json=payload,
            headers=self.headers("planner"),
        ).json()
        response = self.client.post(
            f"/v1/cases/{proposal['case_id']}:approve",
            json={"event_id": "approval-0002", "attested": True},
            headers=self.headers("institution_admin", "school-x"),
        )
        self.assertEqual(response.status_code, 403)

    def test_human_attestation_is_required(self):
        payload = {**self.payload, "idempotency_key": "workflow-test-0003"}
        proposal = self.client.post(
            "/v1/allocations:propose", json=payload,
            headers=self.headers("planner"),
        ).json()
        response = self.client.post(
            f"/v1/cases/{proposal['case_id']}:approve",
            json={"event_id": "approval-0003", "attested": False},
            headers=self.headers("institution_admin", "school-b"),
        )
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
