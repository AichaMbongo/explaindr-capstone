"""
ExplainDR API
─────────────
FastAPI backend — slim entrypoint that wires together modular routers.
"""

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
import os
import secrets

import database
import session_store
from inference import explaindr_model
from routers import auth, patients, screenings, reports, dashboard, assistant_demo
from routers import screening_sessions, assistant
from access_control import clinician

app = FastAPI(title="ExplainDR API", version="4.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("EXPLAINDR_SESSION_SECRET") or secrets.token_urlsafe(48),
    session_cookie="explaindr_session",
    max_age=60 * 60 * 8,
    same_site="lax",
    https_only=os.getenv("EXPLAINDR_COOKIE_SECURE", "false").lower() == "true",
)

# ── Register routers ──
app.include_router(auth.router)
app.include_router(patients.router, dependencies=[Depends(clinician)])
app.include_router(screenings.router, dependencies=[Depends(clinician)])
app.include_router(reports.router)
app.include_router(dashboard.router)
app.include_router(assistant_demo.router)
app.include_router(screening_sessions.router)
app.include_router(assistant.router)


@app.on_event("startup")
def startup():
    new_database = not database.DB_PATH.is_file()
    database.init_db()
    if new_database:
        session_store.migrate(database.DB_PATH)
    try:
        explaindr_model.load()
    except FileNotFoundError as e:
        print(f"⚠️  Model not loaded: {e}")


@app.get("/")
def root():
    """Serve the packaged React app, or the API status during development."""
    if frontend_dist:
        index_file = os.path.join(frontend_dist, "index.html")
        if os.path.isfile(index_file):
            return FileResponse(index_file)
    return {"message": "ExplainDR API is running"}


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "model_loaded": explaindr_model._loaded,
        "device": str(explaindr_model.device),
    }


frontend_dist = os.getenv("EXPLAINDR_FRONTEND_DIST")
if frontend_dist and os.path.isdir(frontend_dist):
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
