"""Catálogos ficticios con los que se arman las personas sintéticas.

Los nombres y apellidos son frecuentes en el Perú, pero las combinaciones son aleatorias: ningún
registro corresponde a una persona real (Ley N.º 29733).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Ubigeo:
    codigo: str
    departamento: str
    provincia: str
    distrito: str


# TODO(DAT-02): reemplazar esta semilla por el catálogo completo del INEI de data/ubigeo/.
# Mismos distritos que la semilla de services/eventos-trazabilidad, con tildes.
UBIGEOS: tuple[Ubigeo, ...] = (
    Ubigeo("010101", "AMAZONAS", "CHACHAPOYAS", "CHACHAPOYAS"),
    Ubigeo("020101", "ÁNCASH", "HUARAZ", "HUARAZ"),
    Ubigeo("030101", "APURÍMAC", "ABANCAY", "ABANCAY"),
    Ubigeo("040101", "AREQUIPA", "AREQUIPA", "AREQUIPA"),
    Ubigeo("050101", "AYACUCHO", "HUAMANGA", "AYACUCHO"),
    Ubigeo("060101", "CAJAMARCA", "CAJAMARCA", "CAJAMARCA"),
    Ubigeo("070101", "CALLAO", "CALLAO", "CALLAO"),
    Ubigeo("080101", "CUSCO", "CUSCO", "CUSCO"),
    Ubigeo("090101", "HUANCAVELICA", "HUANCAVELICA", "HUANCAVELICA"),
    Ubigeo("100101", "HUÁNUCO", "HUÁNUCO", "HUÁNUCO"),
    Ubigeo("110101", "ICA", "ICA", "ICA"),
    Ubigeo("120101", "JUNÍN", "HUANCAYO", "HUANCAYO"),
    Ubigeo("130101", "LA LIBERTAD", "TRUJILLO", "TRUJILLO"),
    Ubigeo("140101", "LAMBAYEQUE", "CHICLAYO", "CHICLAYO"),
    Ubigeo("150101", "LIMA", "LIMA", "LIMA"),
    Ubigeo("150122", "LIMA", "LIMA", "MIRAFLORES"),
    Ubigeo("150131", "LIMA", "LIMA", "SAN ISIDRO"),
    Ubigeo("160101", "LORETO", "MAYNAS", "IQUITOS"),
    Ubigeo("170101", "MADRE DE DIOS", "TAMBOPATA", "TAMBOPATA"),
    Ubigeo("180101", "MOQUEGUA", "MARISCAL NIETO", "MOQUEGUA"),
    Ubigeo("190101", "PASCO", "PASCO", "CHAUPIMARCA"),
    Ubigeo("200101", "PIURA", "PIURA", "PIURA"),
    Ubigeo("210101", "PUNO", "PUNO", "PUNO"),
    Ubigeo("211101", "PUNO", "SAN ROMÁN", "JULIACA"),
    Ubigeo("220101", "SAN MARTÍN", "MOYOBAMBA", "MOYOBAMBA"),
    Ubigeo("230101", "TACNA", "TACNA", "TACNA"),
    Ubigeo("240101", "TUMBES", "TUMBES", "TUMBES"),
    Ubigeo("250101", "UCAYALI", "CORONEL PORTILLO", "CALLERÍA"),
)

NOMBRES_MASCULINOS: tuple[str, ...] = (
    "José", "Juan", "Luis", "Carlos", "Jorge", "Miguel", "Víctor", "Ángel", "Jesús", "Julián",
    "Raúl", "Martín", "César", "Óscar", "Andrés", "Héctor", "Iván", "Joaquín", "Rubén",
    "Sebastián", "Pedro", "Pablo", "Manuel", "Fernando", "Ricardo", "Alberto", "Hugo", "Wilber",
    "Edwin", "Efraín",
)

NOMBRES_FEMENINOS: tuple[str, ...] = (
    "María", "Rosa", "Carmen", "Ana", "Elena", "Lucía", "Sofía", "Inés", "Mónica", "Verónica",
    "Raquel", "Beatriz", "Patricia", "Gladys", "Yolanda", "Ruth", "Flor", "Nélida", "Zoila",
    "Dina", "Silvia", "Teresa", "Julia", "Isabel", "Ángela", "Marleni", "Yesenia", "Lourdes",
    "Noemí", "Celia",
)

# Incluye apellidos compuestos ("De la Cruz") y apellidos que cambian con una tilde o una letra
# (Núñez/Nuñes, Flores/Florez, Huamán/Guamán): son los casos que el motor debe resolver.
APELLIDOS: tuple[str, ...] = (
    "Quispe", "Mamani", "Huamán", "Condori", "Ccahuana", "Ticona", "Chambi", "Apaza", "Choque",
    "Ñahui", "Yupanqui", "Huanca", "Cusi", "Pari", "Ayala", "Ccori", "Llanos", "Vilca", "Huillca",
    "García", "Rodríguez", "Flores", "Sánchez", "Rojas", "Díaz", "Torres", "Ramírez", "Vásquez",
    "Gómez", "Chávez", "Castillo", "Mendoza", "Núñez", "Pérez", "López", "Gonzáles", "Ruiz",
    "Vargas", "Ramos", "Cruz", "Gutiérrez", "Ortiz", "Córdova", "Salazar", "Ríos", "Espinoza",
    "Zavala", "Benítez", "Villanueva", "Valverde", "Saavedra", "Ibáñez", "Peña", "Güere",
    "De la Cruz", "Del Castillo", "Paz", "Soto", "Medina", "Cárdenas",
)

# (cultivo, peso). La fresa pesa más: es el caso de la campaña masiva de notificaciones.
CULTIVOS: tuple[tuple[str, float], ...] = (
    ("Fresa", 18), ("Papa", 16), ("Maíz", 12), ("Arroz", 9), ("Café", 8), ("Cacao", 7),
    ("Palta", 7), ("Quinua", 6), ("Uva", 5), ("Espárrago", 4), ("Mango", 4), ("Arándano", 4),
)

ACTIVIDADES_PRODUCE: tuple[str, ...] = (
    "PESCA ARTESANAL", "ACUICULTURA", "PROCESAMIENTO PESQUERO", "MYPE TEXTIL",
    "MYPE METALMECÁNICA", "MYPE ALIMENTOS", "CARPINTERÍA", "ARTESANÍA",
)
