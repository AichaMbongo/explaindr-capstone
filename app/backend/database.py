"""
ExplainDR Database Module
─────────────────────────
SQLite database for patient records and screening history.
Minimal schema designed for a clinical screening workflow.

Tables:
    patients    — patient demographics (ID, name, age, sex)
    screenings  — screening results linked to a patient
"""

import sqlite3
import json
import os
import sys
from datetime import datetime
from runtime_paths import user_data_path

DB_PATH = user_data_path("explaindr.db")


def get_connection() -> sqlite3.Connection:
    """Returns a connection with row_factory set for dict-like access."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Creates tables if they don't exist. Called once at app startup."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            username        TEXT    NOT NULL UNIQUE,
            password_hash   TEXT    NOT NULL,
            full_name       TEXT    NOT NULL,
            role            TEXT    NOT NULL DEFAULT 'clinician'
                            CHECK(role IN ('clinician', 'admin')),
            status          TEXT    NOT NULL DEFAULT 'pending'
                            CHECK(status IN ('active', 'inactive', 'pending')),
            created_at      TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id      TEXT    NOT NULL UNIQUE,
            name            TEXT    NOT NULL,
            age             INTEGER,
            sex             TEXT    CHECK(sex IN ('Male', 'Female', 'Other')),
            created_at      TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS screenings (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id      INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
            filename        TEXT,
            eye             TEXT    CHECK(eye IN ('OD', 'OS', 'Unknown')),
            prediction_stage    INTEGER NOT NULL,
            prediction_label    TEXT    NOT NULL,
            severity            TEXT    NOT NULL,
            description         TEXT,
            confidence          REAL    NOT NULL,
            confidence_scores   TEXT,
            image_quality       TEXT    DEFAULT 'Acceptable',
            images_preprocessed TEXT,
            images_gradcam      TEXT,
            images_lime         TEXT,
            images_lime_pos     TEXT,
            bias_vector         TEXT,
            model               TEXT,
            device              TEXT,
            processing_time     REAL,
            timing_breakdown    TEXT,
            clinical_action     TEXT    CHECK(clinical_action IN ('accepted', 'refer_anyway', 'needs_review', NULL)),
            created_at          TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
    """)

    # A fresh desktop installation has its own per-user database. Bootstrap
    # its first administrator only when Electron explicitly supplies setup
    # credentials; development databases and existing installations are left
    # untouched.
    bootstrap_password = os.getenv("EXPLAINDR_BOOTSTRAP_ADMIN_PASSWORD")
    if getattr(sys, "frozen", False) and bootstrap_password:
        user_count = cursor.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if user_count == 0:
            cursor.execute(
                "INSERT INTO users (username, password_hash, full_name, role, status) VALUES (?, ?, ?, 'admin', 'active')",
                (
                    os.getenv("EXPLAINDR_BOOTSTRAP_ADMIN_USERNAME", "admin"),
                    _hash_password(bootstrap_password),
                    os.getenv("EXPLAINDR_BOOTSTRAP_ADMIN_NAME", "ExplainDR Administrator"),
                ),
            )

    conn.commit()
    conn.close()
    print(f"Database initialised at {DB_PATH}")


# ── Patient CRUD ──────────────────────────────────────────────────────────

def create_patient(patient_id: str, name: str, age: int = None,
                   sex: str = None) -> dict:
    """Registers a new patient. Returns the created record."""
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO patients (patient_id, name, age, sex) VALUES (?, ?, ?, ?)",
            (patient_id, name, age, sex),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM patients WHERE patient_id = ?", (patient_id,)
        ).fetchone()
        return dict(row)
    except sqlite3.IntegrityError:
        raise ValueError(f"Patient ID '{patient_id}' already exists.")
    finally:
        conn.close()


def generate_patient_id() -> str:
    """Generates the next patient ID in format P-XXXXX."""
    conn = get_connection()
    row = conn.execute(
        "SELECT patient_id FROM patients WHERE patient_id LIKE 'P-%' ORDER BY patient_id DESC LIMIT 1"
    ).fetchone()
    conn.close()

    if not row:
        return "P-00001"

    try:
        last_num = int(row["patient_id"].split("-")[1])
        return f"P-{last_num + 1:05d}"
    except (IndexError, ValueError):
        return f"P-{99999}"


