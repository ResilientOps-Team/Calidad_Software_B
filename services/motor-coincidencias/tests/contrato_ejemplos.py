"""Los ejemplos del contrato (api/openapi.yaml) como pruebas (MOT-08, decision D5).

Uso: contrato_ejemplos.py <motor> <openapi.yaml> <puerto>

1. Sin servidor: cada ejemplo de peticion y de respuesta valida contra su esquema
   (JSON Schema 2020-12, el dialecto de OpenAPI 3.1).
2. Con el motor en marcha: cada peticion de ejemplo da, identico, el 200 del mismo
   nombre; y cada error que se puede provocar desde fuera da su ejemplo, salvo el
   trace_id (que cambia en cada peticion).

Necesita PyYAML y jsonschema (apt: python3-yaml python3-jsonschema). Si faltan, la
prueba se omite (codigo 77, SKIP_RETURN_CODE en CTest), salvo con
MOTOR_CONTRATO_OBLIGATORIO=1, que la hace fallar: asi el job de CI no la salta.
"""

import json
import os
import re
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request

OMITIDA = 77

try:
    import yaml
    from jsonschema import Draft202012Validator
except ImportError as error:
    if os.environ.get("MOTOR_CONTRATO_OBLIGATORIO") == "1":
        sys.exit(f"falta {error.name}: apt install python3-yaml python3-jsonschema")
    print(f"omitida: falta {error.name} (apt install python3-yaml python3-jsonschema)")
    sys.exit(OMITIDA)

JSON = "application/json"
PROBLEMA = "application/problem+json"
METODOS = ("get", "post", "put", "patch", "delete", "options", "head")

# Peticiones que producen cada ejemplo de error; el contrato solo trae la respuesta.
# (ruta, Content-Type, cuerpo, ejemplo): el ejemplo es (ruta, codigo, nombre) para
# los de una operacion o el nombre de la respuesta comun en components/responses.
ERRORES = [
    ("/api/v1/normalizar", JSON, {"valores": ["José", "   "]},
     ("/api/v1/normalizar", "422", "valor-vacio")),
    ("/api/v1/comparar", JSON,
     {"a": {"id": "A", "nombres": "Ana", "apellido_paterno": "Paz"},
      "b": {"id": "B", "nombres": "Ana", "apellido_paterno": "Paz",
            "fecha_nacimiento": "1990-02-30"}},
     ("/api/v1/comparar", "422", "fecha-inexistente")),
    ("/api/v1/agrupar", JSON,
     {"umbral": 0.5,
      "registros": [{"id": i, "nombres": "Ana", "apellido_paterno": "Paz"}
                    for i in ("MINSA-000123", "MINSA-000124", "MINSA-000125", "MINSA-000123")]},
     ("/api/v1/agrupar", "422", "umbral-e-id-repetido")),
    ("/api/v1/normalizar", JSON, b'{"valores":["\xc3\x28"]}', "JsonInvalido"),
    ("/api/v1/normalizar", JSON, b" " * (16 * 1024 * 1024 + 1), "CuerpoDemasiadoGrande"),
    ("/api/v1/normalizar", "text/plain", b'{"valores":["A"]}', "TipoNoSoportado"),
    ("/api/v1/no-existe", JSON, b"{}", "OtroError"),
]

fallas = []


def informar(ok, que, detalle=""):
    print(f"  [{'OK' if ok else 'FALLA'}] {que}" + (f": {detalle}" if detalle and not ok else ""))
    if not ok:
        fallas.append(que)


def respuesta(contrato, r):
    """Resuelve una respuesta que es un $ref a components/responses."""
    if "$ref" in r:
        return contrato["components"]["responses"][r["$ref"].rsplit("/", 1)[-1]]
    return r


def validador(contrato, esquema):
    # Los $ref '#/components/...' se resuelven contra la raiz del esquema: se le
    # agregan los components del contrato (palabra desconocida, se ignora).
    return Draft202012Validator(dict(esquema, components=contrato["components"]))


def validar_ejemplos(contrato):
    for ruta, operaciones in contrato["paths"].items():
        for metodo, op in operaciones.items():
            if metodo not in METODOS:
                continue
            for tipo, contenido in op.get("requestBody", {}).get("content", {}).items():
                for nombre, ej in contenido.get("examples", {}).items():
                    errores = list(validador(contrato, contenido["schema"]).iter_errors(ej["value"]))
                    informar(not errores, f"esquema: {metodo.upper()} {ruta} peticion {nombre}",
                             errores[0].message if errores else "")
            for codigo, r in op.get("responses", {}).items():
                for tipo, contenido in respuesta(contrato, r).get("content", {}).items():
                    for nombre, ej in contenido.get("examples", {}).items():
                        errores = list(validador(contrato, contenido["schema"]).iter_errors(ej["value"]))
                        informar(not errores, f"esquema: {metodo.upper()} {ruta} {codigo} {nombre}",
                                 errores[0].message if errores else "")


