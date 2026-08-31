# EqualizeED production architecture

```mermaid
flowchart LR
  U[Institution staff] -->|authenticated HTTPS| TOOLS[Private Cloud Run ADK runtime]
  INV[Inventory feeds] --> PS[Pub/Sub case events]
  PS -->|OIDC push + retry + DLQ| TOOLS
  TOOLS --> MA[Model Armor inspect and block]
  MA --> RT[Google ADK fleet]
  RT --> V[Gemini 3.5 Flash / Vertex AI global]
  TOOLS --> ALLOC[Deterministic allocation service]
  TOOLS --> FS[(Firestore case state)]
  TOOLS --> GCS[(Cloud Storage evidence)]
  ALLOC --> AP{Human approval}
  AP -->|approved| TOOLS
  TOOLS --> PS
  TOOLS --> OBS[OpenTelemetry / Logging / Cloud Trace]
```

## Trust boundaries and invariants

- Gemini converts unstructured inputs into typed facts, requests missing evidence, explains results, and coordinates tools. It never sets eligibility or priority.
- The deterministic engine is versioned, uses integer scoring, records rejection reasons, and applies a stable tie-break. Every proposal includes its rule version.
- Reservations expire. Transfer orders, bookings, and inventory mutations require an authorized human approval event.
- Each tool validates tenant, role, case state, idempotency key, and permitted transition. Agents do not receive database credentials.
- Evidence is encrypted, access logged, tenant-scoped, versioned, retention-limited, and never placed in prompts unless necessary.
- Pub/Sub delivery is at-least-once. `messageId` and caller-supplied idempotency keys prevent duplicate effects; poison messages enter a dead-letter topic.
- Firestore is the deployed authoritative case/event ledger; conversational memory cannot mutate case truth. The ADK callback is ready to copy sanitized sessions to managed Memory Bank when Agent Runtime is enabled.
- The deployed identities are dedicated IAM service accounts: Pub/Sub uses an OIDC push identity and Cloud Run uses a separate least-privilege runtime identity. Managed Agent Identity, Agent Registry, and Agent Gateway are optional next-step integrations, not represented as live resources.

## Managed enterprise extension

When the account has Gemini Enterprise access, the same ADK application can move from Cloud Run to managed Agent Runtime/Memory Bank, publish its versioned manifest to Agent Registry, and route only allowlisted tool calls through Agent Gateway. Firestore remains the source of truth and Model Armor stays inline. This extension does not change allocation authority or bypass the human gate.

## Case state machine

`REPORTED → NORMALIZED → INSPECTED → ELIGIBLE → PROPOSED → RESERVED → APPROVED → IN_TRANSIT → RECEIVED → ACTIVATED → AUDITED`

Terminal or alternate states: `REJECTED`, `EXPIRED`, `CANCELLED`, `REPAIR_REQUIRED`, and `REPAIR_COMPLETE`. Only explicit service commands may transition state; free-form model text cannot.

## Data minimization

Needs use aggregate verified learner counts, not student identities. Asset labels and images are tenant-scoped. Signed handover evidence follows institutional retention policy; derived metrics retain provenance and distinguish estimates from verified values.
