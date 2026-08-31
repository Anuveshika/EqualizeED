# EqualizeED

**Every idle asset can teach again.** EqualizeED is a governed multi-agent fleet that discovers unused educational resources, interprets multimodal evidence, applies transparent allocation rules, coordinates approved transfers and repairs, and verifies impact.

Competition category: **Fortified Enterprise Fleet** · Submission period: **August 3–31, 2026**

**Live editable demo:** <https://equalizeed-dashboard-520579651136.us-central1.run.app>

## Why this is agentic

An inventory event starts a durable case without a chat session. Eight specialists work across days or weeks: Need Scout, Inventory Scout, Condition Inspector, Governance Agent, Allocation Planner, Repair Coordinator, Logistics Coordinator, and Impact Auditor. Gemini 3.5 Flash interprets photographs, labels, notes, and exceptions. A deterministic service—not an LLM—decides eligibility and rank. Human approval gates every transfer.

## Technology implementation

- **Gemini 3.5 Flash** through Vertex AI global (`GEMINI_MODEL=gemini-3.5-flash`), verified with a live call in the isolated hackathon project
- **Google ADK 2.8.0** for the permission-separated eight-agent fleet and state-specific execution boundaries
- **Live Google Cloud controls:** private Cloud Run runtime, Pub/Sub OIDC push/retry/dead-letter flow, Firestore durable cases, Cloud Storage evidence boundary, Vertex AI, Model Armor inspect-and-block, IAM service identities, Cloud Logging, and OpenTelemetry/Cloud Trace export
- **Managed enterprise extension points:** Agent Runtime/Memory Bank, Agent Registry, Agent Identity, and Agent Gateway have explicit integration boundaries and deployment instructions but are not claimed as live resources in the verified deployment
- Terraform for reproducible infrastructure and a zero-dependency dashboard container for the public demo

## Architecture

```mermaid
flowchart LR
  A[Institution inventory and need feeds] -->|events| P[Pub/Sub]
  P -->|OIDC push| T[Private Cloud Run ADK runtime]
  U[Institution staff] -->|authenticated commands| T
  T --> M[Model Armor inspect and block]
  M --> V[Gemini 3.5 Flash on Vertex AI global]
  T --> R[Deterministic rules engine]
  T --> F[(Firestore durable cases)]
  T --> S[(Cloud Storage evidence)]
  R --> H{Authorized approval}
  H --> T
  T --> O[OpenTelemetry, Logging and Trace]
```

The submission-ready visual is in [docs/architecture-diagram.md](docs/architecture-diagram.md), with standalone Mermaid source in [docs/equalizeed-architecture.mmd](docs/equalizeed-architecture.mmd). The detailed design, state machine, and trust boundaries are in [docs/architecture.md](docs/architecture.md). The security review is in [docs/threat-model.md](docs/threat-model.md).

## Run locally

### Dashboard

Prerequisite: Node.js 20 or newer.

```bash
npm start
```

Open `http://localhost:8080`. Select **+ Add resource** or **+ Add need** to create records, use the pencil/× controls to edit or delete them, then select **Run allocation**. Data persists only in that browser and can be imported/exported as JSON. The exact judge test is in [docs/testing-guide.md](docs/testing-guide.md).

### Orchestrator API

Prerequisites: Python 3.11+, a Google Cloud project, Application Default Credentials, Vertex AI access, and Gemini 3.5 Flash in Vertex AI's global location.

```bash
cd services/orchestrator
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp ../../.env.example .env
uvicorn app.main:app --reload --port 8081
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. Before connecting production data, configure the Model Armor template and replace the development role header with an Identity Platform/IAP-verified JWT claim.

Run the deterministic tests without cloud credentials:

```bash
cd services/orchestrator
python -m unittest discover -s tests -v
```

After running `gcloud auth application-default login`, run the ADK fleet locally:

```bash
cd services/orchestrator
adk run app "Normalize this synthetic laptop surplus without choosing a recipient" --in_memory
```

Try a proposal:

```bash
curl -X POST http://localhost:8081/v1/allocations:propose \
  -H "Content-Type: application/json" -H "X-EqualizeED-Role: planner" \
  --data @examples/allocation-request.json
