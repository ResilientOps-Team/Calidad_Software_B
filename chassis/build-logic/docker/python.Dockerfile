# syntax=docker/dockerfile:1
# Imagen base del chasis para servicios Python / FastAPI (PLT-20).
# Copia este archivo a services/<servicio>/Dockerfile y ajusta PORT.
# Espera: pyproject.toml instalable con `pip install .` y un módulo con la app ASGI
# (por defecto main:app, cambiable con la variable ATED_APP).

ARG PYTHON_VERSION=3.12

# --- Etapa 1: instala el servicio y sus dependencias en /install -------------------------
FROM python:${PYTHON_VERSION}-slim-trixie AS build
WORKDIR /build
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir --prefix=/install .

# --- Etapa 2: imagen final sin herramientas de build ---------------------------------------
FROM python:${PYTHON_VERSION}-slim-trixie
ARG PORT=8000
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ATED_PORT=${PORT} \
    ATED_APP=main:app
RUN apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --create-home --uid 10001 ated
COPY --from=build /install /usr/local
USER 10001
EXPOSE ${PORT}
HEALTHCHECK --interval=10s --timeout=3s --start-period=15s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"ATED_PORT\"]}/health', timeout=2)"
CMD ["sh", "-c", "exec uvicorn \"$ATED_APP\" --host 0.0.0.0 --port \"$ATED_PORT\""]
