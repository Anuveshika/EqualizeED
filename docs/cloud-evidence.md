# Google Cloud deployment evidence

Verified on August 31, 2026 in the new, isolated project `equalizeed-aah-2026-a83126` (`us-central1`). The pre-existing default project remains `gen-lang-client-0700405139` and was not changed.

## Live resources

| Control | Evidence |
|---|---|
| Public judge workspace | <https://equalizeed-dashboard-520579651136.us-central1.run.app>, Cloud Run revision `equalizeed-dashboard-00001-fjx`, HTTP 200 |
| Private governed API | Cloud Run revision `equalizeed-orchestrator-00003-gx7`, dedicated runtime service account, no public invoker |
| Container provenance | Artifact Registry images `dashboard:0.2.0` and `orchestrator:0.3.0`; Cloud Build IDs `ddf7c476-7508-4d18-a587-dae336bbf927` and `2a39768e-0d9c-4b6a-a49a-128224a227ff`; orchestrator digest `sha256:5619f35e1036cececc382f4a3f6ca4700176cf9ba73e7f114be1d32e9c77f2cb` |
| Durable state | Firestore Native named database `equalizeed`, real-time updates enabled, delete protection enabled |
| Async execution | Pub/Sub topic `equalizeed-case-events`; authenticated OIDC push subscription `equalizeed-case-worker`; 10–600 second retry; five-delivery dead-letter policy |
| Evidence boundary | Versioned, uniform-access Cloud Storage bucket with public-access prevention |
| Agent/model execution | Revision `00003-gx7` ran Google ADK's `InMemoryRunner` and Need Scout; its GoogleLLM backend called Vertex AI global `gemini-3.5-flash` and returned typed need data |
| Model Armor | Template `equalizeed`, prompt-injection/jailbreak and malicious-URI filters enabled, `INSPECT_AND_BLOCK`; safe note returned `NO_MATCH_FOUND`, injection returned `MATCH_FOUND` with high confidence and API HTTP 422 |
| Observability | OpenTelemetry instrumentation, Cloud Trace export, and structured Cloud Logging. The live ADK request produced Cloud trace `22a563253f800c2bf2e14ed512aabd86` and application trace ID `97003111447d1903ac7da264bd9db88d` |

Pub/Sub proof messages `20704374562627342` and `21525483987788315` received Cloud Run HTTP 204 responses. The latter produced trace ID `38277d73a58336f7c295de66b1bb080b`. Full production-style state-machine evidence is in [testing-guide.md](testing-guide.md).

## Isolation proof

Two separate gcloud configurations were used:

```text
default project:               gen-lang-client-0700405139
equalizeed-hackathon project:  equalizeed-aah-2026-a83126
```

Every create, build, IAM, deployment, log, Model Armor, and verification command explicitly selected `equalizeed-hackathon` and the new project ID.

## Managed enterprise feature status

The deployed runtime uses Cloud Run, Firestore, dedicated IAM identities, OIDC, Model Armor, and OpenTelemetry. Google ADK 2.8.0 defines and validates the eight-agent fleet. Managed Gemini Enterprise Agent Runtime/Memory Bank, Agent Registry, and Agent Gateway are represented by deployment instructions and integration boundaries but were not provisioned in this account. They must not be described in the Devpost submission as live resources.
