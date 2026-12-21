def test_campaign_stats_and_task_reminder(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Campaign Admin",
            "email": "campaigns@acme.com",
            "password": "Password123!",
            "organization_name": "Campaigns Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    camp = client.post(
        "/api/v1/campaigns",
        json={"name": "Q1 Outreach", "script": "Hello, calling from Acme.", "lead_ids": []},
        headers=headers,
    )
    assert camp.status_code == 201
    camp_id = camp.json()["id"]

    stats = client.get(f"/api/v1/campaigns/{camp_id}/stats", headers=headers)
    assert stats.status_code == 200
    assert stats.json()["status"] == "Draft"

    task = client.post("/api/v1/tasks", json={"title": "Follow up call"}, headers=headers)
    assert task.status_code == 201
    task_id = task.json()["id"]

    rem = client.post(f"/api/v1/tasks/{task_id}/remind", headers=headers)
    assert rem.status_code == 200
