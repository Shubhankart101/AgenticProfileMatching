from fastapi.testclient import TestClient

import api


def test_http_chat_keeps_session_state():
    client = TestClient(api.app)
    assert client.get("/healthz").json() == {"status": "ok"}
    first = client.post("/chat", json={"message": "Find me candidates with React and 3+ years experience"}).json()
    assert first["trace"]
    second = client.post("/chat", json={"message": "Compare the top 3 matches side by side", "session_id": first["session_id"]}).json()
    assert "Side-by-side comparison" in second["reply"]
    assert client.get("/").status_code == 200
