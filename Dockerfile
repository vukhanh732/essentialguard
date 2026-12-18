FROM node:22-bookworm-slim AS build
WORKDIR /web
COPY web/package*.json ./
RUN npm ci
COPY web/ ./
RUN npm run build
FROM python:3.10-slim
WORKDIR /srv
COPY api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m guard
COPY api/ api/
COPY --from=build /web/dist web/dist
USER guard
CMD ["sh","-ec","alembic -c api/alembic.ini upgrade head && exec uvicorn app.main:app --app-dir api --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]
