from contextlib import closing
"""Real signed sessions + temporary synthetic SQLite; no production DB/model."""
import asyncio
import base64
from io import BytesIO
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch
from itsdangerous import TimestampSigner
from fastapi import FastAPI, Depends
from starlette.middleware.sessions import SessionMiddleware
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
import database
import session_store
from dashboard_summary import clinician_dashboard
from datetime import datetime, timezone
from routers import screening_sessions, auth, patients
from access_control import clinician
from assessment_engine import engine

PROVENANCE={'version_label':'synthetic-v1','model_name':'synthetic-no-inference','checkpoint_hash':'test-only',
            'preprocessing_version':'test-only','label_mapping_version':'0-4-test-only'}
RESULT={'prediction':{'stage':2},'confidence_scores':[{'stage':i,'score':20} for i in range(5)]}


async def request(app,path,method='GET',data=None,user=1,raw=None,content_type='application/json',secret='synthetic-session-secret'):
    body=raw if raw is not None else json.dumps(data).encode() if data is not None else b''
    path,_,query=path.partition('?')
    headers=[(b'content-type',content_type.encode())]
    if user is not None:
        value=base64.b64encode(json.dumps({'user_id':user}).encode())
        signed=TimestampSigner(secret).sign(value)
        headers.append((b'cookie',b'session='+signed))
    sent=False
    messages=[]
    async def receive():
        nonlocal sent
        if not sent:
            sent=True
            return {'type':'http.request','body':body,'more_body':False}
        await asyncio.Event().wait()
    async def send(message):
        messages.append(message)
    scope={'type':'http','asgi':{'version':'3.0','spec_version':'2.4'},'http_version':'1.1',
           'method':method,'scheme':'http','path':path,'raw_path':path.encode(),'query_string':query.encode(),
           'headers':headers,'server':('127.0.0.1',8000),'client':('127.0.0.1',1234),'root_path':''}
    await app(scope,receive,send)
    status=next(m['status'] for m in messages if m['type']=='http.response.start')
    content=b''.join(m.get('body',b'') for m in messages if m['type']=='http.response.body')
    try:
        data=json.loads(content)
    except (UnicodeDecodeError,json.JSONDecodeError):
        data=content
    return status,data


class ScreeningSessionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/'synthetic.db'
        self.dbpatch=patch.object(database,'DB_PATH',self.path)
        self.dbpatch.start()
        database.init_db()
        with closing(database.get_connection()) as conn, conn:
            for key,role,status in ((1,'clinician','active'),(2,'admin','active'),(3,'clinician','inactive'),(4,'clinician','active'),(5,'clinician','pending')):
                conn.execute('INSERT INTO users(id,username,password_hash,full_name,role,status) VALUES(?,?,?,?,?,?)',(key,'test'+str(key),'not-a-password','Synthetic',role,status))
            conn.execute("INSERT INTO patients(id,patient_id,name) VALUES(1,'SYN-001','Fictional patient')")
            conn.execute("INSERT INTO patients(id,patient_id,name) VALUES(2,'SYN-002','Other fictional patient')")
        self.backup=session_store.migrate(self.path)
        self.app=FastAPI()
        self.app.add_middleware(SessionMiddleware,secret_key='synthetic-session-secret')
        self.app.include_router(screening_sessions.router)
        self.app.include_router(auth.router)
        self.app.include_router(patients.router,dependencies=[Depends(clinician)])
        self.app.dependency_overrides[engine]=lambda:(lambda contents:RESULT,PROVENANCE)

    def tearDown(self):
        self.dbpatch.stop()
        self.temp.cleanup()

    def call(self,*args,**kwargs):
        return asyncio.run(request(self.app,*args,**kwargs))

    def start(self,patient=1):
        status,body=self.call(f'/api/patients/{patient}/screening-sessions','POST')
        self.assertEqual(status,201)
        return body['session_id']

    def upload(self,sid,eye='OS',contents=None):
        if contents is None:
            output=BytesIO()
            Image.new('RGB',(32,32),'red').save(output,format='PNG')
            contents=output.getvalue()
        boundary='test-boundary'
        raw=(f'--{boundary}\r\nContent-Disposition: form-data; name="eye"\r\n\r\n{eye}\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="synthetic.png"\r\nContent-Type: image/png\r\n\r\n'.encode()+contents+f'\r\n--{boundary}--\r\n'.encode())
        return self.call(f'/api/screening-sessions/{sid}/images','POST',raw=raw,content_type=f'multipart/form-data; boundary={boundary}')

    def fixture(self):
        sid=self.start()
        status,image=self.upload(sid)
        self.assertEqual(status,201)
        iid=image['image_id']
        status,assessment=self.call(f'/api/screening-sessions/{sid}/images/{iid}/assessments','POST',{'expected_revision':0})
        self.assertEqual(status,201)
        return sid,iid,assessment['assessment_id']

    def test_anonymous_admin_inactive_and_pending_denied(self):
        for user,expected in ((None,401),(2,403),(3,401),(5,401),(999,401)):
            with self.subTest(user=user):
                status,_=self.call('/api/patients/1/screening-sessions','POST',user=user)
                self.assertEqual(status,expected)
        self.assertEqual(self.call('/api/patients/1/screening-sessions','POST',secret='forged')[0],401)

    def test_other_active_clinician_can_read_shared_service_history(self):
        sid,iid,aid=self.fixture()
        status,data=self.call(f'/api/screening-sessions/{sid}',user=4)
        self.assertEqual(status,200)
        self.assertEqual(data['clinician_id'],1)
        self.assertEqual(data['assessments'][0]['requested_by'],1)

    def test_complete_flow_action_attribution_and_history(self):
        sid,iid,aid=self.fixture()
        url=f'/api/screening-sessions/{sid}/assessments/{aid}'
        status,result=self.call(url+'?eye=OS&expected_revision=1')
        self.assertEqual(status,200)
        self.assertEqual(result['result']['prediction']['stage'],2)
        self.assertEqual(result['checkpoint_hash'],'test-only')
        for notes in ('Initial synthetic note','Additional synthetic note'):
            status,action=self.call(url+'/clinical-actions','POST',{'expected_revision':1,'eye':'OS','clinical_assessment':'Synthetic assessment','notes':notes,'next_steps':'Synthetic plan'},user=4)
            self.assertEqual(status,201)
            self.assertEqual(action['clinician_id'],4)
        data=self.call(f'/api/screening-sessions/{sid}')[1]
        self.assertEqual(len(data['clinical_actions']),2)

    def test_wrong_session_eye_and_stale_revision_rejected(self):
        sid,iid,aid=self.fixture()
        other=self.start(2)
        base=f'/api/screening-sessions/{sid}/assessments/{aid}'
        self.assertEqual(self.call(base+'?eye=OD&expected_revision=1')[0],409)
        self.assertEqual(self.call(base+'/clinical-actions','POST',{'expected_revision':1,'eye':'OD','clinical_assessment':'wrong eye'})[0],409)
        self.assertEqual(self.call(f'/api/screening-sessions/{other}/assessments/{aid}?eye=OS&expected_revision=1')[0],404)
        self.assertEqual(self.call(f'/api/screening-sessions/{other}/images/{iid}/assessments','POST',{'expected_revision':0})[0],404)
        self.assertEqual(self.call(f'/api/screening-sessions/{sid}/images/{iid}/assessments','POST',{'expected_revision':0})[0],409)
        self.assertEqual(self.call(f'/api/screening-sessions/{sid}/images/{iid}/assessments','POST',{'expected_revision':1})[0],201)
        self.assertEqual(self.call(base+'?eye=OS&expected_revision=1')[0],409)
        self.assertEqual(self.call(base+'/clinical-actions','POST',{'expected_revision':1,'eye':'OS','clinical_assessment':'old'})[0],409)

    def test_client_cannot_supply_grade_actor_or_model(self):
        sid=self.start()
        iid=self.upload(sid)[1]['image_id']
        for field in ('predicted_grade','requested_by','model_version_id'):
            self.assertEqual(self.call(f'/api/screening-sessions/{sid}/images/{iid}/assessments','POST',{'expected_revision':0,field:4})[0],422)

    def test_dashboard_empty_and_role_boundaries(self):
        status,data=self.call('/api/clinician/dashboard')
        self.assertEqual(status,200)
        self.assertEqual(data['counts'],{'screenings_today':0,'patients_today':0,'awaiting_assessment':0,'assessments_recorded':0,'assessments_failed':0})
        self.assertEqual(data['recent'],[])
        self.assertIsNone(data['continue_screening'])
        for user,expected in ((None,401),(2,403),(3,401)):
            self.assertEqual(self.call('/api/clinician/dashboard',user=user)[0],expected)

    def test_dashboard_latest_results_and_repeated_notes_count_once(self):
        sid,iid,aid=self.fixture()
        with closing(database.get_connection()) as conn,conn:
            conn.execute("UPDATE screening_sessions SET screening_date='2026-10-31 08:00:00' WHERE session_id=?",(sid,))
        now=datetime(2026,10,31,10,tzinfo=timezone.utc)
        data=clinician_dashboard(1,now)
        self.assertEqual(data['counts']['awaiting_assessment'],1)
        self.assertEqual(data['continue_screening']['assessment_id'],aid)
        for note in ('first','second'):
            session_store.add_action(sid,aid,1,1,'OS','synthetic',note,'')
        self.assertEqual(clinician_dashboard(1,now)['counts']['assessments_recorded'],1)
        self.assertIsNone(clinician_dashboard(1,now)['continue_screening'])
        session_store.save_assessment(sid,iid,1,1,None,PROVENANCE,failure='analysis_failed')
        data=clinician_dashboard(1,now)
        self.assertEqual(data['counts']['assessments_recorded'],0)
        self.assertEqual(data['counts']['assessments_failed'],1)
        self.assertEqual(data['counts']['awaiting_assessment'],0)
        self.assertEqual(len(data['recent']),1)

    def test_dashboard_nairobi_date_boundary(self):
        first=self.start()
        second=self.start(2)
        with closing(database.get_connection()) as conn,conn:
            conn.execute("UPDATE screening_sessions SET screening_date='2026-10-31 20:59:59' WHERE session_id=?",(first,))
            conn.execute("UPDATE screening_sessions SET screening_date='2026-10-31 21:00:00' WHERE session_id=?",(second,))
        data=clinician_dashboard(1,datetime(2026,11,1,1,tzinfo=timezone.utc))
        self.assertEqual(data['date'],'2026-11-01')
        self.assertEqual(data['counts']['screenings_today'],1)
        self.assertEqual(data['counts']['patients_today'],1)
        self.assertEqual([day['sessions'] for day in data['activity']][-2:],[1,1])

    def test_dashboard_continue_is_own_open_work_but_recent_is_shared(self):
        sid,iid,aid=self.fixture()
        data=clinician_dashboard(4)
        self.assertIsNone(data['continue_screening'])
        self.assertEqual(data['recent'][0]['assessment_id'],aid)
        session_store.close_session(sid,1)
        self.assertIsNone(clinician_dashboard(1)['continue_screening'])

    def test_original_image_is_authorised_and_bound_to_session(self):
        sid,iid,aid=self.fixture()
        path=f'/api/screening-sessions/{sid}/images/{iid}'
        status,data=self.call(path)
        self.assertEqual(status,200)
        self.assertTrue(data.startswith(b'\x89PNG'))
        self.assertEqual(self.call(path,user=None)[0],401)
        self.assertEqual(self.call(path,user=2)[0],403)
        other=self.start(2)
        self.assertEqual(self.call(f'/api/screening-sessions/{other}/images/{iid}')[0],404)

    def test_failed_engine_records_no_grade(self):
        sid=self.start()
        iid=self.upload(sid)[1]['image_id']
        def fail(contents):
            raise RuntimeError('internal diagnostic details')
        self.app.dependency_overrides[engine]=lambda:(fail,PROVENANCE)
        status,data=self.call(f'/api/screening-sessions/{sid}/images/{iid}/assessments','POST',{'expected_revision':0})
        self.assertEqual(status,201)
        self.assertEqual(data['status'],'failed')
        self.assertIsNone(data['suggested_grade'])
        self.assertNotIn('internal',json.dumps(data))

    def test_closed_sessions_and_bad_uploads_cannot_be_written(self):
        sid=self.start()
        self.assertEqual(self.upload(sid,eye='Unknown')[0],422)
        self.assertEqual(self.upload(sid,contents=b'not an image')[0],422)
        self.assertEqual(self.call(f'/api/screening-sessions/{sid}/close','POST')[0],200)
        self.assertEqual(self.upload(sid)[0],409)

    def test_immutable_assessments_images_and_actions(self):
        sid,iid,aid=self.fixture()
        self.call(f'/api/screening-sessions/{sid}/assessments/{aid}/clinical-actions','POST',{'expected_revision':1,'eye':'OS','clinical_assessment':'synthetic'})
        for sql in ('UPDATE assessments SET predicted_grade=4','DELETE FROM assessments','DELETE FROM clinical_actions','UPDATE clinical_actions SET notes="changed"','DELETE FROM retinal_images','UPDATE model_versions SET checkpoint_hash="changed"'):
            with self.subTest(sql=sql),closing(database.get_connection()) as conn, conn:
                with self.assertRaises(sqlite3.IntegrityError):
                    conn.execute(sql)

    def test_migration_backs_up_and_preserves_legacy_tables(self):
        self.assertTrue(self.backup.is_file())
        with closing(sqlite3.connect(self.backup)) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM patients').fetchone()[0],2)
            self.assertIsNone(conn.execute("SELECT 1 FROM sqlite_master WHERE name='screening_sessions'").fetchone())
        self.assertIsNone(session_store.migrate(self.path))

    def test_registration_cannot_self_provision_admin_and_legacy_routes_guarded(self):
        self.assertEqual(self.call('/api/auth/register','POST',{'username':'new','password':'fake','full_name':'Synthetic','role':'admin'},user=None)[0],403)
        self.assertEqual(self.call('/api/admin/users',user=1)[0],403)
        self.assertEqual(self.call('/api/admin/users',user=None)[0],401)
        self.assertEqual(self.call('/api/patients',user=2)[0],403)
        self.assertEqual(self.call('/api/patients',user=None)[0],401)
        with closing(database.get_connection()) as conn, conn:
            conn.execute("UPDATE users SET status='inactive' WHERE id=1")
        self.assertEqual(self.call('/api/patients')[0],401)
