# Deployment and operations

The [live interactive demo](https://essentialguard-bjg6.onrender.com/) runs in Render Singapore from the EssentialGuard GitHub repository. Render serves the React build and FastAPI from one HTTPS origin. Its managed PostgreSQL 17 instance is private to the workspace. [GitHub Pages](https://vukhanh732.github.io/essentialguard/) hosts the permanent recorded walkthrough and sample PDF.

## Lifecycle and costs

Render reported the current **Free** PostgreSQL instance expires on **17 January 2027 at 23:20 AEDT**. At expiry the application loses database access. Render documents a 14-day upgrade grace period before deletion. Free web services also idle and can take time to wake. [Render free-tier limits](https://render.com/docs/free)

For a durable low-cost deployment, keep the same Docker web service and use Render's entry-level paid PostgreSQL plan in the same region. The published compute rates on 19 December 2026 are **US$6/month** for the smallest paid database compute and **US$7/month** for Starter web compute if a cold start is unacceptable. Storage, bandwidth, taxes and workspace fees may be separate. Review a current quote and backup support before approving any change. [Render pricing](https://render.com/pricing)

For a strict zero budget, keep GitHub Pages as the permanent link and evaluate a free managed PostgreSQL provider as a separate deployment decision. Cold starts, free limits and external network rules still apply. [Neon free plan](https://neon.com/pricing)

## Deploy or roll back

Deployments are manual. The [Render Blueprint](https://render.com/deploy?repo=https://github.com/vukhanh732/essentialguard) provisions a free web service and free database for a new installation. For the existing service, review the commit and trigger a manual deploy after CI passes. The container applies Alembic migrations at startup and Render checks `/api/v1/ready` before serving traffic. Render supplies the HTTPS origin and the private database URL. [Render dashboard](https://dashboard.render.com/web/srv-dciiai6k1f9s73b4egng)

Smoke-test a fresh session over HTTPS. Open About, start a guided case, reject the pre-fix snapshot, verify with fresh inventory, and download the PDF. Switch clients on Reports to check scope. For an application regression, roll back from the service’s deploy page. Render rollback does not undo schema changes, so review compatibility and recovery before applying any incompatible migration.

## Local parity

Run `make demo` from the repository root. Compose binds the app and database to loopback. Open `http://localhost:8000` and use `docker compose --profile app logs app` for startup and migration diagnostics. `docker compose --profile app stop` stops the services while keeping the database volume.
