"""Configuration, default scoring weights, thresholds, and RBAC definitions."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_URL = os.getenv("NEXUS_DATABASE_URL", f"sqlite:///{DATA_DIR / 'nexus.db'}")
SECRET_KEY = os.getenv("NEXUS_SECRET_KEY", "nexus-dev-secret-change-in-production")
ENVIRONMENT = os.getenv("NEXUS_ENV", "development")
ACCESS_TOKEN_TTL_SECONDS = int(os.getenv("NEXUS_TOKEN_TTL", "86400"))

DEFAULT_SCORING_WEIGHTS = {
    "business_fit": 0.25,
    "engagement_quality": 0.20,
    "purchase_intent": 0.25,
    "commercial_potential": 0.20,
    "data_confidence": 0.10,
}

DEFAULT_THRESHOLDS = {
    "high_priority": 80.0,
    "qualified": 60.0,
    "nurture": 40.0,
}

DEFAULT_PRIORITY_WEIGHTS = {
    "qualification": 0.45,
    "commercial": 0.25,
    "urgency": 0.20,
    "engagement": 0.10,
}

ROLES = (
    "ADMINISTRATOR",
    "MANAGER",
    "SALES_REPRESENTATIVE",
    "ANALYST",
    "VIEWER",
)

ROLE_HIERARCHY = {
    "ADMINISTRATOR": 5,
    "MANAGER": 4,
    "SALES_REPRESENTATIVE": 3,
    "ANALYST": 2,
    "VIEWER": 1,
}

SCORING_MODEL_VERSION = "nexus-qual-v2.1"
