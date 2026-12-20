# Public read-only ERP demo: built web UI + FastAPI in one container. FAKE data only, seeded at start.
# Build from the repo root:  docker build -f deploy/Dockerfile -t erp-demo .
FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PETROL_PUMP_DB_PATH=/tmp/pperp-demo.db PPERP_WEB_DIR=/srv/web
WORKDIR /srv/app
COPY deploy/requirements-demo.txt /tmp/requirements-demo.txt
RUN pip install --no-cache-dir -r /tmp/requirements-demo.txt
COPY app/ app/
COPY api/ api/
COPY alembic/ alembic/
COPY alembic.ini pyproject.toml ./
COPY scripts/seed_demo_data.py scripts/seed_demo_data.py
COPY deploy/demo_server.py deploy/demo_server.py
COPY --from=web /web/dist /srv/web
RUN useradd --system --no-create-home demo
USER demo
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/')" || exit 1
# No DEMO_PASSWORD -> a random one is generated and printed once in the container log.
CMD ["python", "deploy/demo_server.py"]
