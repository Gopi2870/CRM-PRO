def _register(client, email: str, org_name: str):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Voice Admin",
            "email": email,
            "password": "Password123!",
            "organization_name": org_name,
        },
    )
    assert res.status_code == 201
    return res.json()


def test_discovery_promote_and_compliance_calling_gate(client):
    org = _register(client, "voice@acme.com", "Acme Voice")
    headers = {"Authorization": f"Bearer {org['access_token']}"}

    # 1. Import CSV business record
    csv_data = "Business Name,Phone,City,Industry\nApex Dental,+919876543210,Mumbai,Healthcare\n"
    imp = client.post(
        "/api/v1/discovery/import/csv",
        files={"file": ("businesses.csv", csv_data.encode("utf-8"), "text/csv")},
        headers=headers,
    )
    assert imp.status_code == 200
    assert imp.json()["inserted"] == 1

    # 2. Promote to lead
    recs = client.get("/api/v1/discovery/records", headers=headers).json()["items"]
    prom = client.post("/api/v1/discovery/promote-to-leads", json={"record_ids": [recs[0]["id"]]}, headers=headers)
    assert prom.status_code == 200
    assert prom.json()["promoted"] == 1

    leads = client.get("/api/v1/leads", headers=headers).json()["items"]
    lead_id = leads[0]["id"]

    # 3. Calling without consent must be blocked (403)
    call_blocked = client.post("/api/v1/calling/initiate", json={"lead_id": lead_id}, headers=headers)
    assert call_blocked.status_code == 403

    # 4. Record consent -> lead becomes eligible
    consent = client.post(
        "/api/v1/compliance/consent",
        json={"lead_id": lead_id, "purpose": "B2B Sales Outreach", "source": "Web Form", "granted": True},
        headers=headers,
    )
    assert consent.status_code == 201

    # 5. Add to suppression list -> immediately revokes eligibility
    supp = client.post("/api/v1/compliance/suppression", json={"phone": "+919876543210", "reason": "DND"}, headers=headers)
    assert supp.status_code == 201

    call_after_optout = client.post("/api/v1/calling/initiate", json={"lead_id": lead_id}, headers=headers)
    assert call_after_optout.status_code == 403
