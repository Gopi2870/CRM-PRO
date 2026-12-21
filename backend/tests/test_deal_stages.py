def test_deal_stages_endpoint(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Stages Admin",
            "email": "stages@acme.com",
            "password": "Password123!",
            "organization_name": "Stages Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    st = client.get("/api/v1/deals/stages", headers=headers)
    assert st.status_code == 200
    assert len(st.json()["stages"]) == 6
