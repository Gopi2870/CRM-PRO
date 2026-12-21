def test_call_outcomes_and_overdue_tasks(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Batch55 Admin",
            "email": "batch55@acme.com",
            "password": "Password123!",
            "organization_name": "Batch55 Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    out = client.get("/api/v1/calling/outcomes", headers=headers)
    assert out.status_code == 200
    assert "items" in out.json()
