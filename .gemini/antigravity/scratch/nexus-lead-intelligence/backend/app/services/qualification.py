"""Module B: Configurable 5-Dimension Explainable Lead Qualification Engine."""

import json
from sqlalchemy.orm import Session

from app.config import (
    DEFAULT_PRIORITY_WEIGHTS,
    DEFAULT_SCORING_WEIGHTS,
    DEFAULT_THRESHOLDS,
    SCORING_MODEL_VERSION,
)
from app.models import ActivityEvent, Lead, QualificationResult, SystemSetting

TARGET_INDUSTRIES = {
    "Technology & SaaS",
    "Financial Services",
    "Healthcare & Life Sciences",
    "Manufacturing & Industrial",
    "Retail & E-Commerce",
    "Logistics & Supply Chain",
}

SENIOR_TITLE_KEYWORDS = ("vp", "vice president", "chief", "cto", "cio", "ceo", "cfo", "director", "head", "founder", "owner")

SPAM_KEYWORDS = (
    "seo service", "buy followers", "crypto giveaway", "casino", "viagra", "cheap backlinks",
    "unsubscribe", "winner", "click here", "lottery", "loan offer", "test spam", "asdf", "xxx",
)

JOB_SEEKER_KEYWORDS = (
    "looking for job", "seeking internship", "fresher", "my resume", "attached cv", "job opening",
    "career opportunity", "internship application", "hiring me", "software engineer intern", "apply for",
)


def classify_lead_type(lead: Lead) -> tuple[str, str]:
    """Filter spam and job-seeker submissions from real buyers and partners."""
    blob = " ".join([
        lead.full_name or "",
        lead.email or "",
        lead.job_title or "",
        lead.company_name or "",
        lead.business_requirement or "",
        lead.additional_info or "",
    ]).lower()

    if any(k in blob for k in SPAM_KEYWORDS) or ("@" in (lead.email or "") and any(d in lead.email.lower() for d in ("mailinator.com", "tempmail.", "spambox."))):
        return "SPAM", "Filtered as SPAM (promotional/disposable indicator detected)."
    if any(k in blob for k in JOB_SEEKER_KEYWORDS) or "student" in (lead.job_title or "").lower():
        return "JOB_SEEKER", "Filtered as JOB_SEEKER (career/internship inquiry detected)."
    if "partner" in (lead.source_name or "").lower() or "referral" in (lead.source_name or "").lower():
        return "PARTNER", "Classified as PARTNER / referral inquiry."
    return "BUYER", "Classified as legitimate BUYER inquiry."


def get_scoring_config(db: Session) -> tuple[dict, dict, dict]:
    """Load scoring weights, category thresholds, and priority weights from SystemSetting."""
    def _load(key: str, default: dict) -> dict:
        rec = db.query(SystemSetting).filter(SystemSetting.key == key).first()
        if rec:
            try:
                return json.loads(rec.value_json)
            except json.JSONDecodeError:
                pass
        return dict(default)

    return (
        _load("scoring_weights", DEFAULT_SCORING_WEIGHTS),
        _load("qualification_thresholds", DEFAULT_THRESHOLDS),
        _load("priority_weights", DEFAULT_PRIORITY_WEIGHTS),
    )


