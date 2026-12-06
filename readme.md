# Registro de Mediciones — TP Integrador EVI 2026

Sistema contenerizado con Docker y Docker Compose para registrar y visualizar mediciones de salud (`glucemia`, `frecuencia_cardiaca` y `temperatura`) por paciente. Incluye una API en FastAPI con interfaz web integrada para carga manual, base de datos PostgreSQL aislada en una red interna y dashboards automáticos en Grafana.

## Arquitectura

```mermaid
flowchart LR
    subgraph Host ["Computadora local (127.0.0.1)"]
        User["Navegador / Script simulador"]
    end

    subgraph Frontend ["Red: frontend"]
        API["api (FastAPI)<br/>Puerto 127.0.0.1:8000 -> 8000"]
        Grafana["grafana (Dashboards)<br/>Puerto 127.0.0.1:3000 -> 3000"]
    end

    subgraph Backend ["Red: backend (internal: true)"]
        DB[("db (PostgreSQL 18.7)<br/>Sin puerto publicado")]
    end

    subgraph Volumes ["Volúmenes persistentes"]
        VDB[("db_data")]
        VGraf[("grafana_data")]
    end

    User -->|HTTP Web y API /mediciones| API
    User -->|HTTP Panel| Grafana
    API -->|SELECT, INSERT<br/>rol: api_user| DB
    Grafana -->|SELECT<br/>rol: grafana_user| DB
    DB --- VDB
    Grafana --- VGraf
```

### Decisiones de diseño y seguridad
* **Versiones fijas:** Se fijan las imágenes `python:3.14.10-slim-trixie`, `postgres:18.7-trixie` y `grafana/grafana:11.5.2` (sin usar `latest`) para garantizar reproducibilidad en cualquier equipo.
* **Red interna:** PostgreSQL está conectado únicamente a la red `backend` (`internal: true`) y no publica puertos hacia el host.
* **Exposición controlada:** La API y Grafana publican sus puertos exclusivamente en `127.0.0.1` (acceso local). Para acceso remoto en otra computadora se requeriría un proxy inverso con TLS.
* **Privilegios mínimos:** La API corre dentro del contenedor con un usuario sin privilegios (`appuser`, UID 10001). En PostgreSQL, `api_user` solo tiene permisos `SELECT/INSERT` sobre `mediciones` y `grafana_user` tiene únicamente `SELECT`.
* **Secretos fuera del repositorio:** Las contraseñas se configuran en `.env` (ignorado por Git) a partir de `.env.example`.

## Requisitos previos
* Docker y Docker Compose v2 instalados.
* Python 3.10+ (solo para ejecutar el script simulador de mediciones).

## Despliegue paso a paso

1. **Clonar el repositorio y entrar a la carpeta:**
   ```bash
   git clone <URL_DE_TU_REPOSITORIO>
   cd registro-mediciones
   ```

2. **Crear el archivo de variables de entorno:**
   ```bash
   cp .env.example .env
   ```
   *(En Windows PowerShell: `Copy-Item .env.example .env`)*
   Editá `.env` y asigná contraseñas propias.

3. **Construir y levantar los servicios:**
   ```bash
   docker compose up -d --build
   docker compose ps
   ```
   Esperar a que `db` y `api` figuren en estado `healthy`.

4. **Poblar con mediciones de prueba:**
   ```bash
   python scripts/simular.py
   ```

5. **Verificar accesos:**
   * **Interfaz web (carga de mediciones y botón a dashboards):** `http://127.0.0.1:8000`
   * **Documentación interactiva de la API (Swagger UI):** `http://127.0.0.1:8000/docs`
   * **Grafana (panel directo):** `http://127.0.0.1:3000` (ingresar con `GRAFANA_ADMIN_USER` y `GRAFANA_ADMIN_PASSWORD`, y abrir el dashboard **Registro de Mediciones**).

## Pruebas de persistencia y recuperación

### 1. Persistencia (recrear servicios)
```bash
# Contar registros actuales
docker compose exec -T db psql -U postgres_user -d mediciones -c "SELECT count(*) FROM mediciones;"

# Recrear contenedores sin borrar volúmenes
docker compose down
docker compose up -d

# Verificar que el conteo se mantiene igual
docker compose exec -T db psql -U postgres_user -d mediciones -c "SELECT count(*) FROM mediciones;"
```

### 2. Recuperación (Backup y Restore en otro entorno)
```bash
# Generar respaldo lógico de datos y copiarlo al host
docker compose exec -T db sh -c 'pg_dump -U $POSTGRES_USER -d $POSTGRES_DB --data-only -f /tmp/backup.sql'
docker compose cp db:/tmp/backup.sql ./backup.sql

# Simular entorno limpio (borra contenedores y volúmenes)
docker compose down -v
docker compose up -d

# Restaurar respaldo en la base nueva
docker compose cp ./backup.sql db:/tmp/backup.sql
docker compose exec -T db sh -c 'psql -v ON_ERROR_STOP=1 -U $POSTGRES_USER -d $POSTGRES_DB -f /tmp/backup.sql'
```

### Límites del respaldo y mejoras posibles
* **Tiempo de recuperación (RTO):** ~[completar, ej. 2 segundos] en la prueba local con [completar, ej. 117] registros.
* **Pérdida potencial (RPO):** Al ser un respaldo manual, una falla abrupta perdería las mediciones insertadas desde el último `backup.sql`.
* **Riesgo abierto:** Guardar `backup.sql` en el mismo disco que el servidor no protege ante fallas de hardware.
* **Mejora propuesta:** Programar volcados diarios automáticos y sincronizarlos cifrados hacia un almacenamiento externo.