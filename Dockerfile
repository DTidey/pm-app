# syntax=docker/dockerfile:1.29.0@sha256:572cebbc2b15e6f84c077742952674889cb63cd5e9b80abdffcbe587b6f19183
# pm-app images (packet 003). Each external image is pinned by version tag and digest (DEC-11).
# Targets: web-dev, proxy-dev, proxy and app. `app` is the last stage, so `docker build .`
# builds the application image.

# ---- Web dependencies (Node 22, the release in web/.nvmrc) ----
FROM node:22.24.0-trixie-slim@sha256:8aab0e10f343ab58893adc2250a47ec2bd1d3bf0d255e2d971a3045abbaea4e1 AS web-deps
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci --no-audit --no-fund

# ---- Production web bundle ----
FROM web-deps AS web-build
COPY web/index.html web/vite.config.ts web/tsconfig.json ./
COPY web/src ./src
COPY web/scripts/check-no-eval.mjs ./scripts/check-no-eval.mjs
RUN npm run build && npm run check:no-eval

# ---- Vite development server (Compose `dev` profile) ----
FROM web-deps AS web-dev
COPY web/index.html web/vite.config.ts web/tsconfig.json ./
# Vite writes its cache and a bundled config file here, as the node user (UID 1000).
RUN mkdir -p node_modules/.vite && chown node:node /web node_modules/.vite
USER 1000:1000
EXPOSE 5173
CMD ["node_modules/.bin/vite", "--host", "0.0.0.0", "--port", "5173", "--strictPort"]

# ---- Nginx base (runs as UID 101 on unprivileged ports) ----
FROM nginxinc/nginx-unprivileged:1.31.7-alpine@sha256:b5047b9b76845eac124358373c6852377c52e4b05834a47647e955dd91cb8f1e AS proxy-base
COPY deploy/nginx/nginx.conf /etc/nginx/nginx.conf
COPY deploy/nginx/snippets/ /etc/nginx/snippets/
RUN rm /etc/nginx/conf.d/default.conf
USER 101:101
EXPOSE 8443

# ---- Development proxy (Compose `dev` profile) ----
FROM proxy-base AS proxy-dev
# Packet 015: the image entry point fills in PM_DEV_HTTPS_PORT, and no other variable, at
# start-up. Compose sets the same port for the listen line and the published port.
ENV NGINX_ENVSUBST_FILTER=^PM_DEV_HTTPS_PORT$ \
    PM_DEV_HTTPS_PORT=8443
COPY deploy/nginx/dev.conf.template /etc/nginx/templates/pm-dev.conf.template
# The entry point runs this check before the template step. A bad port stops the proxy.
COPY --chmod=0755 deploy/nginx/05-pm-check-dev-port.sh /docker-entrypoint.d/
# Packet 066 (DEC-51): the check of the public origin. It writes the include file of the
# public host, which is empty without PM_DEV_PUBLIC_ORIGIN.
COPY --chmod=0755 deploy/nginx/05-pm-check-dev-public-origin.sh /docker-entrypoint.d/

# ---- Production proxy: configuration and the built web bundle ----
FROM proxy-base AS proxy
# The image entry point fills in PM_SERVICE_HOST, and no other variable, at start-up.
ENV NGINX_ENVSUBST_FILTER=^PM_
COPY deploy/nginx/templates/ /etc/nginx/templates/
COPY --chmod=0755 deploy/nginx/05-pm-check-service-host.sh /docker-entrypoint.d/
COPY --from=web-build /web/dist/ /srv/pm-web/

# ---- Python dependencies (build stage only: uv stays here) ----
FROM python:3.14.11-slim-trixie@sha256:03d49e06b761277805c529646a538515c22d7b1e2240fc62b704b0e027a2ae2e AS app-build
COPY --from=ghcr.io/astral-sh/uv:0.13.9@sha256:d3b601f0c7b118bc1753febf7c41cc80981df678445e0254284eecf84db79a7d /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0 \
    UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /app
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=.python-version,target=.python-version \
    uv sync --locked --no-dev --no-install-project
COPY pyproject.toml uv.lock .python-version README.md ./
COPY api/alembic.ini ./api/alembic.ini
COPY api/src ./api/src
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev

# ---- Application image ----
FROM python:3.14.11-slim-trixie@sha256:03d49e06b761277805c529646a538515c22d7b1e2240fc62b704b0e027a2ae2e AS app
RUN groupadd --system --gid 10001 pm \
    && useradd --system --uid 10001 --gid pm --no-create-home --home-dir /nonexistent \
        --shell /usr/sbin/nologin pm
# The code belongs to root, so the application user cannot change it.
COPY --from=app-build /app /app
COPY --chmod=0755 deploy/app/entrypoint.sh /usr/local/bin/pm-entrypoint
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --start-interval=2s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=4)"]
ENTRYPOINT ["pm-entrypoint"]
