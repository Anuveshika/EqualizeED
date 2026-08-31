"""Idempotent durable state adapters for local development and Firestore production."""
from __future__ import annotations

import copy
import hashlib
import json
import os
import threading
from datetime import datetime, timezone
from functools import lru_cache
from typing import Any, Protocol


class StateConflict(ValueError):
    pass


class CaseNotFound(KeyError):
    pass


class InvalidTransition(ValueError):
    pass


def _digest(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _event(event_id: str, from_state: str, to_state: str, actor: dict[str, str],
           metadata: dict[str, Any]) -> dict[str, Any]:
    return {
        "event_id": event_id,
        "from_state": from_state,
        "to_state": to_state,
        "actor": actor,
        "metadata": metadata,
        "occurred_at": _now(),
    }


class StateStore(Protocol):
    def put_proposal(self, key: str, request: dict[str, Any], response: dict[str, Any]) -> dict[str, Any]: ...
    def accept_event(self, message_id: str, payload: dict[str, Any]) -> bool: ...
    def get_case(self, case_id: str) -> dict[str, Any]: ...
    def transition_case(self, case_id: str, event_id: str, expected_state: str,
                        target_state: str, actor: dict[str, str],
                        metadata: dict[str, Any]) -> dict[str, Any]: ...


class MemoryStateStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._proposals: dict[str, tuple[str, dict[str, Any]]] = {}
        self._events: set[str] = set()
        self._cases: dict[str, dict[str, Any]] = {}
        self._commands: dict[str, dict[str, Any]] = {}

    def put_proposal(self, key: str, request: dict[str, Any], response: dict[str, Any]) -> dict[str, Any]:
        digest = _digest(request)
        with self._lock:
            existing = self._proposals.get(key)
            if existing:
                if existing[0] != digest:
                    raise StateConflict("idempotency key already used for a different proposal")
                return copy.deepcopy(existing[1])
            stored = copy.deepcopy(response)
            self._proposals[key] = (digest, stored)
            self._cases[stored["case_id"]] = stored
            return copy.deepcopy(stored)

    def accept_event(self, message_id: str, payload: dict[str, Any]) -> bool:
        with self._lock:
            if message_id in self._events:
                return False
            self._events.add(message_id)
            return True

    def get_case(self, case_id: str) -> dict[str, Any]:
        with self._lock:
            case = self._cases.get(case_id)
            if not case:
                raise CaseNotFound(case_id)
            return copy.deepcopy(case)

    def transition_case(self, case_id: str, event_id: str, expected_state: str,
                        target_state: str, actor: dict[str, str],
                        metadata: dict[str, Any]) -> dict[str, Any]:
        command_key = f"{case_id}:{event_id}"
        with self._lock:
            if command_key in self._commands:
                return copy.deepcopy(self._commands[command_key])
            case = self._cases.get(case_id)
            if not case:
                raise CaseNotFound(case_id)
            if case["state"] != expected_state:
                raise InvalidTransition(f"expected {expected_state}, found {case['state']}")
            event = _event(event_id, expected_state, target_state, actor, metadata)
            updated = copy.deepcopy(case)
            updated["state"] = target_state
            updated["updated_at"] = event["occurred_at"]
            updated.setdefault("events", []).append(event)
            self._cases[case_id] = updated
            self._commands[command_key] = updated
            return copy.deepcopy(updated)


class FirestoreStateStore:
    def __init__(self) -> None:
        from google.cloud import firestore
        self.firestore = firestore
        self.client = firestore.Client(database=os.getenv("FIRESTORE_DATABASE", "equalizeed"))

    def put_proposal(self, key: str, request: dict[str, Any], response: dict[str, Any]) -> dict[str, Any]:
        digest = _digest(request)
        document_id = hashlib.sha256(key.encode()).hexdigest()
        reference = self.client.collection("idempotency").document(document_id)
        case_reference = self.client.collection("cases").document(response["case_id"])
        transaction = self.client.transaction()

        @self.firestore.transactional
        def commit(txn):
            snapshot = reference.get(transaction=txn)
            if snapshot.exists:
                stored = snapshot.to_dict()
                if stored["digest"] != digest:
                    raise StateConflict("idempotency key already used for a different proposal")
                return stored["response"]
            txn.set(reference, {"digest": digest, "response": response,
                                "created_at": self.firestore.SERVER_TIMESTAMP})
            txn.set(case_reference, response)
            return response

        return commit(transaction)

    def accept_event(self, message_id: str, payload: dict[str, Any]) -> bool:
        reference = self.client.collection("processed_events").document(message_id)
        transaction = self.client.transaction()

        @self.firestore.transactional
        def commit(txn):
            if reference.get(transaction=txn).exists:
                return False
            txn.set(reference, {"payload_digest": _digest(payload),
                                "processed_at": self.firestore.SERVER_TIMESTAMP})
            return True

        return commit(transaction)

    def get_case(self, case_id: str) -> dict[str, Any]:
        snapshot = self.client.collection("cases").document(case_id).get()
        if not snapshot.exists:
            raise CaseNotFound(case_id)
        return snapshot.to_dict()

    def transition_case(self, case_id: str, event_id: str, expected_state: str,
                        target_state: str, actor: dict[str, str],
                        metadata: dict[str, Any]) -> dict[str, Any]:
        case_reference = self.client.collection("cases").document(case_id)
        command_id = hashlib.sha256(f"{case_id}:{event_id}".encode()).hexdigest()
        command_reference = self.client.collection("case_commands").document(command_id)
        event_reference = case_reference.collection("events").document(event_id)
        transaction = self.client.transaction()

        @self.firestore.transactional
        def commit(txn):
            prior = command_reference.get(transaction=txn)
            if prior.exists:
                return prior.to_dict()["response"]
            snapshot = case_reference.get(transaction=txn)
            if not snapshot.exists:
                raise CaseNotFound(case_id)
            case = snapshot.to_dict()
            if case["state"] != expected_state:
                raise InvalidTransition(f"expected {expected_state}, found {case['state']}")
            event = _event(event_id, expected_state, target_state, actor, metadata)
            updated = copy.deepcopy(case)
            updated["state"] = target_state
            updated["updated_at"] = event["occurred_at"]
            updated.setdefault("events", []).append(event)
            txn.set(case_reference, updated)
            txn.set(event_reference, event)
            txn.set(command_reference, {"response": updated,
                                        "created_at": self.firestore.SERVER_TIMESTAMP})
            return updated

        return commit(transaction)


@lru_cache(maxsize=1)
def get_state_store() -> StateStore:
    if os.getenv("STATE_BACKEND", "memory") == "firestore":
        return FirestoreStateStore()
    return MemoryStateStore()
