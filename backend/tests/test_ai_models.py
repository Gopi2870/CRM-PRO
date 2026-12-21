def test_ai_models_endpoint(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "AI Admin",
            "email": "aimodels@acme.com",
            "password": "Password123!",
            "organization_name": "AI Models Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    models = client.get("/api/v1/ai/models", headers=headers)
    assert models.status_code == 200
    assert "gemini-2.0-flash" in models.json()["supported_models"]
