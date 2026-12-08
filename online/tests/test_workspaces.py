from concurrent.futures import ThreadPoolExecutor
import hashlib
from io import BytesIO
from pathlib import Path
import sys
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from blob_store import Conflict
from server import create_app
from assessment_engine import engine
from fastapi.testclient import TestClient
from PIL import Image

SECRET = 'isolated-online-test-key-not-a-deployment-secret-12345678'


class MemoryStore:
    """Test double for durable storage; production has no memory-store fallback."""
    def __init__(self):
        self.items = {}
        self.lock = threading.Lock()
        self.fail_write = False
        self.barrier = None

    async def read(self, key):
        with self.lock:
            return self.items.get(key)

    async def write(self, key, contents, etag=None):
        if self.fail_write:
            raise RuntimeError('Synthetic storage outage')
        if etag and self.barrier:
            import anyio
            await anyio.to_thread.run_sync(self.barrier.wait)
        with self.lock:
            current = self.items.get(key)
            if (etag is None and current is not None) or (etag is not None and (current is None or current[1] != etag)):
                raise Conflict()
            digest = hashlib.sha256(contents).hexdigest()
            self.items[key] = (contents, digest)
            return digest


def fixture_engine():
    result = {'prediction': {'stage': 2, 'label': 'Moderate NPDR'},
              'confidence_scores': [{'stage': n, 'score': 60 if n == 2 else 10} for n in range(5)],
              'images': {}, 'metadata': {'model': 'Unit-test fixture'}}
    provenance = {'version_label': 'test-fixture-v1', 'model_name': 'Unit-test fixture',
                  'checkpoint_hash': 'a' * 64, 'preprocessing_version': 'fixture', 'label_mapping_version': 'fixture'}
    return lambda _: result, provenance


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore()
        self.app = create_app(self.store, SECRET, secure=False, load_model=False)
        self.app.dependency_overrides[engine] = fixture_engine
        self.client = TestClient(self.app)

    def enter(self, client=None):
        client = client or self.client
        response = client.post('/api/workspace', json={'fictional_only': True})
        self.assertIn(response.status_code, (200, 201), response.text)
        response = client.post('/api/auth/login', json={'username': 'clinician', 'password': 'DemoClinician123!'})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()['hosted_mode'])
        return client

    def patient(self, client, number, name):
        return client.post('/api/patients', json={'patient_id': number, 'name': name, 'age': 58, 'sex': 'Female'})

    def assessment(self):
        self.enter()
        sid = self.client.post('/api/patients/1/screening-sessions').json()['session_id']
        image = BytesIO(); Image.new('RGB', (64, 64), (170, 70, 25)).save(image, 'JPEG')
        response = self.client.post(f'/api/screening-sessions/{sid}/images', data={'eye': 'OD'}, files={'file': ('research.jpg', image.getvalue(), 'image/jpeg')})
        self.assertEqual(response.status_code, 201, response.text)
        iid = response.json()['image_id']
        response = self.client.post(f'/api/screening-sessions/{sid}/images/{iid}/assessments', json={'expected_revision': 0})
        self.assertEqual(response.status_code, 201, response.text)
        return sid, response.json()['assessment_id']

    def test_explicit_workspace_and_cookie_checks(self):
        self.assertEqual(self.client.get('/api/patients').status_code, 401)
        self.assertFalse(self.client.get('/api/workspace').json()['ready'])
        self.assertEqual(self.client.post('/api/workspace', json={}).status_code, 422)
        self.enter()
        self.assertTrue(self.client.get('/api/workspace').json()['ready'])
        self.client.cookies.clear()
        self.client.cookies.set('explaindr_workspace', 'tampered')
        self.assertEqual(self.client.get('/api/patients').status_code, 401)

    def test_visitors_have_separate_records(self):
        a = self.enter()
        b = self.enter(TestClient(self.app))
        self.assertEqual(self.patient(a, 'FICTION-A', 'Fictional visitor A').status_code, 200)
        self.assertNotIn('FICTION-A', [p['patient_id'] for p in b.get('/api/patients').json()])
        self.assertEqual(self.patient(b, 'FICTION-B', 'Fictional visitor B').status_code, 200)
        self.assertNotIn('FICTION-B', [p['patient_id'] for p in a.get('/api/patients').json()])

    def test_records_and_session_survive_new_application_instance(self):
        self.enter()
        self.patient(self.client, 'PERSIST', 'Fictional restart check')
        restarted = TestClient(create_app(self.store, SECRET, secure=False, load_model=False))
        restarted.cookies.update(self.client.cookies)
        self.assertEqual(restarted.get('/api/auth/session').status_code, 200)
        self.assertIn('PERSIST', [p['patient_id'] for p in restarted.get('/api/patients').json()])

    def test_failed_storage_never_acknowledges_a_save(self):
        self.enter()
        self.store.fail_write = True
        self.assertEqual(self.patient(self.client, 'NOT-SAVED', 'Fictional rejected save').status_code, 503)
        self.store.fail_write = False
        self.assertNotIn('NOT-SAVED', [p['patient_id'] for p in self.client.get('/api/patients').json()])

    def test_concurrent_writes_do_not_lose_an_acknowledged_update(self):
        self.enter()
        a, b = TestClient(self.app), TestClient(self.app)
        a.cookies.update(self.client.cookies); b.cookies.update(self.client.cookies)
        self.store.barrier = threading.Barrier(2, timeout=15)
        with ThreadPoolExecutor(2) as executor:
            futures = [executor.submit(self.patient, c, f'RACE-{n}', f'Fictional race {n}') for n, c in enumerate((a, b))]
            responses = [future.result(timeout=30) for future in futures]
        self.store.barrier = None
        self.assertEqual(sorted(r.status_code for r in responses), [200, 409])
        self.assertEqual(len([p for p in self.client.get('/api/patients').json() if p['patient_id'].startswith('RACE-')]), 1)

    def test_cross_site_mutation_rejected(self):
        self.enter()
        response = self.client.post('/api/auth/logout', headers={'Origin': 'https://unrelated.example'})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.get('/api/auth/session').status_code, 200)

    def test_report_reads_authorised_stored_result_and_review(self):
        sid, aid = self.assessment()
        response = self.client.post(f'/api/screening-sessions/{sid}/assessments/{aid}/clinical-actions', json={
            'expected_revision': 1, 'eye': 'OD', 'clinical_assessment': 'Fictional review only', 'notes': 'No patient-care decision', 'next_steps': 'Research review'})
        self.assertEqual(response.status_code, 201, response.text)
        response = self.client.get(f'/api/screening-sessions/{sid}/assessments/{aid}/report?eye=OD&expected_revision=1')
        self.assertEqual(response.status_code, 200, response.text[:100])
        self.assertTrue(response.content.startswith(b'%PDF-'))
        self.assertIn('attachment', response.headers['content-disposition'])
        self.assertEqual(self.client.get(f'/api/screening-sessions/{sid}/assessments/{aid}/report?eye=OS&expected_revision=1').status_code, 409)
        outsider = self.enter(TestClient(self.app))
        self.assertEqual(outsider.get(f'/api/screening-sessions/{sid}/assessments/{aid}/report?eye=OD&expected_revision=1').status_code, 404)

    def test_assistant_provenance_followup_survives_worker_restart(self):
        sid, aid = self.assessment()
        selection = {'session_id': sid, 'assessment_id': aid, 'eye': 'OD', 'expected_revision': 1}
        response = self.client.post('/api/assistant/chat', json={'selection': selection, 'question': 'What did the model predict for the right eye?'})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()['status'], 'stored_record')
        restarted = TestClient(create_app(self.store, SECRET, secure=False, load_model=False))
        restarted.cookies.update(self.client.cookies)
        response = restarted.post('/api/assistant/chat', json={'selection': selection, 'question': 'Which information from the screening result did you use to formulate your answer?'})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertIn(response.json()['status'], ('stored_record', 'record_provenance'))
        self.assertIn('grade', response.json().get('message', '').lower())

    def test_online_assistant_does_not_claim_the_hosted_app_works_offline(self):
        sid, aid = self.assessment()
        selection = {'session_id': sid, 'assessment_id': aid, 'eye': 'OD', 'expected_revision': 1}
        response = self.client.post('/api/assistant/chat', json={'selection': selection, 'question': 'Can this system work without internet?'})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertIn('needs an internet connection', response.json()['message'])
        self.assertEqual(response.json()['deployment_context'], 'online research workspace')

    def test_oversized_body_is_rejected_without_a_save(self):
        self.enter()
        response = self.client.post('/api/patients', content=b'x' * 65537, headers={'Content-Type': 'application/json'})
        self.assertEqual(response.status_code, 413)
        self.assertEqual(len(self.client.get('/api/patients').json()), 1)


if __name__ == '__main__':
    unittest.main()
