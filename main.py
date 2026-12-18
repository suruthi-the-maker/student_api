import logging
import sqlite3
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from database import get_db, init_db

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("student_api")

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    logger.info("Database initialized successfully.")
    yield

app = FastAPI(title="Student Management API", lifespan=lifespan)

# Friendly validation error response (422)
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    logger.warning(f"Validation error on {request.url.path}: {exc.errors()}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "Validation Failed",
            "message": "Please check your input fields (e.g., GPA must be between 0.0 and 4.0).",
            "details": exc.errors(),
        },
    )

# --- Pydantic Schemas ---
class StudentCreate(BaseModel):
    name: str = Field(..., min_length=1, examples=["Aarav Sharma"])
    email: str = Field(..., min_length=3, examples=["aarav@university.edu"])
    course: str = Field(..., min_length=1, examples=["CS"])
    gpa: float = Field(..., ge=0.0, le=4.0, examples=[3.8])

class StudentUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1)
    email: Optional[str] = Field(None, min_length=3)
    course: Optional[str] = Field(None, min_length=1)
    gpa: Optional[float] = Field(None, ge=0.0, le=4.0)

class MessageCreate(BaseModel):
    sender: str = Field(..., min_length=1, examples=["Advisor"])
    content: str = Field(..., min_length=1, examples=["Approved for honors track."])

# --- Student CRUD Endpoints ---
@app.post("/students", status_code=status.HTTP_201_CREATED)
def create_student(student: StudentCreate, db: sqlite3.Connection = Depends(get_db)):
    try:
        cursor = db.execute(
            "INSERT INTO students (name, email, course, gpa) VALUES (?, ?, ?, ?)",
            (student.name, student.email, student.course, student.gpa),
        )
        db.commit()
        new_id = cursor.lastrowid
        logger.info(f"Created student id={new_id} email={student.email}")
        row = db.execute("SELECT * FROM students WHERE id = ?", (new_id,)).fetchone()
        return dict(row)
    except sqlite3.IntegrityError:
        logger.warning(f"Duplicate email attempted: {student.email}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A student with email '{student.email}' already exists.",
        )

@app.get("/students")
def list_students(
    course: Optional[str] = Query(None, description="Filter by course (e.g., CS)"),
    min_gpa: Optional[float] = Query(None, ge=0.0, le=4.0, description="Minimum GPA"),
    db: sqlite3.Connection = Depends(get_db),
):
    query = "SELECT * FROM students WHERE 1=1"
    params = []

    if course:
        query += " AND course = ?"
        params.append(course)
    if min_gpa is not None:
        query += " AND gpa >= ?"
        params.append(min_gpa)

    query += " ORDER BY id ASC"
    rows = db.execute(query, params).fetchall()
    return [dict(row) for row in rows]

@app.get("/students/{student_id}")
def get_student(student_id: int, db: sqlite3.Connection = Depends(get_db)):
    row = db.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
    if not row:
        logger.warning(f"Student not found: id={student_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student with id {student_id} not found.",
        )
    return dict(row)

@app.put("/students/{student_id}")
def update_student(
    student_id: int,
    payload: StudentUpdate,
    db: sqlite3.Connection = Depends(get_db),
):
    existing = db.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student with id {student_id} not found.",
        )

    updated = {
        "name": payload.name if payload.name is not None else existing["name"],
        "email": payload.email if payload.email is not None else existing["email"],
        "course": payload.course if payload.course is not None else existing["course"],
        "gpa": payload.gpa if payload.gpa is not None else existing["gpa"],
    }

    try:
        db.execute(
            "UPDATE students SET name = ?, email = ?, course = ?, gpa = ? WHERE id = ?",
            (updated["name"], updated["email"], updated["course"], updated["gpa"], student_id),
        )
        db.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Email '{updated['email']}' is already in use.",
        )

    row = db.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
    return dict(row)

@app.delete("/students/{student_id}")
def delete_student(student_id: int, db: sqlite3.Connection = Depends(get_db)):
    cursor = db.execute("DELETE FROM students WHERE id = ?", (student_id,))
    db.commit()
    if cursor.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student with id {student_id} not found.",
        )
    logger.info(f"Deleted student id={student_id}")
    return {"message": f"Student {student_id} deleted successfully."}

# --- Messages Table Endpoints ---
@app.post("/messages", status_code=status.HTTP_201_CREATED)
def create_message(msg: MessageCreate, db: sqlite3.Connection = Depends(get_db)):
    cursor = db.execute(
        "INSERT INTO messages (sender, content) VALUES (?, ?)",
        (msg.sender, msg.content),
    )
    db.commit()
    row = db.execute("SELECT * FROM messages WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return dict(row)

@app.get("/messages")
def list_messages(db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute("SELECT * FROM messages ORDER BY id ASC").fetchall()
    return [dict(row) for row in rows]