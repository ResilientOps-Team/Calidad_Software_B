from ejemplo_ci import saludo


def test_saluda_por_nombre() -> None:
    assert saludo("  Ana ") == "Hola, Ana"


def test_sin_nombre_saluda_generico() -> None:
    assert saludo(" ") == "Hola"
    assert saludo(None) == "Hola"
