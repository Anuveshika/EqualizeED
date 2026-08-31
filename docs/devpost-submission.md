# Devpost submission kit

## Project description

### Inspiration

Schools often store usable devices and equipment while nearby institutions buy the same items or leave learners waiting. The problem is not discovery alone: condition evidence, policy, approvals, repairs, logistics, inventory reconciliation, and defensible impact all have to remain connected for weeks.

### What it does

EqualizeED turns inventory and need updates into durable redistribution cases. In the deployed prototype, Gemini interprets synthetic request and inspection notes; the production design also accepts tenant-scoped photographs and asset labels. Specialized agents request missing evidence and coordinate governed tools. A transparent deterministic engine checks compatibility, condition, policy, distance, urgency, and repair economics. It creates a proposal, never an entitlement decision. An authorized staff member approves before logistics or inventory changes. Receipt and activation evidence closes the case and produces traceable social, educational, financial, and e-waste metrics.

### How we built it

The fleet uses Gemini 3.5 Flash on Vertex AI global with Google ADK 2.8.0. A private Cloud Run runtime executes bounded APIs with a dedicated service identity; authenticated Pub/Sub drives asynchronous work; Firestore holds tenant-scoped cases; Cloud Storage forms the evidence boundary; Model Armor blocks prompt injection inline; and OpenTelemetry, Cloud Logging, and Cloud Trace export record execution. Allocation is a separately tested deterministic Python module. Terraform provisions the Google Cloud foundation. The design has explicit extension points for managed Agent Runtime/Memory Bank, Agent Registry, Agent Identity, and Agent Gateway, but we do not describe those managed products as deployed.

### Challenges

The central challenge was drawing a hard line between model judgment and institutional authority. We designed typed handoffs, versioned rules, immutable event history, idempotent tools, and approval-gated state changes so useful model autonomy does not silently become eligibility discretion.

### Accomplishments

The deployed proof shows an asynchronous Pub/Sub trigger, live Model Armor screening, Gemini 3.5 note normalization through the ADK Need Scout, a deterministic proposal, a rejected unauthorized approval, authorized approval, dispatch, receipt, activation, and impact reconciliation in durable Firestore state.

### What we learned

Multi-agent systems become more credible when each agent has less authority. Durable state, explicit failure paths, and verifiable effects matter more than adding conversational surface area.

### What's next

Pilot with a small regional consortium; integrate two real inventory systems; co-design policy and appeals with institutions; run accessibility, privacy, and adversarial testing; then measure activation and avoided procurement against audited baselines.

## Submission checklist

- [ ] Entrant and every teammate satisfy eligibility and have joined the Devpost project.
- [ ] Work and disclosures satisfy the new-project, originality, IP, privacy, third-party authorization, and no-preferential-support rules.
- [x] Category selected: Fortified Enterprise Fleet.
- [x] Gemini 3.5 Flash used through Vertex AI global; live model response verified in the isolated hackathon project.
- [x] Google ADK used as the Google agent framework.
- [x] Cloud Run, Pub/Sub, Firestore, Cloud Storage, Vertex AI, Model Armor, IAM identity, Logging, and OpenTelemetry/Trace are deployed or live-verified in a new isolated project.
- [ ] Managed Gemini Enterprise Agent Runtime/Memory Bank, Agent Registry, Agent Identity, and Agent Gateway are deployed (the repository contains honest extension instructions only).
- [x] English interface, description, setup instructions, architecture diagram, and production design included.
- [x] Public hosted project URL added: <https://equalizeed-dashboard-520579651136.us-central1.run.app>. Keep it free for judges through judging.
- [ ] Repository URL added; if private, grant the two judge accounts named in the official rules.
- [ ] Public YouTube/Vimeo demo URL added; English or subtitled; no longer than 4:00.
- [ ] Video shows unedited action plus visible proof of Google Cloud execution (Cloud Run URL/console and Vertex AI/log trace).
- [ ] Third-party marks, ads, private information, copyrighted media, and unlicensed data removed from submission/video.
- [ ] All required Devpost fields submitted before August 31, 2026 at 5:00 PM Pacific.
- [ ] Optional blog states it was created for this hackathon; optional social post uses `#AllThingsAgenticHackathon`.

Checked items are implemented and verified. Unchecked items require managed-product access or the entrant’s identity/accounts, recording, publication, and attestation; they must not be checked based on source code alone.

## Four-minute demo script (3:35 target)

**0:00–0:25 — Friction and value.** Show 25 idle laptops and 18 waiting learners. State that EqualizeED coordinates the full institutional workflow, not a chat answer.

**0:25–0:55 — Proof of cloud.** Briefly show the Cloud Run service URL, deployed revision, Vertex AI model, and a live trace/log entry. Keep project IDs and secrets hidden.

**0:55–1:40 — Unedited trigger.** In the editable dashboard, create a new resource and need instead of relying on sample cards. Then send the synthetic inventory event and show the authenticated Pub/Sub/Cloud Run log plus the ADK Need Scout's structured note output.

**1:40–2:20 — Governance twist.** Show Model Armor screening and the deterministic eligibility explanation with rule version. Attempt an incompatible item or high repair-cost item and show it rejected. Explain that Gemini cannot change the result.

**2:20–2:50 — Human authority.** First show the non-participant approval rejected with `403`; then approve as the authorized fictional institution admin and show the durable `APPROVED` state. Replay an event to demonstrate idempotency.

**2:50–3:20 — Delivery and audit.** Move the synthetic case through dispatch, receipt, and activation, then show the final `AUDITED` state with five events and reconciled impact.

**3:20–3:35 — Close.** Show the architecture diagram and summarize social, educational, financial, and e-waste impact.
