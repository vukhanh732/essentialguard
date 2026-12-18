# Architecture and data model

```mermaid
flowchart LR
  Browser[React and TanStack Query] -->|Same origin, cookie and CSRF| API[FastAPI]
  API --> Rules[Pure Python decisions]
  API -->|Transaction| PG[(PostgreSQL)]
  API --> PDF[Offline ReportLab]
  Lab[Optional local JSON] -->|Lab preview only| Browser
```

The browser is untrusted. POST /api/v1/demo/sessions returns a CSRF token and sets an opaque cookie. The server resolves its hash, locks that sandbox and checks membership. Each sandbox owns two organisations and simulated users. Membership references both sides within that sandbox. A client owns devices, policies, evidence and findings. Composite foreign keys scope attempts, verification decisions and audit references. Database triggers reject direct history updates and deletes. Cascades permit sandbox disposal.

GET /api/v1/findings returns one bounded client workspace, including its activity and inventory. The browser derives queue filters, pagination and device views from this response. The server supplies report aggregates from the same scoped records used by the PDF export. The server supplies Sydney overdue flags. POST actions require the current row version. OpenAPI is available at /openapi.json. Session locking serialises writes even across tabs. This design trades throughput for a small, consistent demo.

For EG-1042 a note first records an attempt. A pre-fix collection fails eligibility. After a fresh 4.9.1 observation, the analyst confirms the evidence ID. The server evaluates again and commits the rule, minimum, decision, audit reference and state together. A later fresh regression reopens the case. Independent manual reviews expire on the next workspace request. Dates remain due through the entire Sydney calendar day, including time changes.

## Intake and handover

GET /api/v1/findings includes intake candidates derived from the latest per-device snapshot. POST /api/v1/findings accepts the evidence reference, priority, due date and owner. The service rechecks eligibility under the sandbox lock before opening a case, preventing duplicate submission. POST /api/v1/findings/{id}/assign records the changed owner and deadline with a version check. The fixed product policy covers one application. A device with a previous application case follows the existing regression path.


## Guided practice and scenarios

A guided run creates a practice finding and device linked to the client’s sample case. A completed run stays available by its URL. Normal queue totals, report aggregates and general device and evidence lists exclude practice records. The same permission, version and freshness checks apply to both regular tickets and practice.

Product policy records carry the product ID, minimum version and rule revision. Fictional app versions and a lab Windows build exercise the same numeric comparison. The seed includes a stale inventory rejected by the actual decision service and an endpoint regression reopened by the actual regression handler. New fixture data appears in new sandboxes. Existing sandboxes expire after four hours and retain their records until expiry.
