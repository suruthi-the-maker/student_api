# Student Management API (FastAPI + SQLite + Pytest)

A RESTful **Student Management API** built with **FastAPI**, **SQLite (`sqlite3`)**, and tested with **pytest** (`TestClient`).

## Features
- **Full Student CRUD**: Create, list, filter, retrieve by ID, update, and delete students (`students` table).
- **Filtering with Parameterized SQL**: Filter students via `GET /students?course=CS&min_gpa=3.5` using safe `?` placeholders to prevent SQL injection.
- **Messages Table**: Store and retrieve advisor/student chat messages or notes (`messages` table).
- **Per-Request Database Session**: Managed using FastAPI's `Depends(get_db)`.
- **Logging & Friendly Errors**: Built-in request/error logging with clear responses for:
  - `404 Not Found` (nonexistent student ID)
  - `409 Conflict` (duplicate email)
  - `422 Unprocessable Entity` (validation errors, e.g., GPA outside `0.0–4.0`)
- **Automated API Testing**: 7 isolated `pytest` tests using a temporary SQLite database.

---

## Project Structure
```text
student_api/
├── database.py      # SQLite connection, schema creation, Depends() session
├── main.py          # FastAPI app, CRUD, filtering, messages, logging
├── test_api.py      # pytest + TestClient test suite
└── README.md        # Project documentation
