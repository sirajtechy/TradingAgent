# MyTradingSpace on Render — one image with Python pipelines + Next.js Research Lab.
# Build context: repo root  (render.yaml: dockerContext: .  dockerfilePath: deploy/render/Dockerfile)

# ---- stage 1: dashboard build -------------------------------------------------
FROM node:20-bookworm-slim AS dashboard
WORKDIR /app/apps/backtest-dashboard
COPY apps/backtest-dashboard/package.json apps/backtest-dashboard/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY apps/backtest-dashboard/ ./
RUN npm run build

# ---- stage 2: runtime ---------------------------------------------------------
FROM python:3.11-slim-bookworm
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    NEXT_TELEMETRY_DISABLED=1 \
    MYTRADING_PYTHON=/usr/local/bin/python3 \
    PORT=3055

# Node runtime for `next start`, plus supercronic for in-container schedules.
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl ca-certificates gnupg tini \
 && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
 && apt-get install -y --no-install-recommends nodejs \
 && curl -fsSL -o /usr/local/bin/supercronic \
      https://github.com/aptible/supercronic/releases/download/v0.2.33/supercronic-linux-amd64 \
 && chmod +x /usr/local/bin/supercronic \
 && apt-get purge -y gnupg && apt-get autoremove -y && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY deploy/render/requirements-render.txt deploy/render/
RUN pip install -r deploy/render/requirements-render.txt

COPY . .
COPY --from=dashboard /app/apps/backtest-dashboard/.next ./apps/backtest-dashboard/.next
COPY --from=dashboard /app/apps/backtest-dashboard/node_modules ./apps/backtest-dashboard/node_modules
RUN chmod +x bin/mts deploy/render/*.sh

# Generated artifacts live here; mount the Render persistent disk on this path.
VOLUME ["/app/data/output"]
EXPOSE 3055

ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["deploy/render/start.sh"]
