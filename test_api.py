import sqlite3
import pytest
from fastapi.testclient import TestClient

from database import get_db, init_db
from main import app

@pytest.fixture()
def client(tmp_path):
    test_db = str(tmp_path / "test_students.db")
    init_db(test_db)

    def override_get_db():
        conn = sqlite3.connect(test_db, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()

def test_create_and_get_student(client):
    res = client.post("/students", json={
        "name": "Aarav Sharma",
        "email": "aarav@uni.edu",
        "course": "CS",
        "gpa": 3.8,
    })
    assert res.status_code == 201
    student_id = res.json()["id"]

    get_res = client.get(f"/students/{student_id}")
    assert get_res.status_code == 200
    assert get_res.json()["email"] == "aarav@uni.edu"

def test_duplicate_email_returns_409(client):
    payload = {
        "name": "Priya Nair",
        "email": "priya@uni.edu",
        "course": "DS",
        "gpa": 3.9,
    }
    assert client.post("/students", json=payload).status_code == 201
    dup = client.post("/students", json=payload)
    assert dup.status_code == 409
    assert "already exists" in dup.json()["detail"]

def test_invalid_gpa_returns_422(client):
    res = client.post("/students", json={
        "name": "Bad GPA",
        "email": "bad@uni.edu",
        "course": "CS",
        "gpa": 5.5,  # Invalid: > 4.0
    })
    assert res.status_code == 422
    assert res.json()["error"] == "Validation Failed"

def test_nonexistent_student_returns_404(client):
    res = client.get("/students/9999")
    assert res.status_code == 404

def test_filter_students_by_course_and_min_gpa(client):
    client.post("/students", json={"name": "A", "email": "a@uni.edu", "course": "CS", "gpa": 3.7})
    client.post("/students", json={"name": "B", "email": "b@uni.edu", "course": "CS", "gpa": 3.1})
    client.post("/students", json={"name": "C", "email": "c@uni.edu", "course": "EE", "gpa": 3.9})

    res = client.get("/students?course=CS&min_gpa=3.5")
    assert res.status_code == 200
    data = res.json()
    assert len(data) == 1
    assert data[0]["name"] == "A"

def test_update_and_delete_student(client):
    created = client.post("/students", json={
        "name": "Rohan",
        "email": "rohan@uni.edu",
        "course": "ME",
        "gpa": 3.2,
    }).json()
    sid = created["id"]

    upd = client.put(f"/students/{sid}", json={"course": "CS", "gpa": 3.6})
    assert upd.status_code == 200
    assert upd.json()["course"] == "CS"
    assert upd.json()["gpa"] == 3.6

    dele = client.delete(f"/students/{sid}")
    assert dele.status_code == 200
    assert client.get(f"/students/{sid}").status_code == 404

def test_messages_table(client):
    post_res = client.post("/messages", json={"sender": "Advisor", "content": "Welcome!"})
    assert post_res.status_code == 201
    list_res = client.get("/messages")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1