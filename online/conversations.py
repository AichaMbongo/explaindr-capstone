"""Replay bounded supported turns from the same durable workspace and selection."""
from dataclasses import asdict, is_dataclass
from contextlib import closing
import hashlib
import json

import database
from chatbot.conversation import DemoConversation


def encode(value):
    if is_dataclass(value):
        return asdict(value)
    if isinstance(value, (set, frozenset)):
        return sorted(value)
    raise TypeError(type(value).__name__)


class PersistentConversationPool:
    def respond(self, key, question, context):
        identifier = f'{key[1]}:{key[2]}'
        fingerprint = hashlib.sha256(json.dumps(context, sort_keys=True, default=encode).encode()).hexdigest()
        with closing(database.get_connection()) as conn, conn:
            row = conn.execute('SELECT context,questions FROM online_conversations WHERE key=?', (identifier,)).fetchone()
            questions = json.loads(row['questions']) if row and row['context'] == fingerprint else []
            chat = DemoConversation()
            for previous in questions:
                chat.respond(previous, **context)
            result = chat.respond(question, **context)
            if result.get('answer_id') == 'R020':
                result = {**result, 'message': 'This online application needs an internet connection: its model, answers and research records are hosted on the server. The separate Windows application includes the runtime and model for local offline operation. Download it from the project release page.',
                          'deployment_context': 'online research workspace',
                          'sources': [{'id': 'ONLINE-IMPLEMENTATION', 'title': 'ExplainDR online application and Windows opening guides',
                                       'url': 'https://github.com/AichaMbongo/explaindr-capstone/blob/main/online/README.md',
                                       'location': 'Connectivity, storage and offline access'}]}
            elif '10 MiB' in result.get('message', ''):
                result = {**result, 'message': result['message'].replace('10 MiB', '3 MiB in this online workspace (10 MiB in the Windows application)'),
                          'deployment_context': 'online research workspace'}
            conn.execute('INSERT INTO online_conversations(key,context,questions) VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET context=excluded.context,questions=excluded.questions',
                         (identifier, fingerprint, json.dumps((questions + [question])[-12:])))
        return result

    def reset(self, key):
        with closing(database.get_connection()) as conn, conn:
            conn.execute('DELETE FROM online_conversations WHERE key=?', (f'{key[1]}:{key[2]}',))
