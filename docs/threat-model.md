# Threat model

| Threat | Control | Verification |
|---|---|---|
| Prompt injection in notes/images | Model Armor around model calls; typed extraction; untrusted text cannot select tools | Security corpus and blocked-request logs |
| Cross-institution data leak | Identity claims, tenant checks, deny-by-default rules, separate evidence paths | Emulator rule tests and audit-log review |
| Model chooses recipients | Eligibility and scoring live only in `allocation.py`; model receives the immutable result | Unit tests and rule-version field |
| Forged approval | Signed identity, approver role, state precondition, immutable event append | Integration test with wrong role/version |
| Duplicate booking | Idempotency keys plus Firestore transaction and Pub/Sub message ID | Replay integration test |
| Unsafe equipment | Unsafe is hard-ineligible; repairable equipment requires qualified sign-off | Negative unit tests and approval trail |
| Tool poisoning/exfiltration | Private IAM-protected endpoints, strict schemas, no arbitrary URLs; managed gateway allowlist is the production extension | IAM review and gateway policy tests |
| Fabricated impact | Receipt/activation provenance required; estimates labeled | Reconciliation job and sampled audit |

Production secrets live in Secret Manager, images are pinned by digest, services use dedicated identities, and deployment uses staged rollout with rollback on SLO burn.
