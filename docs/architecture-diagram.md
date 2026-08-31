# EqualizeED architecture diagram

```mermaid
flowchart LR
  subgraph CLIENTS[Institution and judge interfaces]
    STAFF[Authorized institution staff]
    FEEDS[Inventory and need feeds]
    UI[Editable web workspace]
    LOCAL[(Browser-local synthetic test data)]
    UI --> LOCAL
  end

  subgraph GCP[Isolated Google Cloud project]
    DASH[Public dashboard on Cloud Run]
    PS[Pub/Sub case events]
    API[Private FastAPI orchestrator on Cloud Run]
    IAM[Dedicated IAM identities and OIDC]

    subgraph AGENTS[Governed Google ADK fleet]
      PRE[Need · Inventory · Condition · Governance · Allocation]
      POST[Repair · Logistics]
      AUDIT[Impact Auditor]
    end

    MA[Model Armor<br/>inspect and block]
    GEMINI[Gemini 3.5 Flash<br/>Vertex AI global]
    RULES[Deterministic allocation engine<br/>hard constraints · stable score · rule version]
    APPROVAL{Authorized human approval}
    FS[(Firestore<br/>cases · events · idempotency)]
    STORAGE[(Cloud Storage<br/>tenant-scoped evidence boundary)]
    OBS[OpenTelemetry<br/>Cloud Logging · Cloud Trace]
    DLQ[Pub/Sub dead-letter topic]
  end

  STAFF --> UI
  UI --> DASH
  FEEDS --> PS
  PS -->|OIDC push, retry| API
  PS -. failed delivery .-> DLQ
  STAFF -->|authenticated commands| API
  IAM --> API

  API --> PRE
  PRE --> MA
  MA -->|safe typed evidence| GEMINI
  GEMINI -->|facts, missing evidence, explanation| PRE
  PRE -->|normalized facts only| RULES
  RULES -->|proposal; never entitlement| APPROVAL
  APPROVAL -->|approved| POST
  POST -->|receipt and activation| AUDIT

  API <--> FS
  API --> STORAGE
  API --> OBS
  PRE --> OBS
  POST --> OBS
  AUDIT --> OBS

  classDef boundary fill:#eaf3ff,stroke:#315a8a,color:#10263d;
  classDef governed fill:#e8f5ee,stroke:#287052,color:#13382a;
  classDef authority fill:#fff3d6,stroke:#956000,color:#4c3400;
  classDef data fill:#f2edff,stroke:#6748a5,color:#2f2050;
  class DASH,UI boundary;
  class API,PS,IAM,PRE,POST,AUDIT,MA,GEMINI governed;
  class RULES,APPROVAL authority;
  class FS,STORAGE,OBS,DLQ,LOCAL data;
```

## Decision and trust boundaries

1. The public dashboard is a safe judge workspace. Its editable records are synthetic and remain browser-local; it does not receive privileged backend credentials.
2. Institutional feeds enter through Pub/Sub. OIDC authenticates delivery to the private Cloud Run orchestrator, and failed messages follow retry and dead-letter policy.
3. Google ADK agents interpret evidence and coordinate bounded workflow stages. Model Armor screens untrusted evidence before Gemini 3.5 Flash receives it.
4. Gemini returns facts, uncertainty, and explanations only. The deterministic allocation engine is the sole component that evaluates eligibility and score.
5. A proposal cannot progress to repair or logistics until an authorized participant attests approval. Receipt and activation evidence then enables the Impact Auditor.
6. Firestore is the authoritative state and idempotency ledger. Cloud Storage forms the evidence boundary, and OpenTelemetry, Cloud Logging, and Cloud Trace record execution.
