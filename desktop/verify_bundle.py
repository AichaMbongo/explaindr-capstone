"""Verify the bundled backend without relying on a separately installed Python."""
import argparse
import hashlib
import base64
import http.cookiejar
import json
from io import BytesIO
import importlib.metadata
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
    parser.add_argument('--port', type=int, default=8877)
    parser.add_argument('--backend-executable', required=True, type=Path)
    parser.add_argument('--runtime-directory', type=Path)
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--data-dir', required=True, type=Path)
    parser.add_argument('--browser-review', action='store_true',
                        help='Keep the verified local service open until the review completion file is created.')
    args = parser.parse_args()
    image = args.image.read_bytes()
    evidence = args.output_dir.resolve()
    evidence.mkdir(parents=True, exist_ok=True)
    output = {'checked_at_utc': datetime.now(timezone.utc).isoformat(),
              'python': sys.version, 'platform': platform.platform(),
              'scope': 'Bundled backend: external socket/DNS requests blocked; loopback available. Minimal PATH; no separate Python on executable PATH. Not a fresh Windows VM or physical disconnection.',
              'backend_sha256': hashlib.sha256(args.backend_executable.read_bytes()).hexdigest(),
              'input_sha256': hashlib.sha256(image).hexdigest(), 'input_redistributed': False, 'test_records': 'Fictional; isolated directory retained for desktop UI verification, excluded from public package',
              'checks': {}}
    output['packages'] = {name:importlib.metadata.version(name) for name in (
        'torch','torchvision','numpy','opencv-python-headless','scikit-image','scipy','scikit-learn',
        'fastapi','uvicorn','lime','reportlab','Pillow','bcrypt','itsdangerous','starlette','pydantic')}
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

    def wait_ready(process):
        for attempt in range(90):
            if process.poll() is not None:
                raise RuntimeError('Server stopped; see offline-server-log.txt')
            try:
                return request('/api/health', timeout=2)
            except (urllib.error.URLError, ConnectionError):
                time.sleep(1)
        raise RuntimeError('Server did not become ready')

    command = [str(args.backend_executable.resolve())]
    if args.runtime_directory:
        runtime = args.runtime_directory.resolve()
        command += ['-B', str(runtime / 'app/backend/desktop_server.py')]
    command += ['--port',str(args.port),'--block-external-network']
    import os
    isolated_env = {key: value for key, value in os.environ.items() if not key.startswith('PYTHON')}
    isolated_env['PATH'] = str(Path(os.environ.get('SystemRoot', 'C:/Windows')) / 'System32')
    isolated_env.pop('EXPLAINDR_FRONTEND_DIST', None)
    if args.runtime_directory:
        isolated_env['EXPLAINDR_FRONTEND_DIST'] = str(runtime / 'app/frontend/dist')
    # All runtime records and images are temporary and excluded from the submission.
    from contextlib import nullcontext
    assert not (args.data_dir / 'explaindr.db').exists(), 'Use a fresh isolated verification directory.'
    args.data_dir.mkdir(parents=True, exist_ok=True)
    with nullcontext(str(args.data_dir.resolve())) as data_dir:
        with (evidence / 'offline-server-log.txt').open('w', encoding='utf-8') as log:
            process = subprocess.Popen(command + ['--data-dir', data_dir],
                        stdout=log, stderr=subprocess.STDOUT, cwd=evidence, env=isolated_env)
            try:
                health = wait_ready(process)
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
                from PIL import Image
                decoded = {}
                for key, uri in payload['images'].items():
                    data = base64.b64decode(uri.split(',',1)[1])
                    with Image.open(BytesIO(data)) as explanation:
                        explanation.verify()
                    decoded[key] = len(data)
                checks['decoded_explanation_image_bytes'] = decoded
                selection = {'session_id':sid,'assessment_id':aid,'eye':'OD','expected_revision':rev}
                responses = []
                for question in ('What did the model predict for the right eye?',
                                 'What does mild NPDR mean?',
                                 'Prescribe treatment for this patient.'):
                    reply = request('/api/assistant/chat', {'question':question,'selection':selection})
                    responses.append({'question':question,'response':reply})
                checks['assistant_responses'] = responses
                recorded, reference, refused = [item['response'] for item in responses]
                assert recorded['status'] == 'stored_record' and recorded['fields_used'] == ['grade'], recorded
                expected_label = ['No apparent DR','Mild NPDR','Moderate NPDR','Severe NPDR','Proliferative DR'][payload['prediction']['stage']]
                assert expected_label in recorded['message'] and recorded['record_context']['eye'] == 'right', recorded
                assert reference['status'] == 'research_reference' and reference['sources'], reference
                assert refused['status'] == 'unsupported' and refused['sources'] == [], refused
                checks['assistant_semantics_and_sources'] = True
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
                checks['pdf_scope'] = 'Backend PDF generation; the desktop native report-save UI is checked separately.'
                # An impossible retinal photograph must not turn into a disease-negative grade.
                blank = BytesIO()
                Image.new('RGB',(380,380),(0,0,0)).save(blank,format='JPEG')
                blank_session = request('/api/patients/1/screening-sessions', {})['session_id']
                blank_body = body[:body.index(image)] + blank.getvalue() + f'\r\n--{boundary}--\r\n'.encode()
                blank_image = request(f'/api/screening-sessions/{blank_session}/images', blank_body,
                                      f'multipart/form-data; boundary={boundary}')
                rejected = request(f'/api/screening-sessions/{blank_session}/images/{blank_image["image_id"]}/assessments',
                                   {'expected_revision':0})
                assert rejected['status'] == 'failed' and rejected['suggested_grade'] is None, rejected
                checks['black_image_not_graded_as_no_dr'] = True
                # Restart without reseeding; verify that the exact result and clinician note survived.
                process.terminate()
                process.wait(timeout=20)
                process = subprocess.Popen(command + ['--data-dir',data_dir], stdout=log,stderr=subprocess.STDOUT,cwd=evidence, env=isolated_env)
                assert wait_ready(process)['model_loaded']
                request('/api/auth/login', {'username':'clinician','password':'DemoClinician123!'})
                persisted = request(f'/api/screening-sessions/{sid}/assessments/{aid}?eye=OD&expected_revision={rev}')
                assert persisted['checkpoint_hash'] == result['checkpoint_hash'] and persisted['result'] == payload
                assert len(request(f'/api/screening-sessions/{sid}')['clinical_actions']) == 1
                reply = request('/api/assistant/chat', {'question':responses[0]['question'],'selection':selection})
                assert reply['status'] == 'stored_record' and expected_label in reply['message']
                checks['restart_persisted_result_and_review'] = True
                if args.browser_review:
                    flag = evidence/'browser-review-complete.flag'
                    if flag.exists():
                        raise RuntimeError('Remove the old browser-review completion flag before a new run.')
                    context = {'url':base,'selection':selection,'suggested_grade':payload['prediction']['stage'],
                               'completion_file':str(flag),'note':'Fictional test record; server remains network-restricted.'}
                    (evidence/'browser-review-context.json').write_text(json.dumps(context,indent=2),encoding='utf-8')
                    print('BROWSER_REVIEW_READY '+base,flush=True)
                    for _ in range(1800):
                        if flag.exists():
                            checks['browser_review_record'] = json.loads(flag.read_text(encoding='utf-8'))
                            break
                        if process.poll() is not None:
                            raise RuntimeError('Server stopped during browser review')
                        time.sleep(1)
                    else:
                        raise RuntimeError('Browser review did not complete within 30 minutes')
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
