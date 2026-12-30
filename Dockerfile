FROM node:24-bookworm-slim AS web
RUN npm install --global pnpm@11.25.0
WORKDIR /web
COPY apps/web/ .
RUN pnpm install --frozen-lockfile && pnpm build

FROM python:3.12-slim-bookworm
COPY --from=ghcr.io/astral-sh/uv:0.11.6 /uv /usr/local/bin/uv
WORKDIR /srv/services/api
COPY services/api/ .
RUN uv sync --locked --no-dev && useradd -r -m research
COPY --from=web /web/dist /srv/apps/web/dist
ENV PATH=/srv/services/api/.venv/bin:$PATH PYTHONUNBUFFERED=1 HOSTED=1 MODE=connected
USER research
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8080","--no-proxy-headers","--no-access-log"]