def enviar(base, ruta, tipo, cuerpo):
    datos = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo).encode()
    peticion = urllib.request.Request(base + ruta, data=datos, method="POST",
                                      headers={"Content-Type": tipo})
    try:
        with urllib.request.urlopen(peticion, timeout=30) as r:
            return r.status, r.headers.get("Content-Type"), json.load(r)
    except urllib.error.HTTPError as r:
        return r.code, r.headers.get("Content-Type"), json.load(r)


def probar_exitos(contrato, base):
    for ruta, operaciones in contrato["paths"].items():
        op = operaciones.get("post")
        if not op:
            continue
        peticiones = op["requestBody"]["content"][JSON]["examples"]
        respuestas = op["responses"]["200"]["content"][JSON]["examples"]
        informar(set(peticiones) == set(respuestas), f"{ruta}: cada peticion de ejemplo tiene su 200",
                 f"{sorted(peticiones)} frente a {sorted(respuestas)}")
        for nombre, ej in peticiones.items():
            if nombre not in respuestas:
                continue
            estado, tipo, cuerpo = enviar(base, ruta, JSON, ej["value"])
            esperado = respuestas[nombre]["value"]
            informar(estado == 200 and tipo == JSON and cuerpo == esperado, f"{ruta} {nombre}",
                     f"{estado} {tipo} {json.dumps(cuerpo, ensure_ascii=False)}")


def ejemplo_de_error(contrato, donde):
    if isinstance(donde, str):
        r = contrato["components"]["responses"][donde]
    else:
        ruta, codigo, nombre = donde
        r = respuesta(contrato, contrato["paths"][ruta]["post"]["responses"][codigo])
        return r["content"][PROBLEMA]["examples"][nombre]["value"]
    return next(iter(r["content"][PROBLEMA]["examples"].values()))["value"]


def probar_errores(contrato, base):
    for ruta, tipo_peticion, cuerpo, donde in ERRORES:
        esperado = dict(ejemplo_de_error(contrato, donde))
        estado, tipo, real = enviar(base, ruta, tipo_peticion, cuerpo)
        traza = real.pop("trace_id", "")
        esperado.pop("trace_id", None)
        nombre = donde if isinstance(donde, str) else f"{donde[1]} {donde[2]}"
        informar(estado == esperado["status"] and tipo == PROBLEMA and real == esperado
                 and re.fullmatch("[0-9a-f]{32}", traza) is not None,
                 f"{ruta} {nombre}", f"{estado} {tipo} {json.dumps(real, ensure_ascii=False)}")


def esperar_listo(base, proceso):
    for _ in range(100):  # hasta 5 s
        if proceso.poll() is not None:
            sys.exit(f"el motor termino al arrancar con codigo {proceso.returncode}")
        try:
            with urllib.request.urlopen(base + "/ready", timeout=1) as r:
                if r.status == 200:
                    return
        except OSError:
            pass
        time.sleep(0.05)
    sys.exit("el motor no estuvo listo en 5 s")


def main():
    motor, ruta_contrato, puerto = sys.argv[1:4]
    with open(ruta_contrato, encoding="utf-8") as archivo:
        contrato = yaml.safe_load(archivo)

    print("Ejemplos contra sus esquemas:")
    validar_ejemplos(contrato)

    base = f"http://127.0.0.1:{puerto}"
    entorno = dict(os.environ, ATED_PORT=puerto)
    proceso = subprocess.Popen([motor], env=entorno, stdout=subprocess.DEVNULL)
    try:
        esperar_listo(base, proceso)
        print("Peticiones de ejemplo contra el motor:")
        probar_exitos(contrato, base)
        print("Errores del contrato contra el motor:")
        probar_errores(contrato, base)
    finally:
        proceso.send_signal(signal.SIGTERM)
        codigo = proceso.wait(timeout=10)
    informar(codigo == 0, "el motor termina con 0 tras SIGTERM", f"codigo {codigo}")

    if fallas:
        sys.exit(f"{len(fallas)} falla(s)")
    print("Todos los ejemplos del contrato se cumplen.")


if __name__ == "__main__":
    main()