def score_lead(db: Session, lead: Lead, actor: str = "QUALIFICATION_ENGINE") -> QualificationResult:
    """Evaluate a lead across 5 dimensions, persist a versioned QualificationResult, and update Lead."""
    # Check simulated model outage setting
    outage_setting = db.query(SystemSetting).filter(SystemSetting.key == "simulate_model_outage").first()
    if outage_setting and outage_setting.value_json.strip().lower() in ("true", "1", '"true"'):
        raise RuntimeError("Model/LLM endpoint unavailable (simulated outage)")

    lead_type, type_reason = classify_lead_type(lead)
    lead.lead_type = lead_type

    weights, thresholds, priority_w = get_scoring_config(db)
    pos_factors: list[str] = []
    neg_factors: list[str] = []
    missing_info: list[str] = []

    if lead_type in ("SPAM", "JOB_SEEKER"):
        neg_factors.append(type_reason)
        result = QualificationResult(
            lead_id=lead.id,
            version=(
                (db.query(QualificationResult).filter(QualificationResult.lead_id == lead.id).order_by(QualificationResult.version.desc()).first().version + 1)
                if db.query(QualificationResult).filter(QualificationResult.lead_id == lead.id).first()
                else 1
            ),
            model_version=SCORING_MODEL_VERSION,
            business_fit=5.0,
            engagement_quality=10.0,
            purchase_intent=0.0,
            commercial_potential=0.0,
            data_confidence=round(float(lead.data_quality_score or 40.0), 2),
            final_score=5.0 if lead_type == "SPAM" else 12.0,
            category="LOW_PRIORITY",
            positive_factors_json=json.dumps([]),
            negative_factors_json=json.dumps(neg_factors),
            missing_info_json=json.dumps(["valid_commercial_intent"]),
            explanation=f"{type_reason} Automatically filtered to LOW_PRIORITY.",
            recommended_action="Keep in filtered review view; do not route to sales or send automated replies.",
            is_synthetic=lead.is_synthetic,
        )
        db.add(result)
        lead.qualification_score = result.final_score
        lead.qualification_category = "LOW_PRIORITY"
        lead.priority_index = result.final_score
        lead.intake_status = "UNQUALIFIED"
        db.add(
            ActivityEvent(
                lead_id=lead.id,
                correlation_id=lead.correlation_id,
                event_type="LEAD_FILTERED",
                actor=actor,
                source_subsystem="QUALIFICATION_ENGINE",
                description=type_reason,
            )
        )
        db.commit()
        db.refresh(result)
        db.refresh(lead)
        return result

    # 1. Business Fit (0-100)
    bf = 30.0
    if lead.industry in TARGET_INDUSTRIES:
        bf += 30.0
        pos_factors.append(f"High-alignment target industry ({lead.industry})")
    elif lead.industry and lead.industry != "Unknown":
        bf += 15.0
    else:
        neg_factors.append("Industry classification missing")
        missing_info.append("industry")

    if lead.company_name:
        bf += 15.0
    else:
        missing_info.append("company_name")

    if lead.company_website:
        bf += 10.0
    else:
        missing_info.append("company_website")

    if len((lead.business_requirement or "").strip()) >= 25:
        bf += 15.0
        pos_factors.append("Clear organizational requirement stated")
    else:
        neg_factors.append("Business requirement lacks detail")
        missing_info.append("detailed_business_requirement")
    bf = min(100.0, bf)

    # 2. Engagement Quality (0-100)
    eq = 25.0
    if lead.consent_status:
        eq += 20.0
    else:
        eq -= 15.0
        neg_factors.append("Communication consent not granted")

    req_len = len((lead.business_requirement or "").strip())
    if req_len >= 60:
        eq += 25.0
        pos_factors.append("Detailed problem statement provided")
    elif req_len >= 20:
        eq += 15.0
    else:
        neg_factors.append("Minimal requirement description")

    if lead.campaign_id:
        eq += 10.0
    if lead.phone:
        eq += 10.0
    if lead.additional_info:
        eq += 10.0
    eq = max(0.0, min(100.0, eq))

    # 3. Purchase Intent (0-100)
    pi = 20.0
    tl = (lead.purchase_timeline or "").lower()
    if any(k in tl for k in ("immediate", "this month", "30 day", "asap", "q1", "urgent")):
        pi += 40.0
        pos_factors.append(f"Near-term purchase timeline ({lead.purchase_timeline})")
    elif any(k in tl for k in ("1-3", "quarter", "60 day", "90 day", "soon")):
        pi += 28.0
        pos_factors.append(f"Active quarterly timeline ({lead.purchase_timeline})")
    elif any(k in tl for k in ("6 month", "year", "explor", "future")):
        pi += 10.0
        neg_factors.append(f"Longer-term/exploratory timeline ({lead.purchase_timeline})")
    else:
        missing_info.append("purchase_timeline")

    title_low = (lead.job_title or "").lower()
    if any(k in title_low for k in SENIOR_TITLE_KEYWORDS):
        pi += 25.0
        pos_factors.append(f"Decision-maker title ({lead.job_title})")
    elif lead.job_title:
        pi += 10.0
    else:
        missing_info.append("job_title")

    if float(lead.estimated_budget or 0) > 0:
        pi += 15.0
    pi = min(100.0, pi)

    # 4. Commercial Potential (0-100)
    budget = float(lead.estimated_budget or 0.0)
    if budget >= 100_000:
        cp = 95.0
        pos_factors.append(f"Enterprise budget (${budget:,.0f})")
    elif budget >= 50_000:
        cp = 82.0
        pos_factors.append(f"Strong mid-market budget (${budget:,.0f})")
    elif budget >= 20_000:
        cp = 65.0
    elif budget >= 5_000:
        cp = 45.0
        neg_factors.append(f"Modest estimated budget (${budget:,.0f})")
    else:
        cp = 25.0
        neg_factors.append("Estimated budget not provided or very low")
        missing_info.append("estimated_budget")

    # 5. Data Confidence (0-100)
    dc = float(lead.data_quality_score or 50.0)
    if lead.is_duplicate_suspect:
        dc = max(0.0, dc - 20.0)
        neg_factors.append("Potential duplicate record flagged for review")
    if not lead.consent_status:
        dc = max(0.0, dc - 15.0)
    dc = min(100.0, dc)

    final_score = round(
        bf * weights.get("business_fit", 0.25)
        + eq * weights.get("engagement_quality", 0.20)
        + pi * weights.get("purchase_intent", 0.25)
        + cp * weights.get("commercial_potential", 0.20)
        + dc * weights.get("data_confidence", 0.10),
        2,
    )

    if final_score >= thresholds.get("high_priority", 80.0):
        category = "HIGH_PRIORITY"
        rec_action = "Prioritize human sales review, assign top-matched representative, and prepare personalized outreach."
    elif final_score >= thresholds.get("qualified", 60.0):
        category = "QUALIFIED"
        rec_action = "Assign to appropriate representative and initiate standard qualification follow-up sequence."
    elif final_score >= thresholds.get("nurture", 40.0):
        category = "NURTURE"
        rec_action = "Enroll in automated nurture workflow and request missing qualification details."
    else:
        category = "LOW_PRIORITY"
        rec_action = "Place in review queue; avoid automated outreach until stronger evidence is gathered."

    # Composite Priority Index (kept distinct from qualification score)
    priority_index = round(
        min(
            100.0,
            final_score * priority_w.get("qualification", 0.45)
            + cp * priority_w.get("commercial", 0.25)
            + pi * priority_w.get("urgency", 0.20)
            + eq * priority_w.get("engagement", 0.10),
        ),
        2,
    )

    explanation = (
        f"Score {final_score}/100 ({category}). "
        f"Strengths: {', '.join(pos_factors[:3]) if pos_factors else 'Limited positive signals'}. "
        f"Gaps: {', '.join(neg_factors[:2]) if neg_factors else 'None identified'}. "
        "Note: High score reflects measured evidence and inferred fit, not guaranteed conversion."
    )

    prev_latest = (
        db.query(QualificationResult)
        .filter(QualificationResult.lead_id == lead.id)
        .order_by(QualificationResult.version.desc())
        .first()
    )
    next_version = (prev_latest.version + 1) if prev_latest else 1

    result = QualificationResult(
        lead_id=lead.id,
        version=next_version,
        model_version=SCORING_MODEL_VERSION,
        business_fit=round(bf, 2),
        engagement_quality=round(eq, 2),
        purchase_intent=round(pi, 2),
        commercial_potential=round(cp, 2),
        data_confidence=round(dc, 2),
        final_score=final_score,
        category=category,
        positive_factors_json=json.dumps(pos_factors),
        negative_factors_json=json.dumps(neg_factors),
        missing_info_json=json.dumps(list(dict.fromkeys(missing_info))),
        explanation=explanation,
        recommended_action=rec_action,
        is_synthetic=lead.is_synthetic,
    )
    db.add(result)

    lead.qualification_score = final_score
    lead.qualification_category = category
    lead.priority_index = priority_index
    lead.intake_status = "UNQUALIFIED" if (category == "LOW_PRIORITY" and final_score < 30.0) else "QUALIFIED"

    db.add(
        ActivityEvent(
            lead_id=lead.id,
            correlation_id=lead.correlation_id,
            event_type="QUALIFICATION_COMPLETED",
            actor=actor,
            source_subsystem="QUALIFICATION_ENGINE",
            description=f"Qualified as {category} (score={final_score}, v{next_version}).",
            payload_json=json.dumps({"version": next_version, "score": final_score, "category": category}),
        )
    )
    db.commit()
    db.refresh(result)
    db.refresh(lead)
    return result
