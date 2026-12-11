import os
from datetime import datetime
from typing import Literal
from pathlib import Path
from fastapi.responses import HTMLResponse
import psycopg
from fastapi import FastAPI, Query
from pydantic import BaseModel, Field
import random
from datetime import datetime, timedelta, timezone

app = FastAPI(title="Registro de Mediciones")

HTML_PATH = Path(__file__).parent / "index.html"


@app.get("/", response_class=HTMLResponse)
def inicio():
    grafana_port = os.environ.get("GRAFANA_PORT", "3000")
    grafana_url = f"http://127.0.0.1:{grafana_port}/logout"
    return HTML_PATH.read_text(encoding="utf-8").replace("__GRAFANA_URL__", grafana_url)


def conectar():
    return psycopg.connect(
        host=os.environ["DB_HOST"],
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["API_DB_USER"],
        password=os.environ["API_DB_PASSWORD"],
        connect_timeout=5,
    )


class MedicionNueva(BaseModel):
    paciente: str = Field(pattern=r"^P-\d{3}$")
    tipo: Literal["glucemia", "frecuencia_cardiaca", "temperatura"]
    valor: float = Field(gt=0, lt=10000)
    medido_en: datetime | None = None


@app.get("/health")
def health():
    return {"estado": "ok"}


@app.post("/mediciones", status_code=201)
def crear_medicion(m: MedicionNueva):
    with conectar() as conn:
        fila = conn.execute(
            "INSERT INTO mediciones (paciente, tipo, valor, medido_en) "
            "VALUES (%s, %s, %s, COALESCE(%s, now())) RETURNING id",
            (m.paciente, m.tipo, m.valor, m.medido_en),
        ).fetchone()
    return {"id": fila[0]}


@app.get("/mediciones")
def listar_mediciones(limite: int = Query(default=20, ge=1, le=200)):
    with conectar() as conn:
        filas = conn.execute(
            "SELECT id, paciente, tipo, valor, medido_en "
            "FROM mediciones ORDER BY medido_en DESC LIMIT %s",
            (limite,),
        ).fetchall()
    return [
        {"id": f[0], "paciente": f[1], "tipo": f[2],
         "valor": float(f[3]), "medido_en": f[4]}
        for f in filas
    ]


@app.post("/simular", status_code=201)
def simular_mediciones():
    pacientes = ["P-001", "P-002", "P-003"]
    rangos = {
        "glucemia": (75.0, 160.0),
        "frecuencia_cardiaca": (58.0, 105.0),
        "temperatura": (36.1, 38.4),
    }
    ahora = datetime.now(timezone.utc)

    with conectar() as conn:
        total_actual = conn.execute("SELECT count(*) FROM mediciones").fetchone()[0]

        if total_actual == 0:
            marcas = [ahora - timedelta(hours=h) for h in range(24, -1, -6)]
        else:
            marcas = [ahora]

        registros = [
            (paciente, tipo, round(random.uniform(min_v, max_v), 2), marca)
            for marca in marcas
            for paciente in pacientes
            for tipo, (min_v, max_v) in rangos.items()
        ]

        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO mediciones (paciente, tipo, valor, medido_en) "
                "VALUES (%s, %s, %s, %s)",
                registros,
            )

    return {"insertados": len(registros)}