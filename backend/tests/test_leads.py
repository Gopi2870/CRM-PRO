def test_lead_duplicate_detection_and_timeline(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Lead Manager",
            "email": "leads@acme.com",
            "password": "Password123!",
            "organization_name": "Leads Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    l1 = client.post(
        "/api/v1/leads",
        json={"name": "Alice", "email": "alice@example.com", "company": "Alice Co"},
        headers=headers,
    )
    assert l1.status_code == 201
    lead_id = l1.json()["id"]

    # Duplicate email should return 409
    l2 = client.post(
        "/api/v1/leads",
        json={"name": "Alice Dup", "email": "alice@example.com"},
        headers=headers,
    )
    assert l2.status_code == 409

    tl = client.get(f"/api/v1/leads/{lead_id}/timeline", headers=headers)
    assert tl.status_code == 200
    assert "activities" in tl.json()
    assert "calls" in tl.json()
