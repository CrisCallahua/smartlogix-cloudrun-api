import os
from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import select

from .db import Base, engine, SessionLocal
from . import models, schemas

app = FastAPI(title="SmartLogix Academy API")

# Create tables on startup (for demo simplicity). In prod, use migrations.
@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/healthz")
def healthz():
    return {"status": "ok"}

# POST /students → registrar estudiante
@app.post("/students", response_model=schemas.StudentOut, status_code=201)
def create_student(payload: schemas.StudentCreate, db: Session = Depends(get_db)):
    existing = db.scalar(select(models.Student).where(models.Student.correo == payload.correo))
    if existing:
        raise HTTPException(status_code=409, detail="Correo ya registrado")
    student = models.Student(nombre=payload.nombre, correo=payload.correo)
    db.add(student)
    db.commit()
    db.refresh(student)
    return student

# POST /courses → registrar curso
@app.post("/courses", response_model=schemas.CourseOut, status_code=201)
def create_course(payload: schemas.CourseCreate, db: Session = Depends(get_db)):
    course = models.Course(titulo=payload.titulo, descripcion=payload.descripcion)
    db.add(course)
    db.commit()
    db.refresh(course)
    return course

# POST /enrollments → matricular estudiante
@app.post("/enrollments", response_model=schemas.EnrollmentOut, status_code=201)
def create_enrollment(payload: schemas.EnrollmentCreate, db: Session = Depends(get_db)):
    # Ensure student and course exist
    student = db.get(models.Student, payload.student_id)
    course = db.get(models.Course, payload.course_id)
    if not student or not course:
        raise HTTPException(status_code=404, detail="Estudiante o curso no existe")

    enrollment = models.Enrollment(student_id=payload.student_id, course_id=payload.course_id, estado="Activo", puntaje=100)
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)
    return enrollment

# PUT /enrollments/:id → cambiar estado de matrícula
@app.put("/enrollments/{enrollment_id}", response_model=schemas.EnrollmentOut)
def update_enrollment(enrollment_id: int, payload: schemas.EnrollmentUpdate, db: Session = Depends(get_db)):
    enrollment = db.get(models.Enrollment, enrollment_id)
    if not enrollment:
        raise HTTPException(status_code=404, detail="Matrícula no encontrada")
    enrollment.estado = payload.estado
    if payload.puntaje is not None:
        enrollment.puntaje = payload.puntaje
    db.commit()
    db.refresh(enrollment)
    return enrollment

# GET /students/:id/enrollments → listar cursos donde está matriculado un estudiante
@app.get("/students/{student_id}/enrollments", response_model=list[schemas.EnrollmentWithCourse])
def list_enrollments(student_id: int, db: Session = Depends(get_db)):
    student = db.get(models.Student, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Estudiante no existe")
    # Join enrollments with courses
    enrollments = db.query(models.Enrollment, models.Course).join(models.Course, models.Enrollment.course_id == models.Course.id).filter(models.Enrollment.student_id == student_id).all()
    result = []
    for e, c in enrollments:
        result.append({
            "enrollment_id": e.id,
            "estado": e.estado,
            "puntaje": e.puntaje,
            "course": {
                "id": c.id,
                "titulo": c.titulo,
                "descripcion": c.descripcion
            }
        })
    return result
