def test_calling_queue_endpoint(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Queue Admin",
            "email": "queue@acme.com",
            "password": "Password123!",
            "organization_name": "Queue Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    q = client.get("/api/v1/calling/queue", headers=headers)
    assert q.status_code == 200
    assert q.json()["total"] == 0
