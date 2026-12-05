def saludo(nombre: str | None) -> str:
    if not nombre or not nombre.strip():
        return "Hola"
    return f"Hola, {nombre.strip()}"
