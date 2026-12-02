"""Opt-in educational references only. No patient data, model or clinical writes."""
import json
import os
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
import workflow_help

router = APIRouter(prefix="/api/demo/assistant", tags=["educational demo"])
LABEL = "Source-checked demo information. Clinical review pending."
BANK = Path(__file__).resolve().parents[1] / "knowledge" / "educational_references.json"


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=2000)


def require_demo():
    if os.getenv("EXPLAINDR_EDUCATIONAL_DEMO") != "1":
        raise HTTPException(404, "Educational demo is not enabled.")


def references():
    return json.loads(BANK.read_text(encoding="utf-8"))


@router.get("/questions")
def questions():
    require_demo()
    entries = references()["entries"] + workflow_help.references()["entries"]
    return {"label": LABEL, "questions": [e["questions"][0].rstrip("?") + "?" for e in entries]}


@router.post("/question")
def answer_question(body: Question):
    require_demo()
    workflow = workflow_help.answer(body.question)
    if workflow is not None:
        return workflow
    q = " ".join(body.question.casefold().split()).rstrip("?.!")
    bank = references()
    # Full-question allowlist: extra clinical or mixed requests never select text.
    matches = [e for e in bank["entries"] if q in e["questions"]]
    base = {"label": LABEL, "clinical_review_status": "pending", "clinical_use_enabled": False, "sources": []}
    if len(matches) != 1:
        return {**base, "status": "clarify", "message": "Choose one of the example questions. This demo cannot make decisions for a patient."}
    entry = matches[0]
    source = bank["sources"].get(entry["source_id"])
    if not source or not source.get("url") or not source.get("section"):
        raise HTTPException(503, "Source details are unavailable.")
    return {**base, "status": "educational_reference", "reference_id": entry["id"],
            "message": entry["text"], "sources": [source]}
