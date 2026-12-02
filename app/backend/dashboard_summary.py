"""Clinician workflow counts from session records, never grade-based referral counts."""
from datetime import datetime, timedelta, timezone
from session_store import transaction

NAIROBI = timezone(timedelta(hours=3), 'Africa/Nairobi')


def clinician_dashboard(actor, now=None):
    now = now or datetime.now(timezone.utc)
    today = now.astimezone(NAIROBI).date()
    start = datetime.combine(today, datetime.min.time(), NAIROBI).astimezone(timezone.utc)
    first_day = today - timedelta(days=6)
    with transaction() as conn:
        # One current outcome per uploaded image, including images awaiting an analysis.
        # Sessions without images are retained as a single row so work is not hidden.
        rows = [dict(row) for row in conn.execute('''
            SELECT s.session_id,s.patient_id,s.clinician_id,s.screening_date,s.status AS session_status,
                   p.patient_id AS patient_number,p.name AS patient_name,
                   i.image_id,i.eye_laterality AS eye,
                   a.assessment_id,a.revision_number AS revision,a.predicted_grade,a.status AS assessment_status,
                   a.requested_by,
                   EXISTS(SELECT 1 FROM clinical_actions c WHERE c.assessment_id=a.assessment_id) AS recorded
            FROM screening_sessions s JOIN patients p ON p.id=s.patient_id
            LEFT JOIN retinal_images i ON i.session_id=s.session_id
            LEFT JOIN assessments a ON a.image_id=i.image_id AND a.revision_number=(
                SELECT MAX(newer.revision_number) FROM assessments newer WHERE newer.image_id=i.image_id)
            ORDER BY s.screening_date DESC,s.session_id DESC,i.image_id DESC
        ''')]
        sessions = [dict(row) for row in conn.execute(
            'SELECT session_id,patient_id,screening_date FROM screening_sessions WHERE screening_date>=? ORDER BY session_id',
            ((start-timedelta(days=6)).strftime('%Y-%m-%d %H:%M:%S'),))]

    def local_day(value):
        return datetime.fromisoformat(value).replace(tzinfo=timezone.utc).astimezone(NAIROBI).date()

    today_rows = [row for row in rows if local_day(row['screening_date']) == today]
    today_sessions = [row for row in sessions if local_day(row['screening_date']) == today]
    for row in rows:
        row['recorded'] = bool(row['recorded'])
        row['review_status'] = ('Assessment recorded' if row['recorded'] else
                                'Unable to assess' if row['assessment_status'] == 'failed' else
                                'Not yet recorded' if row['assessment_status'] == 'completed' else
                                'Analysis not recorded' if row['image_id'] else 'Image not added')
    pending_own = [row for row in rows if row['requested_by'] == actor and row['session_status'] == 'open'
                   and row['assessment_status'] == 'completed' and not row['recorded']]
    pending_own.sort(key=lambda row: row['assessment_id'], reverse=True)
    days = [first_day + timedelta(days=index) for index in range(7)]
    return {
        'date': today.isoformat(), 'timezone': 'Africa/Nairobi',
        'counts': {
            'screenings_today': len(today_sessions),
            'patients_today': len({row['patient_id'] for row in today_sessions}),
            'awaiting_assessment': sum(row['assessment_status'] == 'completed' and not row['recorded'] for row in today_rows),
            'assessments_recorded': sum(row['recorded'] for row in today_rows),
            'assessments_failed': sum(row['assessment_status'] == 'failed' for row in today_rows),
        },
        'recent': rows[:20],
        'continue_screening': pending_own[0] if pending_own else None,
        'activity': [{'date': day.isoformat(), 'sessions': sum(local_day(row['screening_date']) == day for row in sessions)} for day in days],
        'grade_distribution': [{'grade':grade,'count':sum(row['assessment_status']=='completed' and row['predicted_grade']==grade for row in rows)} for grade in range(5)],
        'definitions': {
            'screenings_today': 'Screening sessions started today, using the Nairobi date.',
            'awaiting_assessment': 'Latest completed image results in today\'s sessions with no clinician entry.',
            'assessments_recorded': 'Latest image results in today\'s sessions with at least one clinician entry; repeated notes count once.',
            'assessments_failed': 'Latest failed model assessments in today\'s sessions. Rejected uploads are not counted.',
            'scope': 'Sessions can contain several eye images. Result counts are per image, not per patient. Failure and recorded counts can overlap.',
        },
    }
