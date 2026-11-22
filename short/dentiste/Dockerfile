# Backend « prospection » (plan v5, local) : CLI, worker (tâches + archivage) et API /v1.
# Construire : docker compose build   ·   Avec LibreOffice (DOCX) : --build-arg WITH_LIBREOFFICE=1
FROM ghcr.io/astral-sh/uv:0.9 AS uv

FROM python:3.12-slim
ARG WITH_LIBREOFFICE=0
RUN apt-get update \
 && apt-get install -y --no-install-recommends libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b fonts-dejavu-core tzdata \
 && if [ "$WITH_LIBREOFFICE" = "1" ]; then apt-get install -y --no-install-recommends libreoffice-writer-nogui; fi \
 && rm -rf /var/lib/apt/lists/*
COPY --from=uv /uv /usr/local/bin/uv

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
COPY templates ./templates
COPY deploy/worker.sh ./deploy/worker.sh
RUN uv sync --frozen --no-dev && mkdir -p /data /app/plans

# Données (archive immuable, caches, sorties) : toujours sur un volume, jamais dans l'image.
ENV PROSPECTION_DATA_DIR=/data PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1 TZ=Europe/Paris
RUN useradd --create-home --uid 1000 app && chown app /data /app/plans
USER app
EXPOSE 8000
ENTRYPOINT ["/app/deploy/worker.sh"]
