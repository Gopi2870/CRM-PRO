def test_health_ready_endpoint(client):
    res = client.get("/health/ready")
    assert res.status_code == 200
    assert "status" in res.json()
