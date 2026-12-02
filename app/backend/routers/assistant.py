"""Authenticated research assistant bound to a current screening selection."""
from collections import OrderedDict
import os
import secrets
from threading import RLock
from time import monotonic
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from access_control import clinician
from chatbot.conversation import DemoConversation
from chatbot.provenance_adapter import QUESTION as PROVENANCE_QUESTION
from chatbot.screening_context import load_selection

router = APIRouter(prefix='/api/assistant', tags=['research assistant'], dependencies=[Depends(clinician)])


class Selection(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    session_id: int = Field(ge=1)
    assessment_id: int = Field(ge=1)
    eye: Literal['OD', 'OS']
    expected_revision: int = Field(ge=1)


class Question(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    question: str = Field(min_length=1, max_length=2000)
    selection: Selection


class ConversationPool:
    """Bounded memory for active clinicians and their signed session nonces."""
    def __init__(self):
        self.lock = RLock()
        self.sessions = OrderedDict()

    def respond(self, key, question, context):
        with self.lock:
            now = monotonic()
            while self.sessions and next(iter(self.sessions.values()))[0] <= now - 1800:
                self.sessions.popitem(last=False)
            existing = self.sessions.pop(key, None)
            chat = existing[1] if existing else DemoConversation()
            result = chat.respond(question, **context)
            self.sessions[key] = (now, chat)
            while len(self.sessions) > 128:
                self.sessions.popitem(last=False)
            return result

    def reset(self, key):
        with self.lock:
            self.sessions.pop(key, None)


pool = ConversationPool()


def require_preview():
    if os.getenv('EXPLAINDR_EDUCATIONAL_DEMO') != '1':
        raise HTTPException(404, 'The research assistant is unavailable in this configuration.')


@router.get('/examples')
def examples(response: Response):
    require_preview()
    response.headers['Cache-Control'] = 'no-store'
    bank = DemoConversation().library.bank
    return {'examples': [entry['question'] for entry in bank['entries'] if entry['research_retrieval_enabled']] + [
        'What did the model predict for the left eye?', 'Is there a result for the other eye?',
        'Why was this image marked unable to assess?', PROVENANCE_QUESTION]}


@router.post('/chat')
def chat(body: Question, request: Request, response: Response, user=Depends(clinician)):
    require_preview()
    response.headers['Cache-Control'] = 'no-store'
    nonce = request.session.get('assistant_nonce') or secrets.token_urlsafe(24)
    key = (id(request.app), user['id'], nonce)
    try:
        context = load_selection(body.selection, f"{user['id']}:{nonce}",
                                 fictional=getattr(request.app.state, 'synthetic_only', False) is True)
    except HTTPException:
        pool.reset(key)
        raise
    request.session['assistant_nonce'] = nonce
    return pool.respond(key, body.question, context)


@router.post('/reset')
def reset(request: Request, response: Response, user=Depends(clinician)):
    require_preview()
    response.headers['Cache-Control'] = 'no-store'
    nonce = request.session.pop('assistant_nonce', None)
    pool.reset((id(request.app), user['id'], nonce))
    return {'status': 'cleared'}
