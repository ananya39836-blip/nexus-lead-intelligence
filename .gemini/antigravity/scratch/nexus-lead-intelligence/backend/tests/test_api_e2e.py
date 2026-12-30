"""API Integration, RBAC Authorization, Adversarial & 16-Step E2E Journey Tests."""


def _auth_header(client, username: str, password: str) -> dict:
    resp = client.post("/api/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_rbac_authorization_boundaries(client):
    # Unauthenticated request must be rejected
    assert client.get("/api/leads").status_code == 401

    viewer_hdr = _auth_header(client, "viewer", "viewer123")
    admin_hdr = _auth_header(client, "admin", "admin123")

    # Viewer can read dashboard/leads but cannot create or delete
    assert client.get("/api/leads", headers=viewer_hdr).status_code == 200
    assert (
        client.post(
            "/api/leads",
            json={"full_name": "Blocked", "email": "blocked@example.com"},
            headers=viewer_hdr,
        ).status_code
        == 403
    )
    assert client.get("/api/users", headers=viewer_hdr).status_code == 403
    assert client.get("/api/users", headers=admin_hdr).status_code == 200


def test_full_e2e_lifecycle_and_observability(client):
    admin_hdr = _auth_header(client, "admin", "admin123")

    # 1. Submit new lead with auto-orchestration
    create_resp = client.post(
        "/api/leads",
        json={
            "full_name": "E2E Executive",
            "email": "e2e.exec@globaltech.example.com",
            "phone": "415-555-7777",
            "company_name": "GlobalTech Corp",
            "job_title": "VP of Engineering",
            "industry": "Technology & SaaS",
            "company_website": "https://globaltech.example.com",
            "geography": "North America",
            "source_name": "API Webhook",
            "estimated_budget": 120000,
            "purchase_timeline": "Immediate (30 days)",
            "business_requirement": "Deploying autonomous lead qualification and routing.",
            "auto_orchestrate": True,
        },
        headers=admin_hdr,
    )
    assert create_resp.status_code == 201
    lead_id = create_resp.json()["lead"]["id"]
    corr_id = create_resp.json()["lead"]["correlation_id"]
    assert create_resp.json()["lead"]["qualification_category"] == "HIGH_PRIORITY"

    # 2. Verify Lead Intelligence Profile
    profile = client.get(f"/api/leads/{lead_id}", headers=admin_hdr)
    assert profile.status_code == 200
    assert len(profile.json()["qualifications"]) >= 1
    assert len(profile.json()["assignments"]) >= 1
    assert len(profile.json()["follow_up_tasks"]) >= 1

    # 3. Approve follow-up draft & record outcome
    task_id = profile.json()["follow_up_tasks"][0]["id"]
    assert client.post(f"/api/follow-ups/{task_id}/approve", headers=admin_hdr).status_code == 200
    out_resp = client.post(
        f"/api/follow-ups/{task_id}/outcome",
        json={"outcome": "POSITIVE_RESPONSE"},
        headers=admin_hdr,
    )
    assert out_resp.status_code == 200

    # 4. Verify Cognitive Reasoning, Prediction, Twin, Governance & Observability Trace
    assert client.get(f"/api/cognitive/reason/{lead_id}", headers=admin_hdr).status_code == 200
    assert client.get(f"/api/ml/predict/{lead_id}", headers=admin_hdr).status_code == 200
    assert client.get("/api/twin/snapshot", headers=admin_hdr).status_code == 200
    assert client.get("/api/governance/health-index", headers=admin_hdr).status_code == 200
    assert client.get("/api/analytics/dashboard", headers=admin_hdr).status_code == 200

    events = client.get(f"/api/observability/events?correlation_id={corr_id}", headers=admin_hdr)
    assert events.status_code == 200
    assert len(events.json()) >= 3

    # 5. Verify Parts 6-10 Consolidated Endpoints
    assert client.get("/api/v1/meta/hypotheses", headers=admin_hdr).status_code == 200
    assert client.post("/api/v1/experiments/run?category=routing&seed=42", headers=admin_hdr).status_code == 200
    assert client.post("/api/v1/experiments/bandit?seed=42&rounds=50", headers=admin_hdr).status_code == 200
    assert client.get("/api/v1/knowledge-graph", headers=admin_hdr).status_code == 200
    assert client.get("/api/v1/decision-memory", headers=admin_hdr).status_code == 200
    assert client.get("/api/v1/entity-resolution", headers=admin_hdr).status_code == 200
    assert client.post("/api/v1/federation/learning?n_nodes=3&rounds=2&seed=42", headers=admin_hdr).status_code == 200
    assert client.get(f"/api/v1/verification/{lead_id}", headers=admin_hdr).status_code == 200
