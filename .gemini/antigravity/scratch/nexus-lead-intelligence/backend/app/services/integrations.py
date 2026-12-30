"""Part 3: Modular Enterprise Integration Center (Simulated & Local-First Adapters)."""

from datetime import datetime, timezone
import json
from sqlalchemy.orm import Session

from app.models import IntegrationConfig

DEFAULT_INTEGRATIONS = [
    {"name": "CSV & Excel Importer", "adapter_type": "FILE_IMPORT", "status": "CONNECTED"},
    {"name": "Inbound Webhook Gateway", "adapter_type": "WEBHOOK", "status": "CONNECTED"},
    {"name": "Google Sheets Sync", "adapter_type": "SPREADSHEET", "status": "SIMULATED"},
    {"name": "Email Provider (SMTP/SendGrid)", "adapter_type": "MESSAGING", "status": "SIMULATED"},
    {"name": "Enterprise CRM (Salesforce/HubSpot)", "adapter_type": "CRM", "status": "SIMULATED"},
    {"name": "Slack / MS Teams Alerts", "adapter_type": "NOTIFICATION", "status": "SIMULATED"},
]


def ensure_default_integrations(db: Session) -> list[IntegrationConfig]:
    for item in DEFAULT_INTEGRATIONS:
        exists = db.query(IntegrationConfig).filter(IntegrationConfig.name == item["name"]).first()
        if not exists:
            db.add(
                IntegrationConfig(
                    name=item["name"],
                    adapter_type=item["adapter_type"],
                    status=item["status"],
                    config_json=json.dumps({"mode": "local_safe_simulation"}),
                )
            )
    db.commit()
    return db.query(IntegrationConfig).order_by(IntegrationConfig.id.asc()).all()


def run_integration_sync(db: Session, integration_id: int) -> IntegrationConfig:
    """Simulate a safe synchronization check without requiring external paid APIs."""
    cfg = db.query(IntegrationConfig).filter(IntegrationConfig.id == integration_id).first()
    if not cfg:
        raise ValueError("Integration not found")
    cfg.last_sync_at = datetime.now(timezone.utc)
    cfg.exported_count += 1
    cfg.last_error = ""
    db.commit()
    db.refresh(cfg)
    return cfg
