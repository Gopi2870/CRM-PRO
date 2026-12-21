def test_employee_performance_endpoint(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Perf Admin",
            "email": "perf@acme.com",
            "password": "Password123!",
            "organization_name": "Perf Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    perf = client.get("/api/v1/employees/performance", headers=headers)
    assert perf.status_code == 200
    assert perf.json()["total"] == 1
