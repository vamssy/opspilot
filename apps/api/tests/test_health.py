from fastapi.testclient import TestClient

from sme_api.main import app

client = TestClient(app)


def test_health_ok():
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["llm_provider"] == "mock"  # default provider, no key needed


def test_llm_ping_runs_on_mock():
    r = client.get("/api/v1/llm/ping")
    assert r.status_code == 200
    body = r.json()
    assert body["provider"] == "mock"
    assert body["trace_id"].startswith("tr_")
    assert body["reply"]  # non-empty
    assert body["output_tokens"] > 0
