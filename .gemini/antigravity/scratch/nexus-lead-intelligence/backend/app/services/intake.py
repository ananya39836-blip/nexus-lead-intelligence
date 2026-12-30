"""Module A: Multi-Source Lead Intake, Validation, Normalization, Lineage, and Duplicate Detection."""

import csv
import io
import json
import re
import uuid
from sqlalchemy.orm import Session

from app.models import (
    ActivityEvent,
    Company,
    DataLineage,
    Lead,
    LeadSource,
)
from app.security import sanitize_untrusted_text

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")

INDUSTRY_MAP = {
    "saas": "Technology & SaaS",
    "software": "Technology & SaaS",
    "tech": "Technology & SaaS",
    "technology": "Technology & SaaS",
    "ai": "Technology & SaaS",
    "cloud": "Technology & SaaS",
    "fintech": "Financial Services",
    "finance": "Financial Services",
    "banking": "Financial Services",
    "insurance": "Financial Services",
    "healthcare": "Healthcare & Life Sciences",
    "health": "Healthcare & Life Sciences",
    "medtech": "Healthcare & Life Sciences",
    "biotech": "Healthcare & Life Sciences",
    "ecommerce": "Retail & E-Commerce",
    "e-commerce": "Retail & E-Commerce",
    "retail": "Retail & E-Commerce",
    "manufacturing": "Manufacturing & Industrial",
    "industrial": "Manufacturing & Industrial",
    "logistics": "Logistics & Supply Chain",
    "supply chain": "Logistics & Supply Chain",
    "education": "Education & EdTech",
    "edtech": "Education & EdTech",
    "energy": "Energy & CleanTech",
    "real estate": "Real Estate & PropTech",
}


def normalize_email(email: str) -> tuple[str, bool]:
    cleaned = (email or "").strip().lower()
    return cleaned, bool(EMAIL_REGEX.match(cleaned))


def normalize_phone(phone: str) -> str:
    if not phone:
        return ""
    digits = re.sub(r"\D", "", phone)
    if len(digits) == 10:
        return f"+1-{digits[:3]}-{digits[3:6]}-{digits[6:]}"
    if len(digits) > 10:
        return f"+{digits[:-10]}-{digits[-10:-7]}-{digits[-7:-4]}-{digits[-4:]}"
    return digits


