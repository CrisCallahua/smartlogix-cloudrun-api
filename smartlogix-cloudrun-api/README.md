# SmartLogix Academy – Cloud Run + BigQuery

**Stack**: FastAPI + SQLAlchemy + Cloud SQL (PostgreSQL) + Cloud Run + BigQuery + Cloud Function (sync) + Looker Studio

## Parte 1 – API (Cloud Run)

### Variables de entorno
- `DB_USER`, `DB_PASS`, `DB_NAME`
- `INSTANCE_CONNECTION_NAME` = `project:region:instance`
- `USE_DIRECT_TCP` = `false` en Cloud Run; `true` local
- (Opcional) `PRIVATE_IP=true` si usas IP privada

### Despliegue rápido

```bash
# 1) Habilitar APIs
gcloud services enable run.googleapis.com sqladmin.googleapis.com secretmanager.googleapis.com   artifactregistry.googleapis.com cloudbuild.googleapis.com bigquery.googleapis.com scheduler.googleapis.com

# 2) Crear secretos para credenciales
echo -n 'dbuser' | gcloud secrets create db-user --data-file=-
echo -n 'dbpass' | gcloud secrets create db-pass --data-file=-

# 3) Construir e implementar
gcloud builds submit --config=cloudbuild.yaml --substitutions=_LOCATION=us-central1
```

> Asegúrate de agregar la instancia Cloud SQL con `--add-cloudsql-instances` (o desde la UI) y otorgar a la cuenta de servicio de Cloud Run el rol `Cloud SQL Client`.

### Endpoints
- `POST /students` – Crea estudiante `{nombre, correo}`
- `POST /courses` – Crea curso `{titulo, descripcion?}`
- `POST /enrollments` – Matricula `{student_id, course_id}` (estado=Activo, puntaje=100)
- `PUT /enrollments/{id}` – Actualiza `{estado, puntaje?}` (por ejemplo estado Inactivo)
- `GET /students/{id}/enrollments` – Lista matrículas (incluye datos del curso)
- `GET /healthz` – Salud

### Base de datos
Ejecuta `sql/schema_postgres.sql` una sola vez (Cloud Shell o cliente psql).

## Parte 2 – BigQuery (Replicación + Análisis)

### Dataset
Crea `academy_dataset` en BigQuery.

```bash
bq --location=US mk --dataset ${PROJECT_ID}:academy_dataset
```

### Opción A (rápida): Cloud Function con Scheduler (cada 15 min)

La función:
1. Lee `students`, `courses`, `enrollments` desde Cloud SQL.
2. Sube data a tablas BigQuery homónimas (`academy_dataset.students`, etc.) usando cargas por *truncate/replace* (idempotente).
3. Puede cambiarse a MERGE si se desea incremental.

Desplegar:
```bash
gcloud functions deploy bq-sync-enrollments   --gen2 --runtime=python311 --region=us-central1   --source=function_bq_sync --entry-point=sync_to_bq   --trigger-http --allow-unauthenticated   --set-env-vars=PROJECT_ID=$PROJECT_ID,DATASET=academy_dataset,DB_NAME=academy,USE_DIRECT_TCP=false   --set-secrets=DB_USER=db-user:latest,DB_PASS=db-pass:latest   --add-cloudsql-instances=$PROJECT_ID:us-central1:INSTANCE
```

Programar cada 15 min:
```bash
gcloud scheduler jobs create http bq-sync-enrollments-job   --schedule="*/15 * * * *" --http-method=GET   --uri="https://REGION-PROJECT_ID.cloudfunctions.net/bq-sync-enrollments"
```

### Opción B: BigQuery Data Transfer (Datastream/Cloud SQL → BigQuery)
Para nota teórica, documenta que puedes usar Datastream (CDC) hacia BigQuery; en el examen basta con Opción A.

### Consulta de ejemplo (totales y promedios)
```sql
SELECT 
  c.titulo,
  COUNTIF(e.estado = 'Activo') AS total_activos,
  AVG(e.puntaje) AS promedio_puntaje
FROM `academy_dataset.enrollments` e
JOIN `academy_dataset.courses` c ON e.course_id = c.id
GROUP BY c.titulo
ORDER BY total_activos DESC;
```

## Parte 3 – Dashboard (Looker Studio)
1. En Looker Studio → Crear → Fuente de datos → BigQuery → selecciona `academy_dataset` y la tabla `enrollments` (y `courses` si haces *blend*).
2. Gráfico de barras: *Dimension* = `titulo` (de cursos), *Métrica* = `COUNTIF(estado="Activo")`.
3. Indicador: *Métrica* = `AVG(puntaje)` (por curso o global).
4. (Opcional) Filtro por `estado` y por rango de `fecha_matricula`.

## Pregunta creativa (IA + Cloud)
- **Predicción de deserción con Vertex AI AutoML Tabular**: features = historial de matrículas, puntaje, actividad; output = prob. de inactividad. Desencadena alertas y recomendaciones por email.
- **Chatbot (Dialogflow CX) + Cloud Run**: consultas de estudiantes sobre sus cursos, con Webhooks a la API.

## Seguridad e IAM
- Cloud Run SA: `Cloud SQL Client`, `Secret Manager Secret Accessor`.
- Function SA: `BigQuery Data Editor`, `Cloud SQL Client`, `Secret Manager Secret Accessor`.
- Habilita AutN/Z en la API si deseas: IAP, OIDC tokens.

## Pruebas rápidas (local)
```bash
export $(cat .env | xargs)  # usa .env.example
uvicorn app.main:app --reload
# Probar:
curl -X POST :8000/students -H 'content-type: application/json' -d '{"nombre":"Ana","correo":"ana@test.com"}'
```

## Entrega
- **GitHub**: sube todo este repo.
- **Capturas**: Cloud Run desplegado, Cloud Function ejecutada, BigQuery dataset con tablas.
- **Documento**: describe arquitectura, pasos, costos aproximados y equipo.
