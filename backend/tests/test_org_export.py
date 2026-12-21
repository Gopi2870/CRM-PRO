def test_org_export_summary_endpoint(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Export Admin",
            "email": "export@acme.com",
            "password": "Password123!",
            "organization_name": "Export Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    exp = client.get("/api/v1/settings/export", headers=headers)
    assert exp.status_code == 200
    assert exp.json()["customers"] == 0
    assert exp.json()["leads"] == 0
