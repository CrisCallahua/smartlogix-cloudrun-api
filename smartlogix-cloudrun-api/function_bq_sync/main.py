import os
from google.cloud import bigquery
from sqlalchemy import create_engine, text
from google.cloud.sql.connector import Connector, IPTypes

PROJECT_ID = os.getenv("PROJECT_ID")
DATASET = os.getenv("DATASET", "academy_dataset")
DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASS")
DB_NAME = os.getenv("DB_NAME", "academy")
INSTANCE_CONNECTION_NAME = os.getenv("INSTANCE_CONNECTION_NAME") or os.getenv("INSTANCE")  # allow either
USE_DIRECT_TCP = os.getenv("USE_DIRECT_TCP", "false").lower() == "true"
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "5432"))

def _engine():
    if USE_DIRECT_TCP:
        uri = f"postgresql+pg8000://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
        return create_engine(uri, pool_pre_ping=True)
    connector = Connector(ip_type=IPTypes.PRIVATE if os.getenv("PRIVATE_IP") else IPTypes.PUBLIC)
    def getconn():
        return connector.connect(INSTANCE_CONNECTION_NAME, "pg8000", user=DB_USER, password=DB_PASS, db=DB_NAME)
    return create_engine("postgresql+pg8000://", creator=getconn, pool_pre_ping=True)

def _bq_client():
    return bigquery.Client(project=PROJECT_ID)

def _load_table(client, table_id, rows, schema):
    # Write-TRUNCATE load using BigQuery InsertAll via load_table_from_json with schema
    job = client.load_table_from_json(rows, table_id, job_config=bigquery.LoadJobConfig(schema=schema, write_disposition="WRITE_TRUNCATE"))
    job.result()

def sync_to_bq(request=None):
    engine = _engine()
    bq = _bq_client()

    # Ensure dataset
    dataset_ref = bigquery.Dataset(f"{PROJECT_ID}.{DATASET}")
    try:
        bq.get_dataset(dataset_ref)
    except Exception:
        bq.create_dataset(dataset_ref, exists_ok=True)

    with engine.connect() as conn:
        # Students
        students = conn.execute(text("SELECT id, nombre, correo, fecha_registro FROM students")).mappings().all()
        # Courses
        courses = conn.execute(text("SELECT id, titulo, descripcion, fecha_creacion FROM courses")).mappings().all()
        # Enrollments
        enrollments = conn.execute(text("SELECT id, student_id, course_id, estado, puntaje, fecha_matricula FROM enrollments")).mappings().all()

    # Define schemas
    students_schema = [
        bigquery.SchemaField("id", "INTEGER"),
        bigquery.SchemaField("nombre", "STRING"),
        bigquery.SchemaField("correo", "STRING"),
        bigquery.SchemaField("fecha_registro", "TIMESTAMP"),
    ]
    courses_schema = [
        bigquery.SchemaField("id", "INTEGER"),
        bigquery.SchemaField("titulo", "STRING"),
        bigquery.SchemaField("descripcion", "STRING"),
        bigquery.SchemaField("fecha_creacion", "TIMESTAMP"),
    ]
    enrollments_schema = [
        bigquery.SchemaField("id", "INTEGER"),
        bigquery.SchemaField("student_id", "INTEGER"),
        bigquery.SchemaField("course_id", "INTEGER"),
        bigquery.SchemaField("estado", "STRING"),
        bigquery.SchemaField("puntaje", "INTEGER"),
        bigquery.SchemaField("fecha_matricula", "TIMESTAMP"),
    ]

    # Load
    _load_table(bq, f"{PROJECT_ID}.{DATASET}.students", [dict(r) for r in students], students_schema)
    _load_table(bq, f"{PROJECT_ID}.{DATASET}.courses", [dict(r) for r in courses], courses_schema)
    _load_table(bq, f"{PROJECT_ID}.{DATASET}.enrollments", [dict(r) for r in enrollments], enrollments_schema)

    return {"status": "ok", "students": len(students), "courses": len(courses), "enrollments": len(enrollments)}
