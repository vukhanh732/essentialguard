# Release procedure

The local Docker Compose release serves one origin at http://localhost:8000. Use `make demo` and wait for both health checks. Use `docker compose --profile app logs app` to diagnose a migration error. Stop with `docker compose --profile app stop`. Keep the database volume.

## Proposed Render deployment

External publication and costs require owner approval. No hosted deployment has been performed. Reviewed Render’s [Docker](https://render.com/docs/docker), [web service](https://render.com/docs/web-services), [PostgreSQL connection](https://render.com/docs/postgresql-creating-connecting) and [rollback](https://render.com/docs/rollbacks) guidance on 18 December 2026.

1. After approval, push the reviewed revision to the intended repository. Create a private managed PostgreSQL database and a Docker web service in the same region. Use the repository root Dockerfile. Choose one instance and explicit memory and spending limits. Disable automatic deployment while staging.
2. Store the internal database URL as a secret named DATABASE_URL. Replace its postgresql:// scheme with postgresql+psycopg:// and preserve URL encoding. Set DEMO_MODE=true and APP_ORIGIN to the exact public HTTPS origin without a trailing slash. Keep TLS termination at Render. The image binds PORT and serves SPA, assets and API together. Exclude lab files and credentials.
3. Back up the database and check restore access. The entrypoint runs Alembic before serving. Use one migration runner. Configure /api/v1/ready as the health check. Add edge request and creation limits before allowing unrestricted traffic.
4. In a fresh browser inspect the HTTPS cookie flags, open the guided case, reject pre-fix evidence, close with fresh evidence and download both PDFs. Check Coral Works and a separate private window for isolation. Check /api/v1/health and /api/v1/ready. Verify synthetic uploads only.
5. If a release fails, stop new traffic and roll back to the previous successful image in the Events dashboard. Application rollback leaves schema changes in place. For incompatible schema changes restore a verified backup into a separate database, repoint the secret and repeat smoke tests before reopening.
