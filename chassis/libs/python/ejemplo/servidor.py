"""Servidor de ejemplo: un servicio mínimo con el chasis, para la prueba de conformidad.

    ATED_JWT_SECRET=desarrollo uvicorn servidor:app --app-dir chassis/libs/python/ejemplo
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, FastAPI

from ated_chasis import Usuario, leer_config
from ated_chasis.adaptador_fastapi import instalar_chasis, requiere_rol

config = leer_config("ejemplo-chasis-python", "0.1.0", 8000)
app = FastAPI(title="Ejemplo del chasis Python")
chasis = instalar_chasis(app, config)


@app.get("/api/v1/saludo")
def saludo(usuario: Annotated[Usuario, Depends(requiere_rol())]) -> dict[str, str]:
    return {"mensaje": f"Hola, {usuario.id}", "rol": usuario.rol}


@app.post("/api/v1/avisos", status_code=202, dependencies=[Depends(requiere_rol("autoridad"))])
def avisar() -> dict[str, str]:
    return {"estado": "aceptado"}
