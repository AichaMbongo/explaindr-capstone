"""Request-scoped research databases; no shared public patient directory."""
from contextvars import ContextVar
from contextlib import closing
from pathlib import Path
import hashlib
import json
import logging
import re
import secrets
import sqlite3
import tempfile
from urllib.parse import urlsplit

import anyio
from fastapi.responses import JSONResponse
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from starlette.requests import Request

from blob_store import Conflict

log = logging.getLogger('explaindr.online')
DATABASE = ContextVar('explaindr_online_database', default=None)
MAX_DATABASE_BYTES = 40 * 1024 * 1024
MAX_UPLOAD_BYTES = 3 * 1024 * 1024
MAX_IMAGES = 8
MAX_ASSESSMENTS = 12
COOKIE = 'explaindr_workspace'
COOKIE_AGE = 30 * 24 * 3600


class PayloadTooLarge(Exception):
    pass


async def read_limited(request, limit):
    chunks, size = [], 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > limit:
            raise PayloadTooLarge()
        chunks.append(chunk)
    return b''.join(chunks)


def install_database_scope(database):
    original = database.get_connection

    def scoped_connection():
        selected = DATABASE.get()
        if selected is None:
            return original()
        conn = sqlite3.connect(str(selected))
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA foreign_keys = ON')
        return conn

    database.get_connection = scoped_connection


def initialise(path):
    import database
    import session_store
    token = DATABASE.set(path)
    try:
        database.init_db()
        session_store.migrate(path)
        database.create_user('admin', 'DemoAdmin123!', 'Fictional Administrator', 'admin', 'active')
        database.create_user('clinician', 'DemoClinician123!', 'Fictional Clinician', 'clinician', 'active')
        database.create_patient('DEMO-001', 'Fictional Research Example', 58, 'Female')
        with closing(database.get_connection()) as conn, conn:
            conn.execute('CREATE TABLE online_conversations (key TEXT PRIMARY KEY, context TEXT NOT NULL, questions TEXT NOT NULL)')
    finally:
        DATABASE.reset(token)


