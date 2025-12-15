from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_read_main():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to the AI-Powered RAG API. Visit /docs for documentation."}

def test_list_documents():
    response = client.get("/api/v1/documents/")
    assert response.status_code == 200
    # Initially empty or depends on DB state which is in-memory
    assert "documents" in response.json()
