# Registro de Mediciones — TP Integrador EVI 2026

Sistema contenerizado con **Docker** y **Docker Compose** para registrar y visualizar mediciones clínicas (`glucemia`, `frecuencia_cardiaca` y `temperatura`) por paciente. Incluye una API en FastAPI con interfaz web y simulador integrados, base de datos PostgreSQL aislada en una red interna y tableros preconfigurados en Grafana.

## Requisitos previos

- **Git**
- **Docker** y **Docker Compose v2** (no se requiere instalar Python ni dependencias adicionales en el equipo host).

## Despliegue paso a paso

### 1. Clonar el repositorio
```bash
git clone [https://github.com/JavierGunsett/TP-EntornosVirtuales.git](https://github.com/JavierGunsett/TP-EntornosVirtuales.git)
cd TP-EntornosVirtuales
```

### 2. Configurar variables de entorno
Crear el archivo `.env` a partir de la plantilla incluida:

- **Linux / macOS / Git Bash:**
  ```bash
  cp .env.example .env
  ```
- **Windows (PowerShell):**
  ```powershell
  Copy-Item .env.example .env
  ```

*(Opcional)* Editar `.env` para personalizar los usuarios y contraseñas por defecto.

### 3. Construir y levantar los servicios
```bash
docker compose up -d --build
```

Verificar que los contenedores principales estén en estado `healthy` y que el inicializador de Grafana haya finalizado con código `0`:
```bash
docker compose ps -a
```

### 4. Usar la aplicación y verificar accesos
1. **Interfaz Web y Carga de Datos:** abrir `http://127.0.0.1:8000`
   - Hacer clic en **Cargar datos de prueba** para poblar la base automáticamente o registrar mediciones manuales desde el formulario.
2. **Dashboards en Grafana:** hacer clic en **Ir a Dashboards (Grafana) ↗** desde la web (o ingresar a `http://127.0.0.1:3000`). El tablero **Registro de Mediciones** se abre automáticamente como pantalla de inicio:
   - **Acceso solo lectura (*Viewer*):** usuario y clave definidos en `GRAFANA_DB_USER` / `GRAFANA_DB_PASSWORD`.
   - **Acceso administrador (*Admin*):** usuario y clave definidos en `GRAFANA_ADMIN_USER` / `GRAFANA_ADMIN_PASSWORD`.
3. **Documentación interactiva de la API (Swagger UI):** `http://127.0.0.1:8000/docs`

---

## Pruebas de persistencia y recuperación

### 1. Verificar persistencia ante recreación de contenedores
```bash
# 1. Consultar cantidad actual de registros
docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT count(*) FROM mediciones;"'

# 2. Eliminar contenedores y redes (conservando volúmenes) y volver a levantar
docker compose down
docker compose up -d

# 3. Confirmar que los registros siguen intactos
docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT count(*) FROM mediciones;"'
```

### 2. Respaldo (Backup) y Restauración (Restore) ante pérdida total
```bash
# 1. Generar respaldo de datos en UTF-8 dentro del contenedor y copiarlo al host
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --data-only --column-inserts -f /tmp/backup.sql'
docker compose cp db:/tmp/backup.sql ./backup.sql

# 2. Simular desastre borrando contenedores y volúmenes (-v), y levantar en limpio
docker compose down -v
docker compose up -d

# 3. Copiar e inyectar el respaldo en la base recién inicializada
docker compose cp ./backup.sql db:/tmp/backup.sql
docker compose exec -T db sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /tmp/backup.sql'

# 4. Verificar la recuperación de los registros
docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT count(*) FROM mediciones;"'
```

### Límites del respaldo actual
- **Tiempo de recuperación (RTO):** ~2 segundos en pruebas locales (45 registros restaurados).
- **Ventana de pérdida (RPO):** al ejecutarse manualmente bajo demanda, ante una falla abrupta se perderían los datos ingresados después del último `backup.sql`.
- **Mejora para producción:** automatizar volcados periódicos mediante tareas programadas hacia almacenamiento externo cifrado fuera del servidor host.