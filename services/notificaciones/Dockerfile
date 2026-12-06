# syntax=docker/dockerfile:1
# Una sola imagen para la API y el worker: el worker la usa con `python -m worker`.
FROM python:3.12.7-slim AS build
WORKDIR /build
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir --prefix=/install .

FROM python:3.12.7-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 ATED_PORT=8084
RUN useradd --create-home --uid 10001 ated
COPY --from=build /install /usr/local
USER ated
EXPOSE 8084
HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen(f'http://localhost:{os.environ[\"ATED_PORT\"]}/health', timeout=2)"
CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port ${ATED_PORT}"]
