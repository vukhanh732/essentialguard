# EssentialGuard

**Selected Essential Eight checks** · A synthetic Windows remediation workbench for Harbour IT.

**[Explore the public walkthrough](https://vukhanh732.github.io/essentialguard/)** · [Example evidence PDF](https://vukhanh732.github.io/essentialguard/EG-1042.pdf)

Follow EG-1042 through five screens captured from a running session. Run the full application below to create tickets and test decisions yourself.

![Banksia Studio remediation queue](docs/screenshots/queue.png)

A technician records an update. What evidence supports closing the case? EssentialGuard compares inventories, explains a failed check and keeps the evidence behind each decision. A separate administrative access workflow requires a second reviewer.

[One-page project brief](docs/EssentialGuard.pdf) · [Guided walkthrough](docs/demo.md) · [Technical design](docs/architecture.md)

## Deploy a private sandbox per visitor

[Deploy to Render](https://render.com/deploy?repo=https://github.com/vukhanh732/essentialguard) provisions a public synthetic demo using the free web and PostgreSQL plans. Check both plans before confirming. The free database expires after 30 days. See [deployment notes](docs/deployment.md).

## Run locally

On Windows with Docker Desktop running Linux containers, open **Start-EssentialGuard.cmd** from the extracted folder. It waits for the application and database before opening the project overview. The portable command below works directly in a terminal.

```sh
docker compose --profile app up --build --wait
```

Open [the overview](http://localhost:8000/about) for the walkthrough or [the work queue](http://localhost:8000/findings) for direct access. If you previously used an older demo, start a new private window to get the new intake fixture.


With Make installed, the equivalent command is `make demo`. Initial image downloads can take several minutes. No registration or API key is required.

The app binds to loopback on port 8000 and PostgreSQL on 55432. Use localhost in your browser because the origin must match exactly. A new browser session automatically seeds two fictional clients. **Reset** replaces only that browser's sandbox. Use `docker compose --profile app stop` to stop both services.

Without Docker, use Python 3.10 with venv, Node 22.12+, npm, Make and a dedicated PostgreSQL 17 database. Export DATABASE_URL in the form `postgresql+psycopg://user:password@localhost/database`. Run `make setup` then `make run`. The command migrates, builds and serves the same URL. If ports are busy stop the previous EssentialGuard instance. If a migration fails check the database URL, permissions and service logs before retrying.

## Client workspaces and reports

Harbour IT supports two fictional clients. **Banksia Studio** is a design studio with a Windows application update backlog. **Coral Works** runs field services and has more privileged access reviews. Switching clients keeps the current view and loads that client's cases, devices, evidence and audit history.

The Reports view and downloadable PDF include the current case status breakdown and seven Sydney dates of opening and verification activity. Existing sandboxes keep their work. Start a private browser window to see the latest sample scenarios.

## Triage new work

Select **Review inventory**. The server offers OPS-LT-027 because the latest reading is current, below the local minimum and has no tracked application case. Choose an owner, due date and priority. **Create finding** opens the ticket. Use **Edit assignment** to record a handover. The same intake rules apply to saved lab inventories. Existing verified cases reopen automatically on a fresh regression.

![New inventory review](docs/screenshots/intake.png)

## Try the case

Choose **Try a sample case**. Start EG-1042 with Mia Chen, record the supplied fix, and check the pre-fix inventory. Try fresh evidence, verify and close, then download the PDF. See the [90-second guide](docs/demo.md) and [mobile queue](docs/screenshots/mobile.png).

![Comparison showing the local minimum and two versions](docs/screenshots/comparison.png)

```mermaid
flowchart LR
  React -->|same origin| FastAPI
  FastAPI --> Rules[Evidence rules]
  FastAPI --> PostgreSQL
  FastAPI --> PDF[Offline PDF]
```

Versions compare numerically after removing trailing zero components. Ambiguous versions require investigation. Evidence must match the device and product, follow the fix, and fall within the local 24-hour window. The server checks again at closure. Regression reopens work and retains prior decisions.

## Verify

On a separate development database, run `make setup check test build`. With the app running on localhost, install Chromium using `.venv/bin/playwright install chromium` and run `make e2e`. Browser checks regenerate screenshots. Tested on Linux with Python 3.10.12, Node 22.21.1, npm 11.14 and PostgreSQL 17.7. See [progress](docs/progress.md) and [deployment](docs/deployment.md).

## Boundaries

Use synthetic data only. The demo uses private four-hour sandboxes and simulated roles. It never changes computers. Version observations cannot establish patch timeliness or organisational maturity. The application baseline is fictional. See the [source mapping](docs/control-mapping.md), [architecture](docs/architecture.md), [threat model](docs/threat-model.md), [case study](docs/case-study.md) and [interview notes](docs/interview.md).

For a separate authorised local lab, use a separate database and run `DEMO_MODE=false make run`. Preview JSON under Evidence before saving. Use only fictional aliases. Saving a new alias registers a lab device with its Windows version marked unreported. Identity is fixed to the analyst in this mode. The optional Windows script previews selected software for an explicitly supplied alias, for example `./collector/Export-Lab.ps1 -AliasName FIN-LT-014`. Add `-Save` to write local-data/inventory.json. The fictional product normally yields an empty array. Run the mocked test with Pester 5 using `Invoke-Pester ./collector`. Windows operation and live hosting remain unverified.
