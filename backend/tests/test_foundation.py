def test_sessions_and_roles_endpoints(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Foundation Admin",
            "email": "foundation@acme.com",
            "password": "Password123!",
            "organization_name": "Foundation Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    sess = client.get("/api/v1/auth/sessions", headers=headers)
    assert sess.status_code == 200
    assert len(sess.json()["items"]) >= 1

    roles = client.get("/api/v1/settings/roles", headers=headers)
    assert roles.status_code == 200
    assert any(r["role"] == "organization_owner" for r in roles.json()["roles"])
