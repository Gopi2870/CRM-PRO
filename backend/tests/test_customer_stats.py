def test_customer_stats_endpoint(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Cust Admin",
            "email": "custstats@acme.com",
            "password": "Password123!",
            "organization_name": "Cust Stats Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    st = client.get("/api/v1/customers/stats", headers=headers)
    assert st.status_code == 200
    assert st.json() == {"total": 0, "active": 0}
