# EqualizeED testing guide

## Manual judge test: enter new records

Open the public workspace at <https://equalizeed-dashboard-520579651136.us-central1.run.app>. It requires no account and stores test records only in that browser.

1. Select **+ Add resource** and enter:
   - Institution: `Northview College`
   - Type: `Laptop`
   - Quantity: `25`
   - Name: `Wi-Fi classroom laptops`
   - Tags: `wifi, usb-c`
   - Condition: `Good`
   - Replacement value: `32000`
   - Repair cost: `1200`
   - Distance: `4.8`
2. Select **Save resource**. The new card appears under Inventory. Use its pencil button to change the quantity to `24`; save and confirm the card changes.
3. Select **+ Add need** and enter:
   - Institution: `Riverside Library`
   - Type: `Laptop`
   - Quantity: `18`
   - Required tags: `wifi`
   - Urgency: `4`
   - Verified learners: `18`
4. Select **Save need**, then **Run allocation**.
5. Expected result: a proposal for 18 laptops, visible rule reasons, and **Awaiting human approval**. The model is not allowed to change the quantity or score.
6. Select **Approve locally**. Expected result: **Human approved · no external side effect**. This proves the UI gate; it deliberately does not book transport or mutate a real inventory.
7. Use **Export JSON**, refresh the page, and confirm records persist. Use the pencil and × controls to edit or delete records. **Reset sample data** returns to the fictional sample dataset.

Negative test: change the resource to `Unsafe`, set its distance above `100`, make repair cost more than 35% of replacement value, or require a missing tag such as `cellular`. **Run allocation** must not propose that pair.

## Automated tests

From the repository root:

```powershell
npm run test:dashboard
cd services/orchestrator
..\..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The tests cover editable-dashboard contracts, hard eligibility constraints, verified-demand caps, stable approval state, tenant participation, human attestation, idempotent Pub/Sub delivery, idempotent state transitions, Model Armor fail-closed behavior, and the pre-approval agent boundary.

## Verified production-style cloud case

The isolated project was tested on August 31, 2026 with synthetic data only:

1. Authenticated Pub/Sub delivered an OIDC push to the private Cloud Run orchestrator.
2. Model Armor accepted an ordinary inventory note and rejected a prompt-injection string with HTTP `422`.
3. Gemini 3.5 Flash normalized a request for 18 laptops and reported missing OS/deadline evidence; its response explicitly made no eligibility or recipient decision.
4. The deterministic API proposed 18 laptops in `AWAITING_HUMAN_APPROVAL` under rule version `2026-08-24.1`.
5. Approval by a non-participating institution returned `403`.
6. Authorized human approval moved the case through `APPROVED → IN_TRANSIT → RECEIVED → ACTIVATED → AUDITED`.
7. The final synthetic audit recorded five immutable transition events, 18 learners supported, and 32.4 kg estimated e-waste avoided.

Evidence case ID: `53054346-be16-43ba-97b2-10931d7b3b75`. The backend is private by design; judges use the no-login dashboard, while the submission video should show the authenticated backend execution and Cloud Logging entries.