def normalize_company_name(name: str) -> str:
    if not name:
        return ""
    cleaned = re.sub(r"[,.]", " ", name.strip())
    cleaned = re.sub(
        r"\b(inc|incorporated|llc|ltd|limited|corp|corporation|pvt|plc|gmbh|co)\b",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    return re.sub(r"\s+", " ", cleaned).strip().title()


def normalize_industry(industry: str) -> str:
    if not industry:
        return "Unknown"
    low = industry.strip().lower()
    for key, standard in INDUSTRY_MAP.items():
        if key in low:
            return standard
    return industry.strip().title()


def classify_budget_tier(budget: float) -> str:
    if budget <= 0:
        return "Unknown"
    if budget >= 100_000:
        return "Enterprise ($100k+)"
    if budget >= 40_000:
        return "Mid-Market ($40k-$99k)"
    if budget >= 15_000:
        return "Growth ($15k-$39k)"
    return "Starter (<$15k)"


def compute_data_quality(payload: dict, email_valid: bool) -> tuple[float, list[str]]:
    checks = [
        ("full_name", bool(payload.get("full_name", "").strip()), 15),
        ("email_valid", email_valid, 20),
        ("phone", bool(payload.get("phone", "").strip()), 10),
        ("company_name", bool(payload.get("company_name", "").strip()), 15),
        ("job_title", bool(payload.get("job_title", "").strip()), 10),
        ("industry", bool(payload.get("industry", "").strip()), 10),
        ("business_requirement", len(payload.get("business_requirement", "").strip()) >= 10, 10),
        ("estimated_budget", float(payload.get("estimated_budget") or 0) > 0, 5),
        ("purchase_timeline", bool(payload.get("purchase_timeline", "").strip()), 5),
    ]
    score = sum(weight for _, ok, weight in checks if ok)
    missing = [name for name, ok, _ in checks if not ok]
    return float(score), missing


def find_duplicate_candidates(
    db: Session, norm_email: str, norm_phone: str, norm_company: str, full_name: str
) -> list[Lead]:
    """Identify potential duplicate leads without automatically merging."""
    candidates: dict[int, Lead] = {}
    if norm_email:
        for row in db.query(Lead).filter(Lead.normalized_email == norm_email).all():
            candidates[row.id] = row
    if norm_phone and len(norm_phone) >= 7:
        for row in db.query(Lead).filter(Lead.normalized_phone == norm_phone).all():
            candidates[row.id] = row
    if norm_company and full_name:
        for row in (
            db.query(Lead)
            .filter(Lead.company_name.ilike(f"%{norm_company}%"), Lead.full_name.ilike(full_name.strip()))
            .all()
        ):
            candidates[row.id] = row
    return list(candidates.values())


def _record_lineage(
    db: Session, lead_id: int, field_name: str, orig: str, norm: str, source: str
) -> None:
    if (orig or "") != (norm or ""):
        db.add(
            DataLineage(
                lead_id=lead_id,
                field_name=field_name,
                original_value=str(orig or ""),
                normalized_value=str(norm or ""),
                source=source,
                modification_origin="SYSTEM_NORMALIZATION",
            )
        )


def ingest_lead(
    db: Session,
    payload: dict,
    is_synthetic: bool = False,
    actor: str = "INTAKE_ENGINE",
) -> tuple[Lead, dict]:
    """Validate, normalize, detect duplicates, persist lead + lineage + events."""
    correlation_id = f"corr-{uuid.uuid4().hex[:12]}"
    lead_uid = f"LEAD-{uuid.uuid4().hex[:8].upper()}"

    raw_email = payload.get("email", "")
    norm_email, email_valid = normalize_email(raw_email)
    if not email_valid:
        raise ValueError(f"Invalid email format: '{raw_email}'")

    raw_name = (payload.get("full_name") or "").strip()
    if not raw_name:
        raise ValueError("full_name is mandatory")

    raw_phone = payload.get("phone", "")
    norm_phone = normalize_phone(raw_phone)
    raw_company = payload.get("company_name", "")
    norm_company = normalize_company_name(raw_company)
    raw_industry = payload.get("industry", "")
    norm_industry = normalize_industry(raw_industry)
    budget = float(payload.get("estimated_budget") or 0.0)
    budget_tier = classify_budget_tier(budget)

    req_clean, req_flagged = sanitize_untrusted_text(payload.get("business_requirement", ""))
    add_clean, add_flagged = sanitize_untrusted_text(payload.get("additional_info", ""))
    injection_flagged = req_flagged or add_flagged

    quality_score, missing_fields = compute_data_quality(payload, email_valid)

    # Upsert normalized Company
    company_obj = None
    if norm_company:
        company_obj = db.query(Company).filter(Company.normalized_name == norm_company).first()
        if company_obj is None:
            size_tier = "Enterprise" if budget >= 100_000 else ("Mid-Market" if budget >= 30_000 else "SMB")
            company_obj = Company(
                name=raw_company.strip() or norm_company,
                normalized_name=norm_company,
                industry=norm_industry,
                website=payload.get("company_website", ""),
                size_tier=size_tier,
                geography=payload.get("geography", "Global") or "Global",
            )
            db.add(company_obj)
            db.flush()

    # Upsert LeadSource
    source_name = (payload.get("source_name") or "Website Form").strip()
    source_obj = db.query(LeadSource).filter(LeadSource.name == source_name).first()
    if source_obj is None:
        source_obj = LeadSource(
            name=source_name,
            channel_type=payload.get("acquisition_channel") or "Inbound",
            description=f"Auto-registered source: {source_name}",
        )
        db.add(source_obj)
        db.flush()

    dups = find_duplicate_candidates(db, norm_email, norm_phone, norm_company, raw_name)
    is_dup = len(dups) > 0
    dup_of_id = dups[0].id if dups else None

    lead = Lead(
        lead_uid=lead_uid,
        full_name=raw_name,
        email=raw_email.strip(),
        normalized_email=norm_email,
        phone=raw_phone,
        normalized_phone=norm_phone,
        company_name=norm_company or raw_company.strip(),
        company_id=company_obj.id if company_obj else None,
        job_title=(payload.get("job_title") or "").strip(),
        industry=norm_industry,
        company_website=(payload.get("company_website") or "").strip(),
        geography=(payload.get("geography") or "Global").strip(),
        source_name=source_name,
        source_id=source_obj.id,
        campaign_id=(payload.get("campaign_id") or "").strip(),
        acquisition_channel=(payload.get("acquisition_channel") or "Inbound").strip(),
        business_requirement=req_clean,
        estimated_budget=budget,
        budget_tier=budget_tier,
        purchase_timeline=(payload.get("purchase_timeline") or "Unknown").strip(),
        additional_info=add_clean,
        consent_status=bool(payload.get("consent_status", True)),
        do_not_contact=not bool(payload.get("consent_status", True)),
        intake_status="QUALIFICATION_PENDING",
        qualification_category="PENDING",
        is_duplicate_suspect=is_dup,
        duplicate_of_id=dup_of_id,
        is_synthetic=is_synthetic,
        correlation_id=correlation_id,
        data_quality_score=quality_score,
    )
    db.add(lead)
    db.flush()

    # Record lineage
    _record_lineage(db, lead.id, "email", raw_email, norm_email, source_name)
    _record_lineage(db, lead.id, "phone", raw_phone, norm_phone, source_name)
    _record_lineage(db, lead.id, "company_name", raw_company, norm_company, source_name)
    _record_lineage(db, lead.id, "industry", raw_industry, norm_industry, source_name)

    # Lifecycle audit events: NEW -> VALIDATING -> NORMALIZED -> QUALIFICATION_PENDING
    db.add(
        ActivityEvent(
            lead_id=lead.id,
            correlation_id=correlation_id,
            event_type="LEAD_CREATED",
            actor=actor,
            source_subsystem="INTAKE",
            description=f"Lead {lead.full_name} ({lead.lead_uid}) ingested via {source_name}.",
            payload_json=json.dumps(
                {
                    "data_quality_score": quality_score,
                    "missing_fields": missing_fields,
                    "duplicate_suspect": is_dup,
                    "prompt_injection_flagged": injection_flagged,
                }
            ),
        )
    )
    db.commit()
    db.refresh(lead)

    return lead, {
        "email_valid": email_valid,
        "data_quality_score": quality_score,
        "missing_fields": missing_fields,
        "duplicate_suspect": is_dup,
        "duplicate_of_id": dup_of_id,
        "prompt_injection_flagged": injection_flagged,
    }


def import_leads_from_csv(db: Session, csv_text: str, source_name: str = "CSV Upload") -> dict:
    """Parse CSV content and ingest each valid row while capturing row-level errors."""
    reader = csv.DictReader(io.StringIO(csv_text))
    if not reader.fieldnames:
        raise ValueError("CSV file is empty or missing header row")

    imported: list[int] = []
    duplicates = 0
    errors: list[dict] = []

    for row_num, row in enumerate(reader, start=2):
        try:
            payload = {
                "full_name": row.get("full_name") or row.get("name") or "",
                "email": row.get("email") or "",
                "phone": row.get("phone") or "",
                "company_name": row.get("company_name") or row.get("company") or "",
                "job_title": row.get("job_title") or row.get("title") or "",
                "industry": row.get("industry") or "",
                "company_website": row.get("company_website") or row.get("website") or "",
                "geography": row.get("geography") or row.get("region") or "Global",
                "source_name": row.get("source_name") or source_name,
                "campaign_id": row.get("campaign_id") or "",
                "acquisition_channel": row.get("acquisition_channel") or "CSV Import",
                "business_requirement": row.get("business_requirement") or row.get("requirement") or "",
                "estimated_budget": float(row.get("estimated_budget") or row.get("budget") or 0),
                "purchase_timeline": row.get("purchase_timeline") or row.get("timeline") or "Unknown",
                "additional_info": row.get("additional_info") or "",
                "consent_status": str(row.get("consent_status", "true")).lower() not in ("false", "0", "no"),
            }
            lead, meta = ingest_lead(db, payload, actor="CSV_IMPORTER")
            imported.append(lead.id)
            if meta["duplicate_suspect"]:
                duplicates += 1
        except Exception as exc:
            db.rollback()
            errors.append({"row": row_num, "error": str(exc)})

    return {
        "imported_count": len(imported),
        "imported_ids": imported,
        "duplicate_suspects": duplicates,
        "error_count": len(errors),
        "errors": errors,
    }
