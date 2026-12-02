"""Populate an empty ExplainDR database with non-clinical demonstration data."""

from datetime import datetime, timedelta
import random

from database import create_user, get_connection, init_db


DEMO_USERS = [
    ("admin", "DemoAdmin123!", "Demo Administrator", "admin"),
    ("clinician", "DemoClinician123!", "Demo Clinician", "clinician"),
]

PATIENTS = [
    ("P-00001", "Mary Wanjiku", 56, "Female"),
    ("P-00002", "Peter Otieno", 63, "Male"),
    ("P-00003", "Grace Njeri", 49, "Female"),
    ("P-00004", "James Mwangi", 67, "Male"),
    ("P-00005", "Agnes Akinyi", 58, "Female"),
    ("P-00006", "Samuel Kiprono", 71, "Male"),
    ("P-00007", "Faith Wambui", 45, "Female"),
    ("P-00008", "David Mutua", 61, "Male"),
    ("P-00009", "Esther Chebet", 53, "Female"),
    ("P-00010", "Josephine Wairimu", 69, "Female"),
]

STAGES = [
    (0, "No DR", "normal", "No signs of diabetic retinopathy detected."),
    (1, "Mild NPDR", "mild", "Mild diabetic retinopathy changes detected."),
    (2, "Moderate NPDR", "moderate", "Moderate retinopathy changes require specialist referral."),
    (3, "Severe NPDR", "severe", "Severe retinopathy changes require urgent referral."),
    (4, "Proliferative DR", "proliferative", "Proliferative retinopathy requires immediate referral."),
]


def main():
    init_db()
    conn = get_connection()
    try:
        has_data = conn.execute("SELECT EXISTS(SELECT 1 FROM users UNION SELECT 1 FROM patients UNION SELECT 1 FROM screenings)").fetchone()[0]
        if has_data:
            raise SystemExit("Database already contains data; demo data was not added.")
    finally:
        conn.close()

    for username, password, full_name, role in DEMO_USERS:
        create_user(username, password, full_name, role, "active")

    conn = get_connection()
    try:
        patient_ids = []
        for patient_id, name, age, sex in PATIENTS:
            cursor = conn.execute("INSERT INTO patients (patient_id, name, age, sex) VALUES (?, ?, ?, ?)", (patient_id, name, age, sex))
            patient_ids.append(cursor.lastrowid)

        random.seed(42)
        now = datetime.now()
        for index, patient_db_id in enumerate(patient_ids):
            screening_total = 1 + (index % 4)
            for visit in range(screening_total):
                stage, label, severity, description = STAGES[(index + visit) % len(STAGES)]
                confidence = round(random.uniform(52, 96), 1)
                clinical_action = None if visit == screening_total - 1 and stage >= 2 else ("accepted" if stage < 2 else "refer_anyway")
                created_at = (now - timedelta(days=(index * 2) + (visit * 5))).strftime("%Y-%m-%d %H:%M:%S")
                scores = [round(random.uniform(1, 15), 1) for _ in range(5)]
                scores[stage] = confidence
                conn.execute(
                    """INSERT INTO screenings (patient_id, filename, eye, prediction_stage, prediction_label,
                       severity, description, confidence, confidence_scores, image_quality, model, device,
                       processing_time, clinical_action, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (patient_db_id, f"demo_fundus_{index + 1}_{visit + 1}.jpg", "OD" if visit % 2 == 0 else "OS",
                     stage, label, severity, description, confidence, str(scores), "Acceptable",
                     "EfficientNet-B0", "CPU", round(random.uniform(8, 22), 1), clinical_action, created_at),
                )
        conn.commit()
    finally:
        conn.close()

    print("Demo data created: 2 users, 10 patients, and sample screening history.")


if __name__ == "__main__":
    main()
