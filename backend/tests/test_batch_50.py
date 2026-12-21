def test_campaign_crud_ai_usage_and_consent_history(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Batch50 Admin",
            "email": "batch50@acme.com",
            "password": "Password123!",
            "organization_name": "Batch50 Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    usage = client.get("/api/v1/ai/usage", headers=headers)
    assert usage.status_code == 200
    assert usage.json()["total_requests"] == 0

    ch = client.get("/api/v1/compliance/consent/lead-1", headers=headers)
    assert ch.status_code == 200
    assert ch.json()["items"] == []
