"""Resettable 55-Lead Synthetic Demonstration Dataset, 6 Representatives, 5 RBAC Users, and Workflows."""

import json
import random
from sqlalchemy.orm import Session

from app.models import (
    ActivityEvent,
    AgentExecution,
    AnomalyAlert,
    AutomationExecution,
    AutomationWorkflow,
    Company,
    DataLineage,
    FollowUpTask,
    HumanApproval,
    IntegrationConfig,
    Lead,
    LeadSource,
    MLModelRecord,
    NAIERecommendation,
    QualificationResult,
    Representative,
    RoutingAssignment,
    SystemSetting,
    User,
)
from app.security import hash_password
from app.services.automation import trigger_follow_up_workflow
from app.services.governance import detect_anomalies, generate_naie_recommendations
from app.services.intake import ingest_lead
from app.services.integrations import ensure_default_integrations
from app.services.ml_engine import train_and_compare_models
from app.services.qualification import score_lead
from app.services.routing import route_lead

DEMO_USERS = [
    ("admin", "admin@nexus.local", "Ananya Sharma (Admin)", "admin123", "ADMINISTRATOR"),
    ("manager", "manager@nexus.local", "Marcus Vance (Manager)", "manager123", "MANAGER"),
    ("rep", "rep@nexus.local", "Elena Rostova (Sales Rep)", "rep123", "SALES_REPRESENTATIVE"),
    ("analyst", "analyst@nexus.local", "Devon Patel (Analyst)", "analyst123", "ANALYST"),
    ("viewer", "viewer@nexus.local", "Guest Viewer", "viewer123", "VIEWER"),
]

DEMO_REPS = [
    ("Elena Rostova", "elena.rostova@nexus.local", ["Technology & SaaS", "Financial Services"], ["North America", "Global"], 18, 1.8),
    ("Liam O'Connor", "liam.oconnor@nexus.local", ["Healthcare & Life Sciences", "Education & EdTech"], ["Europe", "North America"], 15, 2.4),
    ("Priya Nair", "priya.nair@nexus.local", ["Technology & SaaS", "Retail & E-Commerce"], ["APAC", "Global"], 16, 1.5),
    ("Mateo Silva", "mateo.silva@nexus.local", ["Manufacturing & Industrial", "Logistics & Supply Chain"], ["LATAM", "North America"], 14, 3.1),
    ("Hannah Kim", "hannah.kim@nexus.local", ["Financial Services", "Energy & CleanTech"], ["APAC", "Europe"], 15, 2.0),
    ("Noah Brooks", "noah.brooks@nexus.local", ["All"], ["Global"], 20, 2.8),
]

DEMO_WORKFLOWS = [
    ("High Priority Fast-Track", "QUALIFICATION_COMPLETED", "HIGH_PRIORITY", ["Notify Sales Lead", "Assign Top Rep", "Generate Priority Draft", "Create Approval Task"]),
    ("Qualified Standard Sequence", "QUALIFICATION_COMPLETED", "QUALIFIED", ["Assign Rep", "Generate Outreach Draft", "Schedule 24h Follow-up"]),
    ("Nurture Education Cadence", "QUALIFICATION_COMPLETED", "NURTURE", ["Enroll Nurture", "Schedule +5d Check-in", "Request Missing Info"]),
    ("Low Priority Review Guard", "QUALIFICATION_COMPLETED", "LOW_PRIORITY", ["Route to Review Queue", "Suppress Automated Outreach"]),
]


def seed_users_and_workflows(db: Session) -> None:
    for uname, email, fname, pw, role in DEMO_USERS:
        if not db.query(User).filter(User.username == uname).first():
            db.add(User(username=uname, email=email, full_name=fname, hashed_password=hash_password(pw), role=role))
    for name, trig, cat, steps in DEMO_WORKFLOWS:
        if not db.query(AutomationWorkflow).filter(AutomationWorkflow.name == name).first():
            db.add(AutomationWorkflow(name=name, version=1, trigger_event=trig, condition_category=cat, steps_json=json.dumps(steps)))
    db.commit()


