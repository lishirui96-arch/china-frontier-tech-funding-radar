# APPLICATION TASK 13 DELIVERY REPORT

## Outcome

- Baseline: 558 effective events; 461 confirmed; 97 Other; 523 active mappings.
- Task 13 reviewed all 97 baseline Other events individually (91 companies).
- Newly confirmed: 40 events.
- Newly provisional: 28 events, explicitly labelled `reasonable_application_inference` / confidence C.
- Remaining Other: 29 events (23 insufficient evidence; 6 pending material-boundary verification).
- Final event sets: 501 confirmed + 28 provisional + 29 Other = 558.
- Final active mappings: 595; multi-application events: 58.

## Classification and taxonomy controls

- Direct application: 13 reviewed events; industry-chain application: 27; reasonable inference: 28.
- Confidence among the 97 reviewed events: A 10, B 30, C 28, D 29.
- APP-14, APP-14-02 and APP-14-03 were approved through the dedicated review. APP-14-01 and all unrelated historical pending nodes remain pending.
- The taxonomy remains 310 nodes (298 approved; 12 pending human approval).
- The three historical duplicate event-category pairs remain unchanged; Task 13 added no duplicate pair.
- Material-dimension V5 data was not modified.

## Boundary review

All 19 prior boundary events were reviewed. Thirteen were confirmed as material-chain businesses for application-classification purposes; six remain `pending_boundary`. The source material V5 classification was not altered.

## Website integration

The application service now reads V5 mappings and Other data plus V3 taxonomy. Confirmed and provisional events both appear under their application nodes, while provisional items are visibly marked “合理推断，待进一步验证”. Event details expose confidence, basis type, stage, inference reason, and evidence links. The 30/90/365-day filters, category drill-down, multi-application de-duplication, and material dimension remain intact.

## Verification

- Materials-focused tests: 113 passed.
- Full test suite: 218 passed (one existing deprecation warning).
- Data reconciliation, taxonomy approval scope, boundary review, duplicate-pair regression, and material-dimension regression all passed.

The deployable page is `/materials?window=365&dimension=application`; GitHub canonical files are under `classification_basis/application/`.
