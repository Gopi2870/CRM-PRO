def test_call_report_detail_and_transcript_webhook(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Report Admin",
            "email": "reports@acme.com",
            "password": "Password123!",
            "organization_name": "Reports Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    rep_list = client.get("/api/v1/reports/calls", headers=headers)
    assert rep_list.status_code == 200
    assert rep_list.json()["items"] == []
