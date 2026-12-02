"""Exercise the assembled local service; supply your own permitted retinal image."""
import argparse
import hashlib
import http.cookiejar
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', required=True, type=Path)
    parser.add_argument('--port', type=int, default=8876)
    args = parser.parse_args()
    image = args.image.read_bytes()
    evidence = ROOT / 'evidence'
    evidence.mkdir(exist_ok=True)
    output = {'checked_at_utc': datetime.now(timezone.utc).isoformat(),
              'python': sys.version, 'platform': platform.platform(),
              'scope': 'Application-process external socket connections blocked; loopback HTTP allowed. Not a physical network-disconnection test.',
              'input_sha256': hashlib.sha256(image).hexdigest(), 'input_redistributed': False,
              'checks': {}}
    checks = output['checks']
    base = f'http://127.0.0.1:{args.port}'
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),
              urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def request(path, data=None, content_type='application/json', timeout=240):
        if isinstance(data, dict):
            data = json.dumps(data).encode()
        req = urllib.request.Request(base + path, data=data,
                                    headers={'Content-Type': content_type})
        with opener.open(req, timeout=timeout) as response:
            raw = response.read()
            if 'application/json' in response.headers.get('Content-Type', ''):
                return json.loads(raw)
            return raw

    # All runtime records and images are temporary and excluded from the submission.
    with tempfile.TemporaryDirectory(prefix='explaindr-verification-') as data_dir:
        with (evidence / 'offline-server-log.txt').open('w', encoding='utf-8') as log:
            process = subprocess.Popen([sys.executable, '-B', str(ROOT / 'scripts/start_demo.py'),
                        '--port', str(args.port), '--data-dir', data_dir, '--block-external-network'],
                        stdout=log, stderr=subprocess.STDOUT, cwd=ROOT)
            try:
                for attempt in range(90):
                    if process.poll() is not None:
                        raise RuntimeError('Server stopped; see offline-server-log.txt')
                    try:
                        health = request('/api/health', timeout=2)
                        break
                    except (urllib.error.URLError, ConnectionError):
                        time.sleep(1)
                else:
                    raise RuntimeError('Server did not become ready')
                assert health['model_loaded'], health
                checks['model_loaded'] = health
                html = request('/').decode()
                assets = re.findall(r'(?:src|href)="(/assets/[^"]+)"', html)
                assert assets
                for asset in assets:
                    assert request(asset)
                checks['frontend_local_assets'] = len(assets)
                user = request('/api/auth/login', {'username':'clinician', 'password':'DemoClinician123!'})
                assert user['role'] == 'clinician'
                checks['signed_in_clinician'] = True
                session = request('/api/patients/1/screening-sessions', {})
                sid = session['session_id']
                boundary = 'ExplainDRVerificationBoundary'
                body = (f'--{boundary}\r\nContent-Disposition: form-data; name="eye"\r\n\r\nOD\r\n'
                        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="research-example.jpg"\r\n'
                        'Content-Type: image/jpeg\r\n\r\n').encode() + image + f'\r\n--{boundary}--\r\n'.encode()
                uploaded = request(f'/api/screening-sessions/{sid}/images', body,
                                   f'multipart/form-data; boundary={boundary}')
                start = time.monotonic()
                assessed = request(f'/api/screening-sessions/{sid}/images/{uploaded["image_id"]}/assessments',
                                   {'expected_revision':0})
                output['assessment_wall_seconds'] = round(time.monotonic() - start, 3)
                assert assessed['status'] == 'completed', assessed
                aid, rev = assessed['assessment_id'], assessed['revision']
                result = request(f'/api/screening-sessions/{sid}/assessments/{aid}?eye=OD&expected_revision={rev}')
                payload = result['result']
                checks['stored_assessment'] = {k:v for k,v in result.items() if k != 'result'}
                checks['suggested_grade'] = payload['prediction']['stage']
                output['timing'] = payload.get('timing', payload.get('metadata', {}).get('timing'))
                checks['explanation_image_keys'] = list(payload['images'])
                assert payload['images'].get('heatmap_overlay') and payload['images'].get('lime_overlay')
                selection = {'session_id':sid,'assessment_id':aid,'eye':'OD','expected_revision':rev}
                responses = []
                for question in ('What did the model predict for the right eye?',
                                 'What does mild NPDR mean?',
                                 'Prescribe treatment for this patient.'):
                    reply = request('/api/assistant/chat', {'question':question,'selection':selection})
                    responses.append({'question':question,'response':reply})
                checks['assistant_responses'] = responses
                action = request(f'/api/screening-sessions/{sid}/assessments/{aid}/clinical-actions',
                    {'expected_revision':rev,'eye':'OD','clinical_assessment':'Fictional research test only',
                     'notes':'No patient care decision.', 'next_steps':'Research review only'})
                checks['saved_fictional_review'] = bool(action.get('action_id'))
                detail = request(f'/api/screening-sessions/{sid}')
                assert len(detail['clinical_actions']) == 1
                checks['history_roundtrip'] = True
                # Exercise the existing PDF service, without retaining the retinal image/report.
                pdf = request('/api/report/generate', {**payload,'filename':'research-example',
                              'patient':{'patient_id':'DEMO-001','name':'Fictional Research Example'},'eye':'OD'})
                assert pdf.startswith(b'%PDF-')
                checks['pdf_service_bytes'] = len(pdf)
                output['passed'] = True
            except Exception as exc:
                output['passed'] = False
                output['error'] = f'{type(exc).__name__}: {exc}'
                raise
            finally:
                process.terminate()
                process.wait(timeout=20)
                (evidence / 'offline-verification.json').write_text(json.dumps(output, indent=2), encoding='utf-8')
    print(json.dumps({'passed':output['passed'],'wall_seconds':output['assessment_wall_seconds'],
                      'checks':list(checks)}, indent=2))


if __name__ == '__main__':
    main()
