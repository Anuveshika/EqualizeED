# Devpost compliance report

Source of truth: [All Things Agentic Hackathon official rules](https://allthingsagentichackathon.devpost.com/rules). Verified August 31, 2026.

## Technical and submission requirements

| Rule | Status | Evidence or required action |
|---|---|---|
| Gemini 3.5 or newer through Gemini API or Vertex AI | PASS | Live Vertex AI global response from `gemini-3.5-flash`; private Cloud Run interpretation endpoint verified |
| Google agent framework | PASS | Google ADK 2.8.0, eight registered specialists, state-separated pre/post-approval fleets, import and contract tests |
| At least one Google Cloud infrastructure service | PASS | Cloud Run, Pub/Sub, Firestore, Cloud Storage, Artifact Registry, Cloud Build, Logging, and Trace configuration are live |
| Autonomous workflow beyond a chat loop | PASS | Pub/Sub background trigger, durable cases, deterministic proposal, human gate, logistics/receipt/activation/audit state machine |
| Successfully install and run consistently | PASS WITH LIMITATION | 17 Python tests plus 3 dashboard tests pass; public dashboard is available. Production identity-provider and external inventory/logistics integrations remain operator work |
| English application and materials | PASS | UI, README, architecture, testing guide, and submission copy are English |
| Working project access free through judging | PASS FOR DASHBOARD | Public Cloud Run workspace needs no login. Keep the service and billing active until October 1, 2026 at 11:45 PM PT |
| Project description with features, stack, data, findings | PASS | `docs/devpost-submission.md` |
| Reproducible spin-up README | PASS | Local dashboard/API tests and isolated Google Cloud deployment instructions |
| Architecture diagram | PASS | README and `docs/architecture.md` |
| Repository URL | OWNER ACTION | No GitHub/GitLab/Bitbucket remote is configured. Publish the committed repository; if private, grant `testing@devpost.com` and `cloudhackathons@google.com` |
| Public YouTube/Vimeo demo, English/subtitles, ≤4:00 | OWNER ACTION | Record and publish the supplied 3:35 script; show the live action and visible Google Cloud proof |
| Devpost entry submitted before Aug 31, 2026 5:00 PM PT | OWNER ACTION | Requires the entrant's signed-in Devpost account |
| Eligibility, team membership, ownership, employer consent | OWNER ATTESTATION | Only the entrant can truthfully verify age, residence, sanctions, conflicts, employer policy, team membership, and ownership |
| New project during submission period and prior-work disclosure | OWNER ATTESTATION | New isolated cloud resources were created during the period; entrant must disclose any pre-existing source, template, media, or data |
| Third-party authorization, licensing, privacy, content rules | PASS FOR REPOSITORY / OWNER REVIEW FOR VIDEO | Synthetic data and original UI assets; MIT repository; Google and open-source packages used under their terms. Review the final video for third-party marks and private information |

## Fortified Enterprise Fleet controls

| Capability named by the rules | Status | Current proof |
|---|---|---|
| Agent Registry / lifecycle | PARTIAL | Versioned eight-agent registry endpoint and source manifest; not published to managed Gemini Enterprise Agent Registry |
| Agent Runtime | PASS VIA CLOUD RUN / MANAGED FEATURE PENDING | Private autoscaled Cloud Run runtime handles background events; managed Gemini Enterprise Agent Runtime is not provisioned |
| Persistent Memory Bank | PARTIAL | Firestore is authoritative durable case/event memory; ADK memory hook exists; managed Memory Bank is not provisioned |
| Agent Identity | PARTIAL | Dedicated least-privilege runtime and Pub/Sub service accounts plus OIDC; managed Agent Identity is not provisioned |
| Agent Gateway | PARTIAL | Private Cloud Run IAM ingress, typed APIs, role/state/tenant gates; managed Agent Gateway is not provisioned |
| Model Armor | PASS | Live inspect-and-block template tested with safe and injection prompts |
| Agent Observability | PASS | OpenTelemetry spans, trace propagation, structured audit logs, Cloud Logging proof |

The submission may truthfully claim a production-grade Cloud Run implementation of the Fortified patterns. It must not claim that the four managed Gemini Enterprise resources marked partial are already deployed. If judges interpret those named managed products as mandatory rather than architectural capabilities, this remains the only category-specific compliance risk.
