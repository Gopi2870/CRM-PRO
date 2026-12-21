def test_ai_prompts_endpoint(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Prompt Admin",
            "email": "prompts@acme.com",
            "password": "Password123!",
            "organization_name": "Prompts Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    pr = client.get("/api/v1/ai/prompts", headers=headers)
    assert pr.status_code == 200
    assert len(pr.json()["templates"]) >= 3
