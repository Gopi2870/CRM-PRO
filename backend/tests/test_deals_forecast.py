def test_deals_forecast_endpoint(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Forecast Admin",
            "email": "forecast@acme.com",
            "password": "Password123!",
            "organization_name": "Forecast Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    fc = client.get("/api/v1/deals/forecast", headers=headers)
    assert fc.status_code == 200
    assert fc.json() == {"actual_won": 0.0, "weighted_pipeline": 0.0, "total_projected": 0.0}