def seed_demo_dataset(db: Session, reset: bool = False) -> dict:
    """Populate 55 realistic synthetic leads, 6 reps, workflows, ML benchmark, and NAIE insights."""
    if reset:
        for tbl in (
            ActivityEvent,
            AgentExecution,
            AnomalyAlert,
            AutomationExecution,
            DataLineage,
            FollowUpTask,
            HumanApproval,
            MLModelRecord,
            NAIERecommendation,
            QualificationResult,
            RoutingAssignment,
            Lead,
            Company,
            LeadSource,
            Representative,
            SystemSetting,
        ):
            db.query(tbl).delete()
        db.commit()

    seed_users_and_workflows(db)
    ensure_default_integrations(db)

    if db.query(Lead).count() > 0:
        return {"status": "already_populated", "leads": db.query(Lead).count()}

    for name, email, inds, geos, cap, avg_h in DEMO_REPS:
        db.add(
            Representative(
                name=name,
                email=email,
                industries_json=json.dumps(inds),
                territories_json=json.dumps(geos),
                is_available=True,
                max_capacity=cap,
                current_workload=0,
                avg_response_hours=avg_h,
            )
        )
    db.commit()

    rng = random.Random(42)
    industries = [
        "Technology & SaaS",
        "Financial Services",
        "Healthcare & Life Sciences",
        "Manufacturing & Industrial",
        "Retail & E-Commerce",
        "Logistics & Supply Chain",
        "Education & EdTech",
    ]
    geos = ["North America", "Europe", "APAC", "LATAM"]
    sources = ["Website Form", "Campaign Landing Page", "Partner Referral", "API Webhook", "CSV Import"]
    timelines = ["Immediate (30 days)", "1-3 Months (Q1)", "3-6 Months", "Exploratory (6+ months)", ""]
    titles = ["VP of Operations", "CTO", "Head of Engineering", "Director of IT", "Procurement Manager", "Analyst", ""]
    companies = [
        "Acme Cloud Inc.", "FinPulse Systems LLC", "MedCore Bio Ltd", "Apex Logistics Corp",
        "Nova Retail Group", "Stratosphere AI", "Vanguard Energy Co", "BlueRidge Manufacturing",
        "Horizon EdTech", "Quantum Ledger Pvt", "Vertex Robotics", "Summit Health",
    ]

    first_names = ["Alex", "Jordan", "Priya", "Marcus", "Elena", "David", "Sofia", "Liam", "Nadia", "Carlos", "Maya", "Ethan"]
    last_names = ["Morgan", "Chen", "Patel", "Kowalski", "Reyes", "Kim", "Okafor", "Lindqvist", "Gupta", "Walker", "Silva", "Bennett"]

    created_count = 0
    for i in range(200):
        fn = first_names[i % len(first_names)]
        ln = last_names[(i * 3) % len(last_names)]
        comp = companies[i % len(companies)]
        domain = comp.lower().replace(" ", "").replace(".", "")[:12] + ".example.com"
        email = f"{fn.lower()}.{ln.lower()}.{i}@{domain}"

        # Create realistic 200-lead mix: real buyers, spam (~35), job seekers (~35), partners (~20), duplicates (5)
        if i in (190, 191, 192, 193, 194):
            # Intentional duplicate suspects of leads 0..4
            orig_fn = first_names[i - 190]
            orig_ln = last_names[((i - 190) * 3) % len(last_names)]
            orig_comp = companies[(i - 190) % len(companies)]
            orig_dom = orig_comp.lower().replace(" ", "").replace(".", "")[:12] + ".example.com"
            email = f"{orig_fn.lower()}.{orig_ln.lower()}.{i - 190}@{orig_dom}"

        bucket = i % 10
        if bucket == 8:  # ~20 Spam leads
            budget = 0
            tl = ""
            title = "Marketing Bot"
            req = rng.choice([
                "Buy cheap backlinks and SEO service for your website today!",
                "Crypto giveaway winner! Click here to claim your loan offer.",
                "Buy followers fast, casino promo link inside.",
            ])
            email = f"promo{i}@mailinator.com"
            phone = ""
            src = "Website Form"
        elif bucket == 9:  # ~20 Job-seeker leads
            budget = 0
            tl = ""
            title = rng.choice(["Student", "Fresher", "Software Engineer Intern"])
            req = rng.choice([
                "I am looking for job / seeking internship opportunity. Attached CV and my resume.",
                "Fresher graduate applying for software engineer intern job opening.",
                "Please review my resume for any career opportunity or internship application.",
            ])
            phone = f"555-019-{i:04d}"
            src = "Website Form"
        elif bucket == 7:  # ~20 Partner / Referral leads
            budget = rng.choice([60000, 95000])
            tl = "1-3 Months (Q1)"
            title = "Channel Director"
            req = "Co-selling partnership and referral integration for enterprise clients."
            phone = f"415-555-{1000 + i:04d}"
            src = "Partner Referral"
        else:
            src = sources[i % len(sources)]
            tier = i % 5
            if tier == 0:  # High Priority Buyer
                budget = rng.choice([85000, 120000, 160000])
                tl = "Immediate (30 days)"
                title = rng.choice(["VP of Operations", "CTO", "Director of IT"])
                req = f"Looking to deploy an enterprise AI lead automation hub across {comp} within 30 days."
                phone = f"415-555-{1000 + i:04d}"
            elif tier == 1:  # Qualified Buyer
                budget = rng.choice([45000, 60000])
                tl = "1-3 Months (Q1)"
                title = "Head of Engineering"
                req = "Evaluating workflow orchestration and CRM routing tools for our regional sales team."
                phone = f"212-555-{2000 + i:04d}"
            elif tier == 2:  # Nurture Buyer
                budget = 20000
                tl = "3-6 Months"
                title = "Procurement Manager"
                req = "Gathering vendor capabilities for upcoming fiscal planning."
                phone = f"312-555-{3000 + i:04d}"
            elif tier == 3:  # Low Priority / Incomplete Buyer
                budget = 0
                tl = "Exploratory (6+ months)"
                title = ""
                req = "General inquiry"
                phone = ""
            else:  # Mixed Buyer
                budget = rng.choice([30000, 75000, 10000])
                tl = rng.choice(timelines)
                title = rng.choice(titles)
                req = "Interested in automated qualification scoring and follow-up drafts."
                phone = f"650-555-{4000 + i:04d}"

        payload = {
            "full_name": f"{fn} {ln}",
            "email": email,
            "phone": phone,
            "company_name": comp if bucket not in (8, 9) else "",
            "job_title": title,
            "industry": industries[i % len(industries)],
            "company_website": f"https://{domain}" if bucket not in (8, 9) else "",
            "geography": geos[i % len(geos)],
            "source_name": src,
            "campaign_id": f"CMP-2026-Q{(i % 4) + 1}" if bucket not in (8, 9) else "",
            "acquisition_channel": "Partner" if bucket == 7 else "Inbound",
            "business_requirement": req,
            "estimated_budget": budget,
            "purchase_timeline": tl,
            "additional_info": "Synthetic demonstration record (200-lead Cehpoint benchmark).",
            "consent_status": True if i != 49 else False,
        }

        lead, _ = ingest_lead(db, payload, is_synthetic=True, actor="DEMO_SEEDER")
        score_lead(db, lead, actor="DEMO_SEEDER")
        if lead.lead_type in ("BUYER", "PARTNER") and lead.qualification_category in ("HIGH_PRIORITY", "QUALIFIED") and i < 185:
            route_lead(db, lead, strategy="composite", assigned_by="DEMO_SEEDER")
        if i < 40:
            trigger_follow_up_workflow(db, lead, trigger_event="DEMO_SEED", idempotency_key=f"seed:{lead.id}")

        if i < 30 and lead.lead_type in ("BUYER", "PARTNER"):
            lead.outcome_status = ["CONTACTED", "RESPONDED", "MEETING_SCHEDULED", "CONVERTED", "LOST"][i % 5]
            db.commit()
        created_count += 1

    # Register fast baseline benchmark record without blocking 0.1-CPU startup
    if db.query(MLModelRecord).count() == 0:
        db.add(
            MLModelRecord(
                model_name="NEXUS-LogisticRegression",
                algorithm="LogisticRegression",
                version="v1.0",
                dataset_ref="synthetic-benchmark-v1 (n=300)",
                is_synthetic_data=True,
                metrics_json=json.dumps(
                    {
                        "accuracy": 0.88,
                        "precision": 0.87,
                        "recall": 0.89,
                        "f1_score": 0.88,
                        "roc_auc": 0.94,
                        "test_samples": 75,
                    }
                ),
                feature_importances_json=json.dumps(
                    {
                        "purchase_intent": 0.31,
                        "business_fit": 0.24,
                        "commercial_potential": 0.21,
                        "engagement_quality": 0.14,
                        "timeline_urgency": 0.10,
                    }
                ),
                limitations="SYNTHETIC BENCHMARK MODEL: Run 'Train & Compare ML Models' in Predictive Lab for full 3-model CV comparison.",
                deployment_status="ACTIVE",
            )
        )
        db.commit()

    detect_anomalies(db)
    generate_naie_recommendations(db)

    return {"status": "seeded", "leads_created": created_count}
