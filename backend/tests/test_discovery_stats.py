def test_discovery_stats_endpoint(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Disc Admin",
            "email": "discstats@acme.com",
            "password": "Password123!",
            "organization_name": "Disc Stats Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    st = client.get("/api/v1/discovery/stats", headers=headers)
    assert st.status_code == 200
    assert st.json() == {"total": 0, "verified": 0, "promoted": 0}
