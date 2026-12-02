"""Single-service screening sessions; no automatic migration or legacy import."""
from contextlib import contextmanager, closing
from pathlib import Path
import hashlib
import json
import math
import sqlite3
from fastapi import HTTPException
import database


def migrate(path):
    """Explicit additive migration, with SQLite-consistent backup before changes."""
    path = Path(path).resolve()
    if not path.is_file():
        raise ValueError("Initialise the selected database before migration.")
    with closing(sqlite3.connect(path)) as conn:
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name='schema_migrations'").fetchone():
            if conn.execute("SELECT 1 FROM schema_migrations WHERE version=1").fetchone():
                return None
        backup = path.with_name(path.name + '.before-sessions.bak')
        if backup.exists():
            raise ValueError("Backup already exists; inspect it before migrating.")
        with closing(sqlite3.connect(backup)) as target:
            conn.backup(target)
        sql = (Path(__file__).parent / 'migrations' / '001_screening_sessions.sql').read_text(encoding='utf-8')
        conn.executescript('BEGIN IMMEDIATE;\n' + sql + '\nCOMMIT;')
    return backup


@contextmanager
def transaction():
    conn = database.get_connection()
    try:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='schema_migrations'").fetchone():
            raise HTTPException(503, "Screening-session schema has not been installed.")
        conn.execute('BEGIN IMMEDIATE')
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


def event(conn, actor, kind, obj, key):
    conn.execute('INSERT INTO audit_events(user_id,event_type,object_type,object_id) VALUES(?,?,?,?)', (actor,kind,obj,key))


def session(conn, sid, open_only=False):
    row = conn.execute('SELECT * FROM screening_sessions WHERE session_id=?', (sid,)).fetchone()
    if not row:
        raise HTTPException(404, "Screening session not found.")
    if open_only and row['status'] != 'open':
        raise HTTPException(409, "The screening session is closed.")
    return dict(row)


def start_session(patient_id, actor):
    with transaction() as conn:
        if not conn.execute('SELECT 1 FROM patients WHERE id=?',(patient_id,)).fetchone():
            raise HTTPException(404, "Patient not found.")
        sid = conn.execute('INSERT INTO screening_sessions(patient_id,clinician_id) VALUES(?,?)',(patient_id,actor)).lastrowid
        event(conn,actor,'session_started','screening_session',sid)
        return session(conn,sid)


def list_sessions(patient_id):
    with transaction() as conn:
        if not conn.execute('SELECT 1 FROM patients WHERE id=?',(patient_id,)).fetchone():
            raise HTTPException(404, "Patient not found.")
        return [dict(r) for r in conn.execute('SELECT * FROM screening_sessions WHERE patient_id=? ORDER BY session_id DESC',(patient_id,))]


def close_session(sid, actor):
    with transaction() as conn:
        session(conn,sid,True)
        conn.execute("UPDATE screening_sessions SET status='closed' WHERE session_id=?",(sid,))
        event(conn,actor,'session_closed','screening_session',sid)
        return session(conn,sid)


def add_image(sid, actor, eye, contents, media_type):
    with transaction() as conn:
        session(conn,sid,True)
        key = conn.execute('INSERT INTO retinal_images(session_id,eye_laterality,image_bytes,image_hash,media_type) VALUES(?,?,?,?,?)',
                           (sid,eye,contents,hashlib.sha256(contents).hexdigest(),media_type)).lastrowid
        event(conn,actor,'image_added','retinal_image',key)
        return {'image_id':key,'session_id':sid,'eye_laterality':eye,'quality_status':'not_evaluated'}


def image_for_assessment(sid, iid):
    with transaction() as conn:
        session(conn,sid,True)
        row=conn.execute('SELECT * FROM retinal_images WHERE image_id=? AND session_id=?',(iid,sid)).fetchone()
        if not row:
            raise HTTPException(404,'Image not found in this screening session.')
        return dict(row)


def image_content(sid, iid):
    with transaction() as conn:
        session(conn,sid)
        row=conn.execute('SELECT image_bytes,media_type FROM retinal_images WHERE image_id=? AND session_id=?',(iid,sid)).fetchone()
        if not row:
            raise HTTPException(404,'Image not found in this screening session.')
        return row['image_bytes'],row['media_type']