def get_patient(patient_db_id: int) -> dict | None:
    """Fetches a patient by internal database ID."""
    conn = get_connection()
    row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_db_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def search_patients(query: str = "") -> list[dict]:
    """Searches patients by ID or name. Returns all if query is empty."""
    conn = get_connection()
    if query:
        rows = conn.execute(
            "SELECT * FROM patients WHERE patient_id LIKE ? OR name LIKE ? ORDER BY name",
            (f"%{query}%", f"%{query}%"),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM patients ORDER BY created_at DESC LIMIT 50").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_patient(patient_db_id: int, name: str = None, age: int = None,
                   sex: str = None) -> dict | None:
    """Updates patient details. Returns updated record."""
    conn = get_connection()
    patient = get_patient(patient_db_id)
    if not patient:
        conn.close()
        return None

    conn.execute(
        "UPDATE patients SET name = ?, age = ?, sex = ? WHERE id = ?",
        (
            name if name is not None else patient["name"],
            age if age is not None else patient["age"],
            sex if sex is not None else patient["sex"],
            patient_db_id,
        ),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_db_id,)).fetchone()
    conn.close()
    return dict(row)


# ── User Auth ─────────────────────────────────────────────────────────────

import bcrypt


def _hash_password(password: str) -> str:
    """Hashes a password with bcrypt."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def _verify_password(password: str, hashed: str) -> bool:
    """Verifies a password against a bcrypt hash."""
    return bcrypt.checkpw(password.encode(), hashed.encode())


def create_user(username: str, password: str, full_name: str,
                role: str = "clinician", status: str = "pending") -> dict:
    """Registers a new user. Returns the created record (without password)."""
    if role not in ("clinician", "admin"):
        raise ValueError("Role must be 'clinician' or 'admin'.")
    if status not in ("active", "inactive", "pending"):
        raise ValueError("Status must be 'active', 'inactive', or 'pending'.")

    password_hash = _hash_password(password)

    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash, full_name, role, status) VALUES (?, ?, ?, ?, ?)",
            (username, password_hash, full_name, role, status),
        )
        conn.commit()
        row = conn.execute(
            "SELECT id, username, full_name, role, status, created_at FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        return dict(row)
    except sqlite3.IntegrityError:
        raise ValueError(f"Username '{username}' already exists.")
    finally:
        conn.close()


def verify_user(username: str, password: str) -> dict | None:
    """Verifies credentials. Returns user dict or None. Only active users can log in."""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()
    conn.close()

    if not row:
        return None

    if not _verify_password(password, row["password_hash"]):
        return None

    if row["status"] != "active":
        return {"error": "pending" if row["status"] == "pending" else "inactive"}

    return {
        "id": row["id"],
        "username": row["username"],
        "full_name": row["full_name"],
        "role": row["role"],
        "status": row["status"],
    }


def get_active_user(user_id: int) -> dict | None:
    """Returns a session user only if their account remains active."""
    conn = get_connection()
    row = conn.execute(
        "SELECT id, username, full_name, role, status FROM users WHERE id = ? AND status = 'active'",
        (user_id,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def update_user(user_id: int, full_name: str = None, role: str = None,
                status: str = None) -> dict | None:
    """Updates user details. Returns updated record."""
    conn = get_connection()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user:
        conn.close()
        return None

    conn.execute(
        "UPDATE users SET full_name = ?, role = ?, status = ? WHERE id = ?",
        (
            full_name if full_name is not None else user["full_name"],
            role if role is not None else user["role"],
            status if status is not None else user["status"],
            user_id,
        ),
    )
    conn.commit()
    row = conn.execute(
        "SELECT id, username, full_name, role, status, created_at FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    conn.close()
    return dict(row)


def get_all_users() -> list[dict]:
    """Returns all users (without passwords). For admin view."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, username, full_name, role, status, created_at FROM users ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Screening CRUD ────────────────────────────────────────────────────────

def save_screening(patient_db_id: int, analysis_result: dict,
                   eye: str = "Unknown") -> dict:
    """
    Saves a completed screening to the database.

    Args:
        patient_db_id:   Internal patient ID (patients.id)
        analysis_result: The dict returned by ExplainDRModel.predict()
        eye:             Which eye was scanned ('OD', 'OS', or 'Unknown')

    Returns:
        The saved screening record as a dict.
    """
    pred = analysis_result["prediction"]
    images = analysis_result["images"]
    meta = analysis_result["metadata"]

    conn = get_connection()
    cursor = conn.execute(
        """
        INSERT INTO screenings (
            patient_id, filename, eye,
            prediction_stage, prediction_label, severity, description, confidence,
            confidence_scores, image_quality,
            images_preprocessed, images_gradcam, images_lime, images_lime_pos,
            bias_vector, model, device, processing_time, timing_breakdown
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            patient_db_id,
            analysis_result.get("filename", ""),
            eye,
            pred["stage"],
            pred["label"],
            pred["severity"],
            pred["description"],
            pred["confidence"],
            json.dumps(analysis_result.get("confidence_scores", [])),
            "Acceptable",
            images.get("preprocessed", ""),
            images.get("heatmap_overlay", ""),
            images.get("lime_overlay", ""),
            images.get("lime_positive", ""),
            json.dumps(meta.get("bias_vector", [])),
            meta.get("model", ""),
            meta.get("device", ""),
            meta.get("processing_time", 0),
            json.dumps(meta.get("timing", {})),
        ),
    )
    conn.commit()

    screening_id = cursor.lastrowid
    row = conn.execute("SELECT * FROM screenings WHERE id = ?", (screening_id,)).fetchone()
    conn.close()
    return _screening_to_dict(row)


def get_patient_screenings(patient_db_id: int) -> list[dict]:
    """Returns all screenings for a patient, most recent first."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM screenings WHERE patient_id = ? ORDER BY created_at DESC",
        (patient_db_id,),
    ).fetchall()
    conn.close()
    return [_screening_to_dict(r) for r in rows]


