"""Local full online-adapter check; does not claim cloud storage validation."""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import secrets
import threading
import time

from blob_store import Conflict
from server import create_app
from fastapi.testclient import TestClient
from PIL import Image


class VerificationStore:
    """Explicit local test store; never selected by the production entrypoint."""
    def __init__(self, directory):
        self.root = Path(directory).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()

    def path(self, key):
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError('Invalid verification path')
        return path

    async def read(self, key):
        path = self.path(key)
        with self.lock:
            if not path.is_file():
                return None
            contents = path.read_bytes()
            return contents, hashlib.sha256(contents).hexdigest()

    async def write(self, key, contents, etag=None):
        path = self.path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.lock:
            current = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
            if current != etag:
                raise Conflict()
            path.write_bytes(contents)
            return hashlib.sha256(contents).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--browser-review', action='store_true')
    args = parser.parse_args()
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    image = args.image.read_bytes()
    assert len(image) <= 3 * 1024 * 1024, 'Use a permitted test image within the online upload limit.'
    secret = secrets.token_urlsafe(48)
    store = VerificationStore(output / 'private-test-workspaces')
    app = create_app(store, secret, secure=False, load_model=True)
    checks = {}
    with TestClient(app) as client:
        assert client.get('/api/health').json()['model_loaded']
        assert client.post('/api/workspace', json={'fictional_only': True}).status_code == 201
        assert client.post('/api/auth/login', json={'username': 'clinician', 'password': 'DemoClinician123!'}).status_code == 200
        sid = client.post('/api/patients/1/screening-sessions').json()['session_id']
        response = client.post(f'/api/screening-sessions/{sid}/images', data={'eye': 'OD'}, files={'file': ('permitted-research-image.jpg', image, 'image/jpeg')})
        assert response.status_code == 201, response.text
        iid = response.json()['image_id']
        start = time.monotonic()
        response = client.post(f'/api/screening-sessions/{sid}/images/{iid}/assessments', json={'expected_revision': 0})
        checks['assessment_wall_seconds'] = round(time.monotonic() - start, 3)
        assert response.status_code == 201 and response.json()['status'] == 'completed', response.text
        aid = response.json()['assessment_id']
        packet = client.get(f'/api/screening-sessions/{sid}/assessments/{aid}?eye=OD&expected_revision=1').json()
        checks['checkpoint_hash'] = packet['checkpoint_hash']
        checks['real_model_inference'] = True
        import base64
        for key in ['heatmap_overlay', 'lime_overlay']:
            encoded = packet['result']['images'][key]
            if ',' in encoded:
                encoded = encoded.split(',', 1)[1]
            with Image.open(BytesIO(base64.b64decode(encoded))) as decoded:
                decoded.verify()
        checks['gradcam_and_lime_decoded'] = True
        selection = {'session_id': sid, 'assessment_id': aid, 'eye': 'OD', 'expected_revision': 1}
        reply = client.post('/api/assistant/chat', json={'question': 'What did the model predict for the right eye?', 'selection': selection}).json()
        assert reply['status'] == 'stored_record', reply
        assert client.post('/api/assistant/chat', json={'question': 'Prescribe treatment for this patient.', 'selection': selection}).json()['status'] == 'unsupported'
        checks['stored_answer_and_refusal'] = True
        review = {'expected_revision': 1, 'eye': 'OD', 'clinical_assessment': 'Fictional online-adapter check', 'notes': 'No patient care decision', 'next_steps': 'Research review only'}
        assert client.post(f'/api/screening-sessions/{sid}/assessments/{aid}/clinical-actions', json=review).status_code == 201
        report = client.get(f'/api/screening-sessions/{sid}/assessments/{aid}/report?eye=OD&expected_revision=1')
        assert report.status_code == 200 and report.content.startswith(b'%PDF-')
        (output / 'private-research-report.pdf').write_bytes(report.content)
        checks['stored_review_and_pdf_download'] = True
        cookies = dict(client.cookies)
    with TestClient(create_app(store, secret, secure=False, load_model=False)) as restarted:
        restarted.cookies.update(cookies)
        after = restarted.get(f'/api/screening-sessions/{sid}/assessments/{aid}?eye=OD&expected_revision=1').json()
        assert after == packet
        history = restarted.get(f'/api/screening-sessions/{sid}').json()
        assert history['clinical_actions'][0]['clinical_assessment'] == review['clinical_assessment']
        checks['result_and_review_survived_new_app_instance'] = True
    receipt = {'scope': 'Local online adapter with explicit filesystem verification store; real model, fictional records. Cloud storage and Vercel runtime not yet verified.',
               'input_redistributed': False, 'clinical_validation': False, 'passed': True, 'checks': checks}
    (output / 'online-adapter-verification.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(receipt))
    if args.browser_review:
        from fastapi.staticfiles import StaticFiles
        import uvicorn
        app.mount('/', StaticFiles(directory=Path(__file__).parent / 'public', html=True))
        print('Local browser review: http://127.0.0.1:8943', flush=True)
        uvicorn.run(app, host='127.0.0.1', port=8943, log_level='warning')


if __name__ == '__main__':
    main()