def save_assessment(sid, iid, actor, expected_revision, result, provenance, failure=None):
    """Called only with trusted engine output, never a client-supplied grade."""
    grade = None if failure else result['prediction']['stage']
    scores = None if failure else result['confidence_scores']
    if not failure:
        if type(grade) is not int or grade not in range(5) or not isinstance(scores,list) or len(scores)!=5:
            raise ValueError('Invalid engine grade or probabilities.')
        if {item['stage'] for item in scores} != set(range(5)):
            raise ValueError('Invalid engine grade mapping.')
        if any(type(item['score']) not in (float,int) or not math.isfinite(item['score']) or not 0<=item['score']<=100 for item in scores):
            raise ValueError('Invalid engine probabilities.')
    with transaction() as conn:
        session(conn,sid,True)
        if not conn.execute('SELECT 1 FROM retinal_images WHERE image_id=? AND session_id=?',(iid,sid)).fetchone():
            raise HTTPException(404,'Image not found in this screening session.')
        revision=conn.execute('SELECT COALESCE(MAX(revision_number),0) FROM assessments WHERE image_id=?',(iid,)).fetchone()[0]
        if revision!=expected_revision:
            raise HTTPException(409,'Assessment revision changed. Refresh before trying again.')
        values=tuple(provenance[k] for k in ('version_label','model_name','checkpoint_hash','preprocessing_version','label_mapping_version'))
        conn.execute('INSERT OR IGNORE INTO model_versions(version_label,model_name,checkpoint_hash,preprocessing_version,label_mapping_version) VALUES(?,?,?,?,?)',values)
        model=conn.execute('SELECT * FROM model_versions WHERE version_label=?',(values[0],)).fetchone()
        if tuple(model[k] for k in ('version_label','model_name','checkpoint_hash','preprocessing_version','label_mapping_version')) != values:
            raise ValueError('Model version conflicts with stored provenance.')
        key=conn.execute('INSERT INTO assessments(image_id,model_version_id,requested_by,revision_number,predicted_grade,probability_scores,status,failure_reason,result_payload) VALUES(?,?,?,?,?,?,?,?,?)',
            (iid,model['model_version_id'],actor,revision+1,grade,None if failure else json.dumps(scores),
             'failed' if failure else 'completed',failure,None if failure else json.dumps(result))).lastrowid
        event(conn,actor,'assessment_recorded','assessment',key)
        return {'assessment_id':key,'image_id':iid,'session_id':sid,'revision':revision+1,'status':'failed' if failure else 'completed','suggested_grade':grade}


def detail(sid):
    with transaction() as conn:
        output=session(conn,sid)
        output['images']=[dict(r) for r in conn.execute('SELECT image_id,eye_laterality,image_hash,quality_status,uploaded_at FROM retinal_images WHERE session_id=?',(sid,))]
        output['assessments']=[dict(r) for r in conn.execute('SELECT a.assessment_id,a.image_id,a.revision_number,a.predicted_grade,a.status,a.failure_reason,a.requested_by,a.assessed_at,m.version_label,m.checkpoint_hash FROM assessments a JOIN retinal_images i ON i.image_id=a.image_id JOIN model_versions m ON m.model_version_id=a.model_version_id WHERE i.session_id=? ORDER BY a.assessment_id',(sid,))]
        output['clinical_actions']=[dict(r) for r in conn.execute('SELECT c.* FROM clinical_actions c JOIN assessments a ON a.assessment_id=c.assessment_id JOIN retinal_images i ON i.image_id=a.image_id WHERE i.session_id=? ORDER BY c.action_id',(sid,))]
        return output


def add_action(sid, aid, actor, expected_revision, eye, clinical_assessment, notes, next_steps):
    with transaction() as conn:
        session(conn,sid,True)
        a=conn.execute('SELECT a.*,i.eye_laterality FROM assessments a JOIN retinal_images i ON i.image_id=a.image_id WHERE a.assessment_id=? AND i.session_id=?',(aid,sid)).fetchone()
        if not a:
            raise HTTPException(404,'Assessment not found in this screening session.')
        latest=conn.execute('SELECT MAX(revision_number) FROM assessments WHERE image_id=?',(a['image_id'],)).fetchone()[0]
        if a['eye_laterality']!=eye or a['revision_number']!=expected_revision or latest!=expected_revision:
            raise HTTPException(409,'Assessment revision changed. Review the current result first.')
        key=conn.execute('INSERT INTO clinical_actions(assessment_id,clinician_id,clinical_assessment,notes,next_steps) VALUES(?,?,?,?,?)',
            (aid,actor,clinical_assessment,notes,next_steps)).lastrowid
        event(conn,actor,'clinical_action_recorded','clinical_action',key)
        return dict(conn.execute('SELECT * FROM clinical_actions WHERE action_id=?',(key,)).fetchone())


def assessment_result(sid, aid, eye, expected_revision):
    with transaction() as conn:
        session(conn,sid)
        row=conn.execute('SELECT a.*,i.eye_laterality,m.version_label,m.checkpoint_hash FROM assessments a JOIN retinal_images i ON i.image_id=a.image_id JOIN model_versions m ON m.model_version_id=a.model_version_id WHERE a.assessment_id=? AND i.session_id=?',(aid,sid)).fetchone()
        if not row:
            raise HTTPException(404,'Assessment not found in this screening session.')
        latest=conn.execute('SELECT MAX(revision_number) FROM assessments WHERE image_id=?',(row['image_id'],)).fetchone()[0]
        if row['eye_laterality']!=eye or row['revision_number']!=expected_revision or latest!=expected_revision:
            raise HTTPException(409,'Eye or assessment revision changed. Refresh the current result.')
        return {'assessment_id':aid,'session_id':sid,'image_id':row['image_id'],'eye':eye,'revision':expected_revision,
                'status':row['status'],'model_version':row['version_label'],'checkpoint_hash':row['checkpoint_hash'],
                'result':json.loads(row['result_payload']) if row['result_payload'] else None,'failure_reason':row['failure_reason']}


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description='Explicit additive screening-session migration; backs up before changes.')
    parser.add_argument('--database',required=True)
    args=parser.parse_args()
    backup=migrate(args.database)
    print('Already applied.' if backup is None else f'Migration applied. Backup: {backup}')
