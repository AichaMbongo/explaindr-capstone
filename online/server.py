"""Online adapter for the same retinal model and authenticated research workflow."""
from contextlib import asynccontextmanager
import base64
from io import BytesIO
import os
from pathlib import Path
import sys
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / '_runtime/app/backend'
if not BACKEND.is_dir():
    BACKEND = ROOT.parent / 'app/backend'
sys.path.insert(0, str(BACKEND))
os.environ.setdefault('EXPLAINDR_DATA_DIR', str(Path(os.getenv('TEMP', '/tmp')) / 'explaindr-boot'))
os.environ['EXPLAINDR_EDUCATIONAL_DEMO'] = '1'
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('MKL_NUM_THREADS', '1')

import database
from workspaces import WorkspaceMiddleware, install_database_scope
install_database_scope(database)

from fastapi import FastAPI, Depends, Query
from fastapi.responses import Response
from starlette.middleware.sessions import SessionMiddleware
from typing import Literal
from access_control import clinician
from inference import explaindr_model
from routers import auth, patients, screenings, reports, dashboard, assistant_demo, screening_sessions, assistant
import session_store
from blob_store import PrivateBlobStore
from conversations import PersistentConversationPool
assistant.pool = PersistentConversationPool()


def create_app(store=None, secret=None, secure=None, load_model=True):
    secret = secret or os.environ.get('EXPLAINDR_SESSION_SECRET')
    if not secret or len(secret) < 32:
        raise RuntimeError('Configure a stable EXPLAINDR_SESSION_SECRET before serving the online application.')
    if secure is None:
        secure = os.environ.get('VERCEL') == '1'

    @asynccontextmanager
    async def lifespan(_app):
        if load_model and not explaindr_model._loaded:
            explaindr_model.load()
        yield

    app = FastAPI(title='ExplainDR online research application', lifespan=lifespan)
    app.add_middleware(SessionMiddleware, secret_key=secret, session_cookie='explaindr_session',
                       max_age=8 * 3600, same_site='lax', https_only=secure)
    app.include_router(auth.router)
    app.include_router(patients.router, dependencies=[Depends(clinician)])
    app.include_router(screenings.router, dependencies=[Depends(clinician)])
    app.include_router(reports.router)
    app.include_router(dashboard.router)
    app.include_router(assistant_demo.router)
    app.include_router(screening_sessions.router)
    app.include_router(assistant.router)

    @app.get('/api/health')
    def health():
        return {'status': 'ok', 'hosted_mode': True, 'model_loaded': explaindr_model._loaded,
                'device': str(explaindr_model.device)}

    @app.get('/api/screening-sessions/{sid}/assessments/{aid}/report', dependencies=[Depends(clinician)])
    def assessment_report(sid: int, aid: int, eye: Literal['OD', 'OS'], expected_revision: int = Query(ge=1)):
        # All clinical content is read from the authorised current stored result;
        # the client cannot supply the grade, identity, review or provenance.
        packet = session_store.assessment_result(sid, aid, eye, expected_revision)
        selection = session_store.detail(sid)
        patient = database.get_patient(selection['patient_id'])
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as ReportImage, Table
        output = BytesIO()
        document = SimpleDocTemplate(output, pagesize=(210 * mm, 297 * mm),
            leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=18 * mm)
        styles = getSampleStyleSheet()
        styles['Title'].textColor = colors.HexColor('#193b53')
        styles['BodyText'].fontSize = 9.5
        styles['BodyText'].leading = 12
        story = []

        def text(value, style='BodyText'):
            story.append(Paragraph(escape(str(value)).replace('\n', '<br/>'), styles[style]))
            story.append(Spacer(1, 2 * mm))

        text('ExplainDR screening report', 'Title')
        text('Research prototype - not for clinical use.')
        text(f"{patient['name']} - {patient['patient_id']}", 'Heading2')
        text(f"{selection['screening_date']} | {'Right' if eye == 'OD' else 'Left'} eye | Session {sid}")
        result = packet.get('result') or {}
        text('Suggested severity grade', 'Heading2')
        text(result.get('prediction', {}).get('label', 'Unable to assess'))
        text('Image and visual explanations', 'Heading2')
        visuals, captions = [], []
        # Use the authorised original and the explanation images from this exact
        # stored assessment, rather than accepting client-provided report images.
        from PIL import Image as PILImage
        original, _ = session_store.image_content(sid, packet['image_id'])
        image_sources = [(original, 'Original fundus image')]
        for field, caption in [('heatmap_overlay', 'Grad-CAM'), ('lime_overlay', 'LIME')]:
            encoded = result.get('images', {}).get(field)
            if encoded:
                image_sources.append((base64.b64decode(encoded.split(',')[-1]), caption))
        for contents, caption in image_sources:
            with PILImage.open(BytesIO(contents)) as image:
                width, height = image.size
            size = 48 * mm
            scale = min(size / width, size / height)
            visuals.append(ReportImage(BytesIO(contents), width=width * scale, height=height * scale))
            captions.append(Paragraph(escape(caption), styles['BodyText']))
        if visuals:
            story.append(Table([visuals, captions], colWidths=[56 * mm] * len(visuals),
                               style=[('VALIGN', (0, 0), (-1, 0), 'MIDDLE')]))
            story.append(Spacer(1, 4 * mm))
        text('Highlights show model influence; they do not confirm lesions or establish that the suggested grade is correct.')
        text('Clinician assessment and next steps', 'Heading2')
        actions = [a for a in selection['clinical_actions'] if a['assessment_id'] == aid]
        for action in actions:
            text(action['clinical_assessment'])
            text(action['notes'])
            text(action['next_steps'])
            text(f"Recorded by clinician {action['clinician_id']} at {action['recorded_at']}")
        if not actions:
            text('Not yet recorded.')
        text('Result details', 'Heading2')
        text(f'Assessment {aid} | Revision {packet["revision"]}')
        text(f'Model: {packet["model_version"]}')
        text(f'Checkpoint: {packet["checkpoint_hash"]}')
        text('Suggested grades and visual highlights require human review. Highlights do not confirm lesions. Macular oedema is not assessed.')
        document.build(story)
        return Response(output.getvalue(), media_type='application/pdf', headers={
            'Content-Disposition': f'attachment; filename="ExplainDR-Session-{sid}-Assessment-{aid}.pdf"',
            'Cache-Control': 'private, no-store', 'X-Content-Type-Options': 'nosniff'})

    app.add_middleware(WorkspaceMiddleware, store=store or PrivateBlobStore(), secret=secret, secure=secure)
    return app