```

The response is always a proposal in `AWAITING_HUMAN_APPROVAL`; the endpoint cannot mutate inventory or book transport.

## Deploy to Google Cloud

The verified deployment uses the new project `equalizeed-aah-2026-a83126`; the prior default project was not modified. See [docs/cloud-evidence.md](docs/cloud-evidence.md) for deployed revision, build, security, and end-to-end case evidence.

1. Create a new Google Cloud project and Artifact Registry repository. Never use a project containing real learner data for the demo.
2. Build the governed tool-gateway image:

   ```bash
   gcloud builds submit services/orchestrator --tag REGION-docker.pkg.dev/PROJECT/agents/orchestrator:0.1.0
   ```

3. Provision regional tool infrastructure:

   ```bash
   cd infra/terraform
   terraform init
   terraform apply -var="project_id=PROJECT" -var="region=us-central1" \
     -var="orchestrator_image=REGION-docker.pkg.dev/PROJECT/agents/orchestrator:0.1.0"
   ```

4. Optionally deploy the ADK fleet to managed Agent Engine/Runtime after Application Default Credentials and the required Vertex AI roles are configured:

   ```bash
   cd services/orchestrator
   adk deploy agent_engine --project PROJECT --region us-central1 \
     --display_name "EqualizeED Fleet" --otel_to_cloud app
   ```

5. If the account has Gemini Enterprise access, publish the deployed agent to Agent Registry and configure Agent Gateway; register only the private Cloud Run endpoints and bind the managed Agent Identity with least privilege.
6. Create the regional Model Armor template, attach prompt-injection and malicious-URI filters, test in inspect mode, then use inspect-and-block. The verified deployment already uses `INSPECT_AND_BLOCK`.
7. Deploy the dashboard container to a separate public Cloud Run service. Keep tool services private and callable only through authenticated routes.
8. Add Identity Platform or institutional OIDC, map `institution_id` and `role` claims, and remove the local `X-EqualizeED-Role` adapter.
9. Run security, replay, tenant-isolation, rollback, accessibility, and load tests. Set budgets, SLOs, regional data policy, retention policy, and incident ownership.

Terraform enables required APIs, dedicated least-privilege service identities, regional Firestore and evidence storage, authenticated Pub/Sub push, retry/dead-letter handling, health probes, and autoscaling. `deletion_protection` and an `ABANDON` database policy prevent accidental production data loss.

## Repository map

```text
public/                         interactive judge dashboard
services/orchestrator/app/     ADK registry, API gateway, domain and rules engine
services/orchestrator/tests/   deterministic allocation safety tests
infra/terraform/               reproducible Google Cloud foundation
docs/                          architecture, threat model and submission kit
DEVPOST_DESCRIPTION.md         submission-ready features, stack, data and learnings
firestore.rules                deny-by-default tenant access policy
```

## Allocation policy

Hard constraints reject resource mismatch, missing compatibility tags, unsafe equipment, out-of-policy distance, unverified quantity, and repairs above the configured replacement-value ratio. Eligible pairs receive integer points for declared urgency, condition, distance, and completeness. Sorting uses score, request timestamp, asset ID, then need ID. The result records reasons and `rule_version` and still requires a human approval.

This mechanism must be reviewed with participating institutions for accessibility, equity, appeals, and local law before production. No individual learner data or protected characteristic is used.

## Data, licenses, and disclosure

The demo uses fictional institutions, synthetic records, and original UI assets. No third-party personal data is included. Dependencies retain their upstream licenses; generate and review a software bill of materials before submission. This project was newly created for the August 2026 contest period; list any starter, pre-existing code, media, or external data actually used by the entrant in the final Devpost disclosure.

## Production readiness still requiring operator action

The cloud foundation, Model Armor boundary, durable state machine, authenticated Pub/Sub flow, Gemini path, and public editable demo are deployed. A real institutional pilot still requires an identity provider that replaces the development role headers, contractual/data-sovereignty review, live inventory/logistics connectors, retention and incident owners, accessibility/load/security reviews, and deployment of any desired managed Agent Registry/Runtime/Memory Bank/Gateway products. The entrant must verify personal/team eligibility, publish the repository, record the public video, and submit the Devpost form. See [docs/compliance-report.md](docs/compliance-report.md) for the rule-by-rule status.
