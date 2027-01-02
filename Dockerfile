FROM node:24-bookworm-slim AS web
RUN npm install --global pnpm@11.25.0
WORKDIR /web
COPY apps/web/package.json apps/web/pnpm-lock.yaml apps/web/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY apps/web/index.html apps/web/tsconfig.json apps/web/vite.config.ts ./
COPY apps/web/src/ ./src/
COPY apps/web/public/ ./public/
RUN pnpm build

FROM python:3.12-slim-bookworm
COPY --from=ghcr.io/astral-sh/uv:0.11.6 /uv /usr/local/bin/uv
WORKDIR /srv/services/api
COPY services/api/pyproject.toml services/api/uv.lock ./
RUN uv sync --locked --no-dev && useradd -r -m research
COPY services/api/alembic.ini ./
COPY services/api/app/ ./app/
COPY services/api/migrations/ ./migrations/
COPY --from=web /web/dist /srv/apps/web/dist
RUN test -s app/recommendations/service.py \
    && test -s migrations/versions/012_recommendations.py \
    && test -s app/dashboard.py && test -s app/charts.py \
    && test -s /srv/apps/web/dist/manifest.webmanifest \
    && test -s /srv/apps/web/dist/apple-touch-icon.png \
    && test -s /srv/apps/web/dist/index.html
ENV PATH=/srv/services/api/.venv/bin:$PATH PYTHONUNBUFFERED=1 HOSTED=1 MODE=connected
USER research
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8080","--no-proxy-headers","--no-access-log"]
