# syntax=docker/dockerfile:1
FROM python:3.15.2-slim AS build
WORKDIR /build
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir --prefix=/install .

FROM python:3.15.2-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 ATED_PORT=8083
RUN useradd --create-home --uid 10001 ated
COPY --from=build /install /usr/local
USER ated
EXPOSE 8083
HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen(f'http://localhost:{os.environ[\"ATED_PORT\"]}/health', timeout=2)"
# EVT-09: aplica las migraciones de Alembic (solo con ATED_REPOSITORIO=cockroach) y luego arranca.
CMD ["sh", "-c", "python -m infrastructure.migrar && exec uvicorn main:app --host 0.0.0.0 --port ${ATED_PORT}"]
