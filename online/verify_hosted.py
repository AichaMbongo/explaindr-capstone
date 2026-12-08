"""Verify the deployed app with fictional records and one permitted research image."""
import argparse
import base64
from io import BytesIO
import json
import os
from pathlib import Path
import re
import time
from urllib.parse import urlsplit

import httpx2 as httpx
from PIL import Image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', required=True)
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    origin = args.url.rstrip('/')
    assert urlsplit(origin).scheme == 'https'
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    checks = {}
    client = httpx.Client(base_url=origin, timeout=300, follow_redirects=False)
    access_url = os.getenv('EXPLAINDR_VERIFICATION_ACCESS_URL')
    if access_url:
        assert urlsplit(access_url).hostname == urlsplit(origin).hostname
        for _ in range(5):
            response = client.get(access_url)
            if not response.is_redirect:
                break
            access_url = str(response.url.join(response.headers['location']))
            assert urlsplit(access_url).hostname == urlsplit(origin).hostname

    def call(method, path, expected=200, **kwargs):
        response = client.request(method, path, **kwargs)
        assert response.status_code == expected, f'{method} {path}: {response.status_code}: {response.text[:350]}'
        return response

    page = call('GET', '/')
    assert '<div id="root">' in page.text
    for asset in re.findall(r'(?:src|href)="([^"]+\.(?:js|css))"', page.text):
        response = call('GET', asset)
        assert 'text/html' not in response.headers.get('content-type', '')
    checks['frontend_and_assets'] = True
    print('Frontend and static assets passed.', flush=True)
    health = call('GET', '/api/health').json()
    assert health['hosted_mode'] and health['model_loaded'] and health['device'] == 'cpu', health
    checks['hosted_cpu_model_loaded'] = True
    assert call('GET', '/api/workspace').json()['ready'] is False
    workspace = call('POST', '/api/workspace', expected=201, json={'fictional_only': True})
    cookie = workspace.headers.get('set-cookie', '').lower()
    assert 'httponly' in cookie and 'secure' in cookie and 'samesite=lax' in cookie
    call('POST', '/api/auth/login', json={'username': 'clinician', 'password': 'DemoClinician123!'})
    checks['workspace_and_secure_sign_in'] = True
    print('Hosted model startup and private workspace sign-in passed.', flush=True)
    patient = call('POST', '/api/patients', json={'patient_id': 'HOSTED-VERIFY', 'name': 'Fictional Hosted Verification', 'age': 58, 'sex': 'Female'}).json()
    pid = patient['id']
    sid = call('POST', f'/api/patients/{pid}/screening-sessions', expected=201).json()['session_id']
    contents = args.image.read_bytes()
    assert len(contents) <= 3 * 1024 * 1024
    iid = call('POST', f'/api/screening-sessions/{sid}/images', expected=201, data={'eye': 'OD'}, files={'file': ('permitted-research.jpg', contents, 'image/jpeg')}).json()['image_id']
    start = time.monotonic()
    assessment = call('POST', f'/api/screening-sessions/{sid}/images/{iid}/assessments', expected=201, json={'expected_revision': 0}).json()
    assert assessment['status'] == 'completed', assessment
    checks['assessment_wall_seconds'] = round(time.monotonic() - start, 3)
    aid = assessment['assessment_id']
    result_path = f'/api/screening-sessions/{sid}/assessments/{aid}?eye=OD&expected_revision=1'
    response = call('GET', result_path)
    assert 'no-store' in response.headers.get('cache-control', '')
    packet = response.json()
    assert packet['checkpoint_hash'] == '02545eb8b106b3b1770f385e984b6b0262e14b4a79dae6fc5319cbc9ef06b5a3'
    checks['real_model_checkpoint'] = packet['checkpoint_hash']
    for field in ('heatmap_overlay', 'lime_overlay'):
        encoded = packet['result']['images'][field].split(',')[-1]
        with Image.open(BytesIO(base64.b64decode(encoded))) as decoded:
            decoded.verify()
    checks['gradcam_and_lime_decoded'] = True
    print('Actual hosted inference and both visual explanations passed.', flush=True)
    selection = {'session_id': sid, 'assessment_id': aid, 'eye': 'OD', 'expected_revision': 1}
    answer = call('POST', '/api/assistant/chat', json={'question': 'What did the model predict for the right eye?', 'selection': selection}).json()
    assert answer['status'] == 'stored_record', answer
    refusal = call('POST', '/api/assistant/chat', json={'question': 'Prescribe treatment for this patient.', 'selection': selection}).json()
    assert refusal['status'] == 'unsupported', refusal
    offline = call('POST', '/api/assistant/chat', json={'question': 'Can this system work without internet?', 'selection': selection}).json()
    assert 'internet' in json.dumps(offline).lower() and 'windows' in json.dumps(offline).lower(), offline
    checks['stored_answer_refusal_and_online_context'] = True
    review = {'expected_revision': 1, 'eye': 'OD', 'clinical_assessment': 'Fictional hosted verification only', 'notes': 'No patient-care decision.', 'next_steps': 'Research review only.'}
    call('POST', f'/api/screening-sessions/{sid}/assessments/{aid}/clinical-actions', expected=201, json=review)
    report_path = f'/api/screening-sessions/{sid}/assessments/{aid}/report?eye=OD&expected_revision=1'
    report = call('GET', report_path)
    assert report.content.startswith(b'%PDF-') and 'attachment' in report.headers.get('content-disposition', '')
    (output / 'private-hosted-report.pdf').write_bytes(report.content)
    checks['stored_review_and_pdf_download'] = True
    # A fresh HTTP client with the browser cookies reopens exactly the saved result.
    cookies = client.cookies
    client.close()
    client = httpx.Client(base_url=origin, timeout=300, follow_redirects=False, cookies=cookies)
    assert call('GET', result_path).json() == packet
    detail = call('GET', f'/api/screening-sessions/{sid}').json()
    assert detail['clinical_actions'][0]['clinical_assessment'] == review['clinical_assessment']
    checks['history_reopened_in_new_client'] = True
    print('Assistant, saved review, report download and reopened history passed.', flush=True)
    # An independent workspace cannot read the saved session or report.
    outsider = httpx.Client(base_url=origin, timeout=300, cookies={k: v for k, v in cookies.items() if k.startswith('_vercel')})
    assert outsider.post('/api/workspace', json={'fictional_only': True}).status_code == 201
    assert outsider.post('/api/auth/login', json={'username': 'clinician', 'password': 'DemoClinician123!'}).status_code == 200
    assert outsider.get(result_path).status_code == 404
    assert outsider.get(report_path).status_code == 404
    checks['separate_visitor_isolation'] = True
    # Administrator capabilities remain available, scoped to this fictional workspace.
    call('POST', '/api/auth/logout')
    call('POST', '/api/auth/login', json={'username': 'admin', 'password': 'DemoAdmin123!'})
    assert isinstance(call('GET', '/api/admin/users').json(), list)
    assert call('GET', '/api/patients', expected=403).status_code == 403
    checks['administrator_role_and_clinician_boundary'] = True
    receipt = {'scope': 'Deployed Vercel Python application and connected private Cape Town Blob storage; one permitted research image and fictional identities.', 'url': origin, 'passed': True, 'clinical_validation': False, 'input_redistributed': False, 'checks': checks}
    (output / 'hosted-verification.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
