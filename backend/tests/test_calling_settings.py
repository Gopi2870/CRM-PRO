def test_transcript_and_provider_settings(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Settings Admin",
            "email": "settings@acme.com",
            "password": "Password123!",
            "organization_name": "Settings Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    prov = client.put(
        "/api/v1/settings/providers",
        json={"provider_type": "sandbox", "is_active": True},
        headers=headers,
    )
    assert prov.status_code == 200
    assert prov.json()["provider_type"] == "sandbox"

    tr = client.post(
        "/api/v1/calling/transcripts",
        json={"call_id": "call-123", "text": "Customer expressed interest in Q1 demo."},
        headers=headers,
    )
    assert tr.status_code == 201

    get_tr = client.get("/api/v1/calling/call-123/transcript", headers=headers)
    assert get_tr.status_code == 200
    assert "Q1 demo" in get_tr.json()["text"]
