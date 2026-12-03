CREATE TABLE mediciones (
    id        BIGSERIAL PRIMARY KEY,
    paciente  TEXT NOT NULL CHECK (paciente ~ '^P-[0-9]{3}$'),
    tipo      TEXT NOT NULL CHECK (tipo IN ('glucemia', 'frecuencia_cardiaca', 'temperatura')),
    valor     NUMERIC(6,2) NOT NULL,
    medido_en TIMESTAMPTZ NOT NULL DEFAULT now()
);