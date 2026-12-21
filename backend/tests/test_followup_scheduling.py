def test_followup_duplicate_prevention(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Followup Admin",
            "email": "followup@acme.com",
            "password": "Password123!",
            "organization_name": "Followup Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    f1 = client.post(
        "/api/v1/tasks/follow-up",
        json={"title": "Callback", "related_type": "lead", "related_id": "lead-1", "due_date": "2026-12-30"},
        headers=headers,
    )
    assert f1.status_code == 201

    f2 = client.post(
        "/api/v1/tasks/follow-up",
        json={"title": "Callback Dup", "related_type": "lead", "related_id": "lead-1", "due_date": "2026-12-30"},
        headers=headers,
    )
    assert f2.status_code == 409
