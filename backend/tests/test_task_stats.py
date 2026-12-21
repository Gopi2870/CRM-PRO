def test_task_stats_endpoint(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Task Stats Admin",
            "email": "taskstats@acme.com",
            "password": "Password123!",
            "organization_name": "Task Stats Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    st = client.get("/api/v1/tasks/stats", headers=headers)
    assert st.status_code == 200
    assert st.json() == {"total": 0, "completed": 0, "pending": 0}
