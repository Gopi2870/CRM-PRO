def test_extended_analytics_endpoints(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Analytics User",
            "email": "analytics@acme.com",
            "password": "Password123!",
            "organization_name": "Analytics Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    emp = client.get("/api/v1/analytics/employees", headers=headers)
    assert emp.status_code == 200
    assert len(emp.json()["items"]) >= 1

    camp = client.get("/api/v1/analytics/campaigns", headers=headers)
    assert camp.status_code == 200

    disc = client.get("/api/v1/analytics/discovery", headers=headers)
    assert disc.status_code == 200
    assert "total_discovered" in disc.json()
