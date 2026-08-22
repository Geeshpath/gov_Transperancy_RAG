from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"


def test_docs_available():
    response = client.get("/api/docs")
    assert response.status_code == 200


def test_ask_requires_min_question_length():
    response = client.post("/api/v1/chat/ask", json={"question": "hi"})
    assert response.status_code == 422


def test_admin_route_requires_auth():
    response = client.post("/api/v1/admin/ingestion-jobs", json={"max_results": 10})
    assert response.status_code == 401
