-- Padrón ciudadano · esquema inicial (PAD-13). Compatible con CockroachDB (dialecto PostgreSQL).

-- Cada CSV importado. "pendiente": los registros se guardaron pero el motor de coincidencias no
-- respondió, así que todavía no se consolidaron en personas.
CREATE TABLE importaciones (
    id                    UUID        PRIMARY KEY,
    fuente                TEXT        NOT NULL CHECK (fuente IN ('MINSA', 'MINAGRI', 'PRODUCE')),
    estado                TEXT        NOT NULL CHECK (estado IN ('completada', 'pendiente')),
    registros_leidos      INT         NOT NULL CHECK (registros_leidos >= 0),
    registros_invalidos   INT         NOT NULL CHECK (registros_invalidos >= 0),
    ciudadanos_nuevos     INT         NOT NULL DEFAULT 0 CHECK (ciudadanos_nuevos >= 0),
    duplicados_fusionados INT         NOT NULL DEFAULT 0 CHECK (duplicados_fusionados >= 0),
    errores               JSONB       NOT NULL DEFAULT '[]',
    creada_en             TIMESTAMPTZ NOT NULL,
    completada_en         TIMESTAMPTZ,
    CHECK ((estado = 'completada') = (completada_en IS NOT NULL))
);

-- Una persona del padrón. El DNI es único: dos personas con el mismo DNI no pueden existir
-- (RNF-PAD-03). Varias personas sin DNI sí: en SQL, NULL no choca con NULL.
CREATE TABLE ciudadanos (
    id               UUID        PRIMARY KEY,
    dni              TEXT        UNIQUE CHECK (dni ~ '^[0-9]{8}$'),
    nombres          TEXT        NOT NULL,
    apellido_paterno TEXT        NOT NULL,
    apellido_materno TEXT,
    fecha_nacimiento DATE,
    ubigeo           TEXT        CHECK (ubigeo ~ '^[0-9]{6}$'),
    creado_en        TIMESTAMPTZ NOT NULL
);

-- Para buscar candidatos a fusión: las personas con la misma fecha de nacimiento.
CREATE INDEX ix_ciudadanos_fecha_nacimiento ON ciudadanos (fecha_nacimiento);

-- Una fila válida de una fuente: el linaje de cada dato. Guarda la fila cruda (datos) y la
-- limpia, para poder consolidar más tarde una importación pendiente. ciudadano_id es NULL
-- mientras la importación está pendiente; orden es la posición de la fila en el CSV.
CREATE TABLE registros_fuente (
    id                UUID        PRIMARY KEY,
    importacion_id    UUID        NOT NULL REFERENCES importaciones (id),
    ciudadano_id      UUID        REFERENCES ciudadanos (id),
    orden             INT         NOT NULL,
    fuente            TEXT        NOT NULL CHECK (fuente IN ('MINSA', 'MINAGRI', 'PRODUCE')),
    codigo_origen     TEXT        NOT NULL,
    dni               TEXT        CHECK (dni ~ '^[0-9]{8}$'),
    nombres           TEXT        NOT NULL,
    apellido_paterno  TEXT        NOT NULL,
    apellido_materno  TEXT,
    fecha_nacimiento  DATE,
    ubigeo            TEXT,
    cultivo           TEXT,
    region            TEXT,
    hectareas         NUMERIC(12, 2),
    celular           TEXT,
    correo            TEXT,
    datos             JSONB       NOT NULL DEFAULT '{}',
    inconsistencias   TEXT[]      NOT NULL DEFAULT '{}',
    fecha_importacion TIMESTAMPTZ NOT NULL
);

CREATE INDEX ix_registros_ciudadano ON registros_fuente (ciudadano_id);
CREATE INDEX ix_registros_pendientes ON registros_fuente (importacion_id) WHERE ciudadano_id IS NULL;

-- Los productores agrarios (de MINAGRI), uno por persona. Los consume notificaciones por
-- cultivo y región, así que el índice sigue ese filtro. cultivo_clave es el cultivo sin tildes ni
-- mayúsculas ("maíz" → "maiz"): se filtra por ella para no distinguirlas. La región ya se guarda
-- en mayúsculas y sin tildes.
CREATE TABLE productores (
    ciudadano_id  UUID           PRIMARY KEY REFERENCES ciudadanos (id),
    cultivo       TEXT           NOT NULL,
    cultivo_clave TEXT           NOT NULL,
    region        TEXT           NOT NULL,
    correo        TEXT,
    hectareas     NUMERIC(12, 2),
    celular       TEXT
);

CREATE INDEX ix_productores_cultivo_region ON productores (cultivo_clave, region);
