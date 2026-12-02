"""Fixed technical instructions, bound to the verified app implementation.

This module explains controls. It never operates them or reads a patient record.
Question examples here are retrieval keys, not additions to the training dataset.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
BANK = Path(__file__).resolve().parent / "knowledge" / "workflow_references.json"


def normalise(question):
    return " ".join(question.casefold().split()).rstrip("?.!")


def references():
    return json.loads(BANK.read_text(encoding="utf-8"))


def verified(bank):
    """Changed/missing implementation invalidates these version-specific steps."""
    try:
        checks = bank["implementation_files"]
        return bool(checks) and all(
            (ROOT / relative).resolve().is_relative_to(ROOT)
            and hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() == expected
            for relative, expected in checks.items()
        )
    except (OSError, KeyError, TypeError, ValueError):
        return False


def answer(question):
    bank = references()
    matches = [entry for entry in bank["entries"]
               if normalise(question) in {normalise(q) for q in entry["questions"]}]
    if len(matches) != 1:
        return None
    base = {"label": "Verified app instructions. Demo only.",
            "clinical_review_status": "not_applicable_technical_workflow",
            "clinical_use_enabled": False, "sources": []}
    if not verified(bank):
        return {**base, "status": "unavailable",
                "message": "The app has changed since these steps were checked. Please use the visible app controls."}
    entry = matches[0]
    return {**base, "status": "workflow_help", "category": "WORKFLOW_HELP",
            "reference_id": entry["id"], "message": entry["text"],
            "sources": [{"title": "ExplainDR workflow verification (5 November 2026)",
                         "section": entry["source_section"], "evidence_status": "system-verified",
                         "checked_on": bank["checked_on"]}]}
