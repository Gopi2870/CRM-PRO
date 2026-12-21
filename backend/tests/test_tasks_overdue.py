def test_overdue_tasks_and_lead_sources(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Ops Admin",
            "email": "ops@acme.com",
            "password": "Password123!",
            "organization_name": "Ops Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    overdue = client.get("/api/v1/tasks/overdue", headers=headers)
    assert overdue.status_code == 200
    assert overdue.json()["total"] == 0

    sources = client.get("/api/v1/leads/sources", headers=headers)
    assert sources.status_code == 200
    assert "items" in sources.json()
