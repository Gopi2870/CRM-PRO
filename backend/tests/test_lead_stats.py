def test_lead_stats_endpoint(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Lead Stats Admin",
            "email": "leadstats@acme.com",
            "password": "Password123!",
            "organization_name": "Lead Stats Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    st = client.get("/api/v1/leads/stats", headers=headers)
    assert st.status_code == 200
    assert st.json() == {"total": 0, "eligible": 0, "converted": 0}
