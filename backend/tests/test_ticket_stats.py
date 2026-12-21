def test_ticket_stats_endpoint(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Ticket Admin",
            "email": "ticketstats@acme.com",
            "password": "Password123!",
            "organization_name": "Ticket Stats Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    st = client.get("/api/v1/tickets/stats", headers=headers)
    assert st.status_code == 200
    assert st.json() == {"open": 0, "in_progress": 0, "resolved": 0}
