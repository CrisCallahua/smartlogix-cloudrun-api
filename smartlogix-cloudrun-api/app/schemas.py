from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List

class StudentCreate(BaseModel):
    nombre: str = Field(..., max_length=100)
    correo: EmailStr

class StudentOut(BaseModel):
    id: int
    nombre: str
    correo: EmailStr
    class Config:
        from_attributes = True

class CourseCreate(BaseModel):
    titulo: str = Field(..., max_length=150)
    descripcion: Optional[str] = None

class CourseOut(BaseModel):
    id: int
    titulo: str
    descripcion: Optional[str]
    class Config:
        from_attributes = True

class EnrollmentCreate(BaseModel):
    student_id: int
    course_id: int

class EnrollmentUpdate(BaseModel):
    estado: str
    puntaje: Optional[int] = None

class EnrollmentOut(BaseModel):
    id: int
    student_id: int
    course_id: int
    estado: str
    puntaje: int
    class Config:
        from_attributes = True

class EnrollmentWithCourse(BaseModel):
    enrollment_id: int
    estado: str
    puntaje: int
    course: CourseOut
