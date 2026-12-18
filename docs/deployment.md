# Release procedure

The local Docker Compose release serves one origin at http://localhost:8000. Use `make demo` and wait for both health checks. Use `docker compose --profile app logs app` to diagnose a migration error. Stop with `docker compose --profile app stop`. Keep the database volume.

## Render deployment

[Open the Blueprint](https://render.com/deploy?repo=https://github.com/vukhanh732/essentialguard). Check for one free web service and one free PostgreSQL instance in Singapore. If either requires payment, stop. Render sets the external URL and the internal connection string automatically. Automatic redeployment is disabled. Use the service URL with /about after the health check succeeds. [Free PostgreSQL expires after 30 days](https://render.com/docs/free), so keep the static walkthrough as the durable link.

### Manual alternative and operations

The [public walkthrough](https://vukhanh732.github.io/essentialguard/) runs on GitHub Pages from the gh-pages branch. It serves recorded screens and an example PDF. The FastAPI and PostgreSQL service has only been verified locally. The CI template is in docs/github-actions.yml.example. To activate it, copy it to .github/workflows/check.yml using a workflow-authorised account. Reviewed Render’s [Docker](https://render.com/docs/docker), [web service](https://render.com/docs/web-services), [PostgreSQL connection](https://render.com/docs/postgresql-creating-connecting) and [rollback](https://render.com/docs/rollbacks) guidance on 18 December 2026.

1. Check cost and service availability before provisioning. Create a private managed PostgreSQL database and a Docker web service in the same region. Use the repository root Dockerfile. Choose one instance and explicit memory and spending limits. Disable automatic deployment while staging.
2. Store the internal database URL as a secret named DATABASE_URL. Replace its postgresql:// scheme with postgresql+psycopg:// and preserve URL encoding. Set DEMO_MODE=true and APP_ORIGIN to the exact public HTTPS origin without a trailing slash. Keep TLS termination at Render. The image binds PORT and serves SPA, assets and API together. Exclude lab files and credentials.
3. Back up the database and check restore access. The entrypoint runs Alembic before serving. Use one migration runner. Configure /api/v1/ready as the health check. Add edge request and creation limits before allowing unrestricted traffic.
4. In a fresh browser inspect the HTTPS cookie flags, open the guided case, reject pre-fix evidence, close with fresh evidence and download both PDFs. Check Coral Works and a separate private window for isolation. Check /api/v1/health and /api/v1/ready. Verify synthetic uploads only.
5. If a release fails, stop new traffic and roll back to the previous successful image in the Events dashboard. Application rollback leaves schema changes in place. For incompatible schema changes restore a verified backup into a separate database, repoint the secret and repeat smoke tests before reopening.
