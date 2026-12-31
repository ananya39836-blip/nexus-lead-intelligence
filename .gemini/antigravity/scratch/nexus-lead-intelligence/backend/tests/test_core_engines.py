"""Unit tests for Intake, Qualification, Routing, Automation, Agents, ML, Cognitive, and Digital Twin."""

from app.models import FollowUpTask, Lead, Representative, SystemSetting
from app.services.agents import run_orchestration_pipeline, run_qa_self_healing_agent
from app.services.automation import handle_follow_up_outcome, send_to_mail_catcher, trigger_follow_up_workflow
from app.services.cognitive import (
    run_adversarial_robustness_lab,
    run_causal_analysis,
    run_cognitive_reasoning,
    run_counterfactual_analysis,
    run_decision_consistency_lab,
)
from app.services.digital_twin import run_scenario_simulation
from app.services.intake import import_leads_from_csv, ingest_lead
from app.services.ml_engine import predict_lead_conversion, train_and_compare_models
from app.services.qualification import score_lead
from app.services.routing import route_lead


def test_intake_validation_normalization_and_duplicates(db_session):
    lead, meta = ingest_lead(
        db_session,
        {
            "full_name": "Test Buyer",
            "email": "  TEST.Buyer@Acme.COM ",
            "phone": "(415) 555-9988",
            "company_name": "Acme Cloud Inc.",
            "industry": "saas",
            "estimated_budget": 90000,
            "purchase_timeline": "Immediate (30 days)",
            "business_requirement": "Need enterprise lead qualification automation.",
        },
    )
    assert lead.normalized_email == "test.buyer@acme.com"
    assert lead.normalized_phone == "+1-415-555-9988"
    assert lead.industry == "Technology & SaaS"
    assert meta["duplicate_suspect"] is False

    dup_lead, dup_meta = ingest_lead(
        db_session,
        {"full_name": "Test Buyer 2", "email": "test.buyer@acme.com"},
    )
    assert dup_meta["duplicate_suspect"] is True
    assert dup_meta["duplicate_of_id"] == lead.id
    assert dup_lead.id != lead.id  # Never auto-merged


def test_csv_import_handles_malformed_rows(db_session):
    csv_data = (
        "full_name,email,company_name,industry,estimated_budget\n"
        "Alice Good,alice.good@example.com,Nova Corp,fintech,50000\n"
        "Bad Row,not-an-email,Bad Corp,tech,10000\n"
    )
    res = import_leads_from_csv(db_session, csv_data)
    assert res["imported_count"] == 1
    assert res["error_count"] == 1


def test_qualification_versioning_and_routing_safeguard(db_session):
    lead, _ = ingest_lead(
        db_session,
        {
            "full_name": "High Intent Exec",
            "email": "exec@enterprise.example.com",
            "phone": "2125551234",
            "company_name": "Enterprise Co",
            "job_title": "CTO",
            "industry": "Technology & SaaS",
            "company_website": "https://enterprise.example.com",
            "geography": "North America",
            "estimated_budget": 150000,
            "purchase_timeline": "Immediate (30 days)",
            "business_requirement": "Full enterprise deployment of lead intelligence and routing hub.",
        },
    )
    q1 = score_lead(db_session, lead)
    assert q1.version == 1
    assert q1.final_score >= 80.0
    assert q1.category == "HIGH_PRIORITY"

    q2 = score_lead(db_session, lead)
    assert q2.version == 2  # Preserves historical versions

    # Routing safeguard when all reps are unavailable
    db_session.query(Representative).update({"is_available": False})
    db_session.commit()
    queued = route_lead(db_session, lead, strategy="composite")
    assert queued.status == "UNASSIGNED_QUEUE"
    assert queued.representative_id is None


def test_agents_ml_cognitive_and_twin(db_session):
    lead = db_session.query(Lead).first()
    orch = run_orchestration_pipeline(db_session, lead)
    assert len(orch["steps"]) == 4

    models = train_and_compare_models(db_session)
    assert len(models) == 3
    pred = predict_lead_conversion(db_session, lead)
    assert 0.0 <= pred["conversion_probability"] <= 1.0

    reason = run_cognitive_reasoning(db_session, lead)
    assert reason["policy_validation"] == "PASSED"
    cf = run_counterfactual_analysis(db_session, lead, simulated_budget=200000)
    assert cf["is_simulation"] is True

    assert run_decision_consistency_lab(db_session)["policy_violations_detected"] == 0
    assert run_adversarial_robustness_lab()["failed"] == 0
    assert run_causal_analysis(db_session)["dataset_size"] >= 50

    sim = run_scenario_simulation(db_session, "volume_increase", {"increase_pct": 50})
    assert sim["is_simulation"] is True

    qa = run_qa_self_healing_agent(db_session)
    assert "retried_executions" in qa

    ex = trigger_follow_up_workflow(db_session, lead, trigger_event="UNIT_TEST")
    assert ex.status in ("COMPLETED", "CANCELLED")


def test_200_seed_spam_filter_mail_catcher_and_outage_retry(db_session):
    total = db_session.query(Lead).count()
    assert total == 200

    spam_count = db_session.query(Lead).filter(Lead.lead_type == "SPAM").count()
    job_count = db_session.query(Lead).filter(Lead.lead_type == "JOB_SEEKER").count()
    assert spam_count == 20
    assert job_count == 20

    # Mail catcher requires approval first
    task = db_session.query(FollowUpTask).filter(FollowUpTask.approval_status == "PENDING_APPROVAL").first()
    assert task is not None
    try:
        send_to_mail_catcher(db_session, task)
        assert False, "Unapproved task must not be sent"
    except ValueError:
        pass
    task.approval_status = "APPROVED"
    db_session.commit()
    mc_res = send_to_mail_catcher(db_session, task)
    assert mc_res["status"] == "SENT_TO_MAIL_CATCHER"

    # Simulated model outage leaves lead in retryable state
    db_session.add(SystemSetting(key="simulate_model_outage", value_json="true"))
    db_session.commit()
    outage_lead, _ = ingest_lead(db_session, {"full_name": "Outage Test", "email": "outage@example.com"})
    res = run_orchestration_pipeline(db_session, outage_lead)
    assert res["status"] == "FAILED_RETRYABLE"
    assert outage_lead.intake_status == "MODEL_RETRY_PENDING"
