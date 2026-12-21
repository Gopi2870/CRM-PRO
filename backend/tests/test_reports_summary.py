def test_call_reports_summary_endpoint(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Summary Admin",
            "email": "summary@acme.com",
            "password": "Password123!",
            "organization_name": "Summary Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    s = client.get("/api/v1/reports/calls/summary", headers=headers)
    assert s.status_code == 200
    assert s.json() == {"total_reports": 0, "interested_count": 0}
