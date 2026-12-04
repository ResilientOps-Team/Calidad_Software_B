# Estándar de configuración

La configuración de cada servicio se lee solo de variables de entorno, con el prefijo `ATED_`
(12-factor).

## Reglas

- Solo variables de entorno con prefijo `ATED_`.
- El archivo `.env.example` está versionado en el repositorio.
- El archivo `.env` nunca se sube (`CONTRIBUTING.md`).

## Qué se externaliza

Las credenciales y las URLs de la base de datos y de los brokers (`README.md`, carpeta
`config/`).

## Requisitos relacionados

Sin secretos en el código: ver el estándar de seguridad (RNF-SEG-02).