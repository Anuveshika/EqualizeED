import unittest

from app.state import InvalidTransition, MemoryStateStore, StateConflict


class IdempotencyTest(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStateStore()

    def test_replay_returns_original_response(self):
        first = self.store.put_proposal("key-12345678", {"quantity": 18}, {"case_id": "case-1"})
        replay = self.store.put_proposal("key-12345678", {"quantity": 18}, {"case_id": "case-2"})
        self.assertEqual(first, replay)
        self.assertEqual(replay["case_id"], "case-1")

    def test_reused_key_with_different_request_conflicts(self):
        self.store.put_proposal("key-12345678", {"quantity": 18}, {"case_id": "case-1"})
        with self.assertRaises(StateConflict):
            self.store.put_proposal("key-12345678", {"quantity": 19}, {"case_id": "case-2"})

    def test_pubsub_message_is_processed_once(self):
        self.assertTrue(self.store.accept_event("message-1", {"case": "a"}))
        self.assertFalse(self.store.accept_event("message-1", {"case": "a"}))

    def test_case_transition_is_idempotent_and_audited(self):
        self.store.put_proposal(
            "key-12345678", {"quantity": 18},
            {"case_id": "case-1", "state": "AWAITING_HUMAN_APPROVAL", "events": []},
        )
        actor = {"role": "institution_admin", "institution_id": "school-b"}
        first = self.store.transition_case(
            "case-1", "approval-123", "AWAITING_HUMAN_APPROVAL", "APPROVED",
            actor, {"attested": True},
        )
        replay = self.store.transition_case(
            "case-1", "approval-123", "AWAITING_HUMAN_APPROVAL", "APPROVED",
            actor, {"attested": True},
        )
        self.assertEqual(first, replay)
        self.assertEqual(first["state"], "APPROVED")
        self.assertEqual(len(first["events"]), 1)

    def test_case_transition_enforces_expected_state(self):
        self.store.put_proposal(
            "key-12345678", {"quantity": 18},
            {"case_id": "case-1", "state": "AWAITING_HUMAN_APPROVAL", "events": []},
        )
        with self.assertRaises(InvalidTransition):
            self.store.transition_case(
                "case-1", "dispatch-123", "APPROVED", "IN_TRANSIT",
                {"role": "planner", "institution_id": "network"}, {},
            )


if __name__ == "__main__":
    unittest.main()
