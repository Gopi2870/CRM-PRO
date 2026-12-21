def test_activities_summary_endpoint(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Activity Admin",
            "email": "activity@acme.com",
            "password": "Password123!",
            "organization_name": "Activity Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    act = client.get("/api/v1/activities/summary", headers=headers)
    assert act.status_code == 200
    assert act.json() == {"items": []}
