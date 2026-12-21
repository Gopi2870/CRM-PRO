def test_compliance_summary_endpoint(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Comp Admin",
            "email": "compsummary@acme.com",
            "password": "Password123!",
            "organization_name": "Comp Summary Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    comp = client.get("/api/v1/compliance/summary", headers=headers)
    assert comp.status_code == 200
    assert comp.json() == {"granted_consents": 0, "suppressed_numbers": 0}
