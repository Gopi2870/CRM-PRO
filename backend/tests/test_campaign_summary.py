def test_campaigns_summary_endpoint(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Camp Summary Admin",
            "email": "campsum@acme.com",
            "password": "Password123!",
            "organization_name": "Camp Sum Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    cs = client.get("/api/v1/campaigns/summary", headers=headers)
    assert cs.status_code == 200
    assert cs.json() == {"total": 0, "running": 0}
