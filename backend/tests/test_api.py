def _register_org(client, email: str, org_name: str):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Test Owner",
            "email": email,
            "password": "Password123!",
            "organization_name": org_name,
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_health_check(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"


def test_auth_register_login_refresh(client):
    reg = _register_org(client, "owner@acme.com", "Acme Corp")
    assert "access_token" in reg
    assert "refresh_token" in reg

    login_res = client.post("/api/v1/auth/login", json={"email": "owner@acme.com", "password": "Password123!"})
    assert login_res.status_code == 200
    tokens = login_res.json()

    refresh_res = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refresh_res.status_code == 200
    assert refresh_res.json()["access_token"] != tokens["access_token"]

    # Old refresh token must be revoked after rotation
    reuse_res = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert reuse_res.status_code == 401


def test_multi_tenant_isolation(client):
    org1 = _register_org(client, "a@org1.com", "Org One")
    org2 = _register_org(client, "b@org2.com", "Org Two")

    h1 = {"Authorization": f"Bearer {org1['access_token']}"}
    h2 = {"Authorization": f"Bearer {org2['access_token']}"}

    c_res = client.post("/api/v1/customers", json={"name": "Secret Client", "email": "secret@client.com"}, headers=h1)
    assert c_res.status_code == 201
    cust_id = c_res.json()["id"]

    # Org 2 must not see Org 1's customer
    list_org2 = client.get("/api/v1/customers", headers=h2)
    assert list_org2.status_code == 200
    assert list_org2.json()["total"] == 0

    get_org2 = client.get(f"/api/v1/customers/{cust_id}", headers=h2)
    assert get_org2.status_code == 404


def test_lead_conversion_and_deal_pipeline(client):
    org = _register_org(client, "sales@acme.com", "Acme Sales")
    headers = {"Authorization": f"Bearer {org['access_token']}"}

    lead_res = client.post(
        "/api/v1/leads",
        json={"name": "Jane Doe", "email": "jane@example.com", "company": "Example Inc", "estimated_value": 12000},
        headers=headers,
    )
    assert lead_res.status_code == 201
    lead_id = lead_res.json()["id"]

    conv_res = client.post(
        f"/api/v1/leads/{lead_id}/convert",
        json={"create_deal": True, "deal_title": "Example Inc Annual", "deal_value": 12000},
        headers=headers,
    )
    assert conv_res.status_code == 200
    deal_id = conv_res.json()["deal"]["id"]

    # Move deal to Won
    won_res = client.put(f"/api/v1/deals/{deal_id}", json={"stage": "Won"}, headers=headers)
    assert won_res.status_code == 200
    assert won_res.json()["probability"] == 100

    # Dashboard reflects real revenue
    dash = client.get("/api/v1/analytics/dashboard", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["kpis"]["total_revenue"] == 12000.0
    assert dash.json()["kpis"]["won_deals"] == 1