class WorkspaceMiddleware:
    def __init__(self, app, store, secret, secure=True):
        self.app, self.store, self.secure = app, store, secure
        self.signer = URLSafeTimedSerializer(secret, salt='explaindr-workspace-v1')

    def identity(self, request):
        raw = request.cookies.get(COOKIE)
        if not raw:
            return None
        try:
            value = self.signer.loads(raw, max_age=COOKIE_AGE)
            return value if isinstance(value, str) and re.fullmatch(r'[a-f0-9]{64}', value) else None
        except (BadSignature, SignatureExpired):
            return None

    async def respond(self, scope, receive, send, status, detail):
        await JSONResponse({'detail': detail}, status_code=status,
                           headers={'Cache-Control': 'no-store'})(scope, receive, send)

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http' or not scope['path'].startswith('/api/') or scope['path'] == '/api/health':
            return await self.app(scope, receive, send)
        request = Request(scope, receive)
        method, route = scope['method'], scope['path']
        if method not in {'GET', 'HEAD', 'OPTIONS'}:
            origin = request.headers.get('origin')
            if (origin and urlsplit(origin).netloc != request.headers.get('host')) or request.headers.get('sec-fetch-site') == 'cross-site':
                return await self.respond(scope, receive, send, 403, 'Use the application from its own website.')
        identity = self.identity(request)
        key = f'research-workspaces/{identity}.sqlite' if identity else None
        try:
            if route == '/api/workspace' and method == 'POST':
                body = await read_limited(request, 2048)
                try:
                    accepted = json.loads(body).get('fictional_only') is True
                except (ValueError, AttributeError):
                    accepted = False
                if not accepted:
                    return await self.respond(scope, receive, send, 422, 'Confirm fictional records and permitted research images only.')
                if identity and await self.store.read(key) is not None:
                    response = JSONResponse({'ready': True}, headers={'Cache-Control': 'no-store'})
                else:
                    identity = secrets.token_hex(32)
                    key = f'research-workspaces/{identity}.sqlite'
                    with tempfile.TemporaryDirectory(prefix='explaindr-create-') as directory:
                        path = Path(directory) / 'workspace.sqlite'
                        await anyio.to_thread.run_sync(initialise, path)
                        await self.store.write(key, path.read_bytes())
                    response = JSONResponse({'ready': True}, status_code=201, headers={'Cache-Control': 'no-store'})
                response.set_cookie(COOKIE, self.signer.dumps(identity), max_age=COOKIE_AGE,
                                    httponly=True, secure=self.secure, samesite='lax', path='/')
                return await response(scope, receive, send)
            if route == '/api/workspace' and method == 'GET':
                ready = bool(identity and await self.store.read(key) is not None)
                return await JSONResponse({'ready': ready, 'hosted': True,
                    'upload_limit_bytes': MAX_UPLOAD_BYTES, 'image_limit': MAX_IMAGES,
                    'retention_days': 30}, headers={'Cache-Control': 'no-store'})(scope, receive, send)
            if not identity:
                return await self.respond(scope, receive, send, 401, 'Open your research workspace first.')
            snapshot = await self.store.read(key)
            if snapshot is None:
                return await self.respond(scope, receive, send, 410, 'This research workspace expired. Return to the app home page to create a new one.')
            contents, etag = snapshot
            if len(contents) > MAX_DATABASE_BYTES:
                return await self.respond(scope, receive, send, 507, 'This workspace has reached its research storage limit.')
            # Bound bodies even when Content-Length is absent. Receive once and
            # replay bytes to the underlying FastAPI multipart/JSON parser.
            limit = MAX_UPLOAD_BYTES + 65536 if route.endswith('/images') else 65536
            body = await read_limited(request, limit)
            with tempfile.TemporaryDirectory(prefix='explaindr-request-') as directory:
                path = Path(directory) / 'workspace.sqlite'
                path.write_bytes(contents)
                with closing(sqlite3.connect(path)) as conn:
                    if method == 'POST' and route.endswith('/images') and conn.execute('SELECT COUNT(*) FROM retinal_images').fetchone()[0] >= MAX_IMAGES:
                        return await self.respond(scope, receive, send, 429, 'This research workspace allows up to eight images.')
                    if method == 'POST' and route.endswith('/assessments') and conn.execute('SELECT COUNT(*) FROM assessments').fetchone()[0] >= MAX_ASSESSMENTS:
                        return await self.respond(scope, receive, send, 429, 'This research workspace has reached its analysis limit.')
                token = DATABASE.set(path)
                messages = []
                used = False

                async def replay():
                    nonlocal used
                    if not used:
                        used = True
                        return {'type': 'http.request', 'body': body, 'more_body': False}
                    return await receive()

                async def collect(message):
                    messages.append(message)

                try:
                    await self.app(scope, replay, collect)
                finally:
                    DATABASE.reset(token)
                start = next(message for message in messages if message['type'] == 'http.response.start')
                changed = path.read_bytes()
                if start['status'] < 400 and hashlib.sha256(changed).digest() != hashlib.sha256(contents).digest():
                    if len(changed) > MAX_DATABASE_BYTES:
                        return await self.respond(scope, receive, send, 507, 'The workspace is full. This change was not saved.')
                    # Do not acknowledge a successful write before durable CAS.
                    await self.store.write(key, changed, etag)
                start['headers'] = [(k, v) for k, v in start['headers'] if k.lower() != b'cache-control'] + [(b'cache-control', b'private, no-store')]
                if route in {'/api/auth/login', '/api/auth/session'} and start['status'] == 200:
                    raw = b''.join(m.get('body', b'') for m in messages if m['type'] == 'http.response.body')
                    result = json.loads(raw)
                    result['hosted_mode'] = True
                    messages = [start, {'type': 'http.response.body', 'body': json.dumps(result).encode()}]
                    start['headers'] = [(k, v) for k, v in start['headers'] if k.lower() != b'content-length']
                for message in messages:
                    await send(message)
        except PayloadTooLarge:
            return await self.respond(scope, receive, send, 413, 'The request is too large. Online images must be JPEG or PNG files no larger than 3 MiB.')
        except Conflict:
            return await self.respond(scope, receive, send, 409, 'This workspace changed in another tab. Refresh before trying again; this request was not saved.')
        except Exception:
            log.exception('Online request failed; route=%s', route)
            return await self.respond(scope, receive, send, 503, 'The research service could not finish this request. Your previously saved records remain unchanged.')