def get_screening(screening_id: int) -> dict | None:
    """Fetches a single screening by ID."""
    conn = get_connection()
    row = conn.execute("SELECT * FROM screenings WHERE id = ?", (screening_id,)).fetchone()
    conn.close()
    return _screening_to_dict(row) if row else None


def _screening_to_dict(row: sqlite3.Row) -> dict:
    """Converts a screening row to a clean dict with parsed JSON fields."""
    d = dict(row)
    # Parse JSON fields back to Python objects
    if d.get("confidence_scores"):
        try:
            d["confidence_scores"] = json.loads(d["confidence_scores"])
        except (json.JSONDecodeError, TypeError):
            d["confidence_scores"] = []
    if d.get("bias_vector"):
        try:
            d["bias_vector"] = json.loads(d["bias_vector"])
        except (json.JSONDecodeError, TypeError):
            d["bias_vector"] = []
    return d


def update_clinical_action(screening_id: int, action: str) -> dict | None:
    """Updates the clinical action for a screening."""
    if action not in ("accepted", "refer_anyway", "needs_review"):
        raise ValueError("Action must be 'accepted', 'refer_anyway', or 'needs_review'.")
    conn = get_connection()
    conn.execute(
        "UPDATE screenings SET clinical_action = ? WHERE id = ?",
        (action, screening_id),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM screenings WHERE id = ?", (screening_id,)).fetchone()
    conn.close()
    return _screening_to_dict(row) if row else None


# ── Dashboard stats ───────────────────────────────────────────────────────

def get_dashboard_stats() -> dict:
    """Returns aggregate screening statistics for the clinical dashboard."""
    conn = get_connection()

    total = conn.execute("SELECT COUNT(*) as n FROM screenings").fetchone()["n"]
    patients_count = conn.execute("SELECT COUNT(*) as n FROM patients").fetchone()["n"]

    # Stage distribution
    stage_dist = conn.execute(
        "SELECT prediction_stage, prediction_label, COUNT(*) as count "
        "FROM screenings GROUP BY prediction_stage ORDER BY prediction_stage"
    ).fetchall()

    # Urgent referrals (Stage 3 + 4)
    urgent = conn.execute(
        "SELECT COUNT(*) as n FROM screenings WHERE prediction_stage >= 3"
    ).fetchone()["n"]

    # Average confidence
    avg_conf_row = conn.execute(
        "SELECT AVG(confidence) as avg FROM screenings"
    ).fetchone()
    avg_confidence = round(avg_conf_row["avg"], 1) if avg_conf_row["avg"] else 0

    # Screenings today
    today_count = conn.execute(
        "SELECT COUNT(*) as n FROM screenings WHERE date(created_at) = date('now', 'localtime')"
    ).fetchone()["n"]

    pending_decisions = conn.execute(
        "SELECT COUNT(*) as n FROM screenings WHERE clinical_action IS NULL"
    ).fetchone()["n"]

    # Average processing time
    avg_time_row = conn.execute(
        "SELECT AVG(processing_time) as avg FROM screenings WHERE processing_time > 0"
    ).fetchone()
    avg_processing_time = round(avg_time_row["avg"], 1) if avg_time_row["avg"] else 0

    # Referral outcomes
    referral_outcomes = []
    for label, stages in [("No Action", [0]), ("Routine Monitoring", [1]), ("Specialist Referral", [2]), ("Urgent/Immediate Referral", [3, 4])]:
        count = conn.execute(
            f"SELECT COUNT(*) as n FROM screenings WHERE prediction_stage IN ({','.join('?' * len(stages))})",
            stages,
        ).fetchone()["n"]
        referral_outcomes.append({"label": label, "count": count})

    # Confidence distribution (bands)
    conf_bands = []
    for label, low, high in [("0–50%", 0, 50), ("50–70%", 50, 70), ("70–90%", 70, 90), ("90–100%", 90, 101)]:
        count = conn.execute(
            "SELECT COUNT(*) as n FROM screenings WHERE confidence >= ? AND confidence < ?",
            (low, high),
        ).fetchone()["n"]
        conf_bands.append({"band": label, "count": count})

    # Screenings + referrals per day (last 14 days)
    daily = conn.execute(
        """
        SELECT date(created_at) as day,
               COUNT(*) as count,
               SUM(CASE WHEN prediction_stage >= 3 THEN 1 ELSE 0 END) as referrals,
               SUM(CASE WHEN prediction_stage = 0 THEN 1 ELSE 0 END) as stage_0,
               SUM(CASE WHEN prediction_stage = 1 THEN 1 ELSE 0 END) as stage_1,
               SUM(CASE WHEN prediction_stage = 2 THEN 1 ELSE 0 END) as stage_2,
               SUM(CASE WHEN prediction_stage = 3 THEN 1 ELSE 0 END) as stage_3,
               SUM(CASE WHEN prediction_stage = 4 THEN 1 ELSE 0 END) as stage_4
        FROM screenings
        WHERE created_at >= datetime('now', 'localtime', '-14 days')
        GROUP BY date(created_at)
        ORDER BY day
        """
    ).fetchall()

    attention = conn.execute(
        """
        SELECT s.id, s.prediction_stage, s.prediction_label, s.severity,
               s.confidence, s.clinical_action, s.created_at,
               p.patient_id as hospital_id
        FROM screenings s JOIN patients p ON s.patient_id = p.id
        WHERE s.clinical_action IS NULL OR s.prediction_stage >= 3
        ORDER BY CASE WHEN s.prediction_stage >= 3 THEN 0 ELSE 1 END, s.created_at DESC
        LIMIT 8
        """
    ).fetchall()

    # Recent screenings with eye laterality
    recent = conn.execute(
        """
        SELECT s.id, s.prediction_stage, s.prediction_label, s.severity,
               s.confidence, s.eye, s.created_at,
               p.patient_id as hospital_id, p.name as patient_name
        FROM screenings s
        JOIN patients p ON s.patient_id = p.id
        ORDER BY s.created_at DESC LIMIT 10
        """
    ).fetchall()

    conn.close()

    return {
        "total_screenings": total,
        "total_patients": patients_count,
        "urgent_referrals": urgent,
        "average_confidence": avg_confidence,
        "screenings_today": today_count,
        "pending_decisions": pending_decisions,
        "avg_processing_time": avg_processing_time,
        "stage_distribution": [dict(r) for r in stage_dist],
        "referral_outcomes": referral_outcomes,
        "daily_screenings": [dict(r) for r in daily],
        "recent_screenings": [
            {
                "id": r["id"],
                "patient_id": r["hospital_id"],
                "patient_name": r["patient_name"],
                "prediction_label": r["prediction_label"],
                "prediction_stage": r["prediction_stage"],
                "severity": r["severity"],
                "confidence": r["confidence"],
                "eye": r["eye"],
                "created_at": r["created_at"],
            }
            for r in recent
        ],
        "patients_needing_attention": [
            {"id": r["id"], "patient_id": r["hospital_id"], "prediction_stage": r["prediction_stage"], "prediction_label": r["prediction_label"], "severity": r["severity"], "confidence": r["confidence"], "clinical_action": r["clinical_action"], "created_at": r["created_at"]}
            for r in attention
        ],
    }


def get_admin_stats() -> dict:
    """Returns technical/admin statistics for the admin dashboard."""
    conn = get_connection()

    # Processing time stats
    time_stats = conn.execute(
        """
        SELECT
            MIN(processing_time) as min_time,
            MAX(processing_time) as max_time,
            AVG(processing_time) as avg_time,
            COUNT(*) as total_with_time
        FROM screenings WHERE processing_time > 0
        """
    ).fetchone()

    # Timing breakdown averages (parse JSON from each row)
    breakdown_rows = conn.execute(
        "SELECT timing_breakdown FROM screenings WHERE timing_breakdown IS NOT NULL AND timing_breakdown != '{}'"
    ).fetchall()

    timing_avg = {"preprocess": 0, "inference": 0, "gradcam": 0, "lime": 0, "total": 0}
    if breakdown_rows:
        counts = 0
        for row in breakdown_rows:
            try:
                t = json.loads(row["timing_breakdown"])
                for k in timing_avg:
                    timing_avg[k] += t.get(k, 0)
                counts += 1
            except (json.JSONDecodeError, TypeError):
                continue
        if counts > 0:
            timing_avg = {k: round(v / counts, 2) for k, v in timing_avg.items()}

    # Confidence stats
    conf_stats = conn.execute(
        """
        SELECT
            MIN(confidence) as min_conf,
            MAX(confidence) as max_conf,
            AVG(confidence) as avg_conf,
            COUNT(CASE WHEN confidence < 60 THEN 1 END) as low_confidence_count
        FROM screenings
        """
    ).fetchone()

    # User counts
    user_counts = conn.execute(
        "SELECT role, COUNT(*) as count FROM users GROUP BY role"
    ).fetchall()

    # Patient follow-up view: screening volume plus latest clinical context.
    utilisation = conn.execute(
        """
        WITH latest_screening AS (
            SELECT patient_id, prediction_stage, prediction_label, severity,
                   clinical_action, confidence, created_at,
                   ROW_NUMBER() OVER (PARTITION BY patient_id ORDER BY created_at DESC, id DESC) AS row_num
            FROM screenings
        )
        SELECT p.patient_id, p.name, COUNT(s.id) as screening_count,
               latest.prediction_stage AS latest_stage,
               latest.prediction_label AS latest_label,
               latest.severity AS latest_severity,
               latest.clinical_action AS latest_action,
               latest.confidence AS latest_confidence,
               latest.created_at AS latest_screening_at
        FROM patients p
        LEFT JOIN screenings s ON p.id = s.patient_id
        LEFT JOIN latest_screening latest ON p.id = latest.patient_id AND latest.row_num = 1
        GROUP BY p.id
        ORDER BY screening_count DESC, p.patient_id
        """
    ).fetchall()

    # Confidence distribution
    conf_bands = []
    for label, low, high in [("0-50%", 0, 50), ("50-70%", 50, 70), ("70-90%", 70, 90), ("90-100%", 90, 101)]:
        count = conn.execute(
            "SELECT COUNT(*) as n FROM screenings WHERE confidence >= ? AND confidence < ?",
            (low, high),
        ).fetchone()["n"]
        conf_bands.append({"band": label, "count": count})

    # Clinical action distribution
    action_dist = conn.execute(
        """
        SELECT clinical_action, COUNT(*) as count
        FROM screenings
        WHERE clinical_action IS NOT NULL
        GROUP BY clinical_action
        """
    ).fetchall()

    # Confidence over time (last 14 days)
    confidence_over_time = conn.execute(
        """
        SELECT date(created_at) as day,
               ROUND(AVG(confidence), 1) as avg_confidence,
               COUNT(*) as count
        FROM screenings
        WHERE created_at >= datetime('now', 'localtime', '-14 days')
        GROUP BY date(created_at)
        ORDER BY day
        """
    ).fetchall()

    total_actioned = sum(r["count"] for r in action_dist)
    accepted_count = next((r["count"] for r in action_dist if r["clinical_action"] == "accepted"), 0)
    acceptance_rate = round((accepted_count / total_actioned) * 100, 1) if total_actioned > 0 else 0
    pending_review = conn.execute(
        "SELECT COUNT(*) as n FROM screenings WHERE clinical_action IS NULL"
    ).fetchone()["n"]

    conn.close()

    return {
        "processing_time": {
            "min": round(time_stats["min_time"], 1) if time_stats["min_time"] else 0,
            "max": round(time_stats["max_time"], 1) if time_stats["max_time"] else 0,
            "avg": round(time_stats["avg_time"], 1) if time_stats["avg_time"] else 0,
            "total_tracked": time_stats["total_with_time"],
            "breakdown": timing_avg,
        },
        "confidence": {
            "min": round(conf_stats["min_conf"], 1) if conf_stats["min_conf"] else 0,
            "max": round(conf_stats["max_conf"], 1) if conf_stats["max_conf"] else 0,
            "avg": round(conf_stats["avg_conf"], 1) if conf_stats["avg_conf"] else 0,
            "low_confidence_count": conf_stats["low_confidence_count"],
        },
        "clinical_actions": {
            "distribution": [{"action": r["clinical_action"], "count": r["count"]} for r in action_dist],
            "acceptance_rate": acceptance_rate,
            "total_actioned": total_actioned,
            "pending_review": pending_review,
        },
        "confidence_distribution": conf_bands,
        "users": [dict(r) for r in user_counts],
        "patient_utilisation": [dict(r) for r in utilisation],
        "confidence_over_time": [dict(r) for r in confidence_over_time],
    }
