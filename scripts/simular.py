import json
import random
import urllib.request
from datetime import datetime, timedelta, timezone

API_URL = "http://127.0.0.1:8000/mediciones"

PACIENTES = ["P-001", "P-002", "P-003"]
RANGOS = {
    "glucemia": (75.0, 160.0),
    "frecuencia_cardiaca": (58.0, 105.0),
    "temperatura": (36.1, 38.4),
}

def enviar_medicion(payload: dict):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        API_URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        return json.loads(resp.read().decode("utf-8"))

def main():
    ahora = datetime.now(timezone.utc)
    total = 0

    # Genera mediciones de las últimas 24 horas (una cada 2 horas por paciente y tipo)
    for horas_atras in range(24, -1, -2):
        marca_tiempo = (ahora - timedelta(hours=horas_atras)).isoformat()
        for paciente in PACIENTES:
            for tipo, (min_v, max_v) in RANGOS.items():
                payload = {
                    "paciente": paciente,
                    "tipo": tipo,
                    "valor": round(random.uniform(min_v, max_v), 2),
                    "medido_en": marca_tiempo,
                }
                res = enviar_medicion(payload)
                total += 1
                print(f"OK id={res['id']} | {paciente} | {tipo}: {payload['valor']}")

    print(f"\nListo: se insertaron {total} mediciones de prueba.")

if __name__ == "__main__":
    main()