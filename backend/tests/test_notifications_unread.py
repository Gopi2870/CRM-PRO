def test_unread_notifications_count(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Notif Admin",
            "email": "notif@acme.com",
            "password": "Password123!",
            "organization_name": "Notif Org",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    cnt = client.get("/api/v1/notifications/unread-count", headers=headers)
    assert cnt.status_code == 200
    assert cnt.json() == {"unread_count": 0}
