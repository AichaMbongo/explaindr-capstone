"""Previous-answer provenance for the existing approved P088 question only.

Receipt creation and context are server-owned. Every read repeats the existing
record access checks. No clinical text generation, database or record writes.
"""
from dataclasses import dataclass
from .record_adapter import read_record, normalise

RECORD_ANSWERS = {'synthetic_record', 'stored_record'}

QUESTION = 'Which information from the screening result did you use to formulate your answer?'


def recognised(question):
    return isinstance(question, str) and normalise(question) == normalise(QUESTION)


@dataclass(frozen=True)
class Receipt:
    question: str
    question_id: str
    fields: tuple[str, ...]
    context: tuple[tuple[str, str], ...]


def make_receipt(question, response):
    if response.get('status') not in RECORD_ANSWERS or not response.get('record_context'):
        return None
    if response.get('question_id') == 'P088':
        return None  # A provenance answer does not invent a new record lookup.
    return Receipt(question, response['question_id'], tuple(response['fields_used']),
                   tuple(sorted(response['record_context'].items())))


def read_provenance(receipt, **trusted_context):
    base = dict(sources=[], clinical_use_enabled=False,
                clinical_validation_status='not_conducted')
    def reply(status, message, **fields):
        return dict(base, status=status, message=message, **fields)
    if not isinstance(receipt, Receipt):
        return reply('clarify', 'Please first ask about one stored result. There is no previous record-based answer to trace in this context.')
    checked = read_record(receipt.question, **trusted_context)
    if checked['status'] not in RECORD_ANSWERS:
        return checked
    if (tuple(checked['fields_used']) != receipt.fields or
            tuple(sorted(checked['record_context'].items())) != receipt.context or
            checked['question_id'] != receipt.question_id):
        return reply('context_changed', 'The information supporting the previous answer changed. Ask the original question again.')
    context = checked['record_context']
    names = {'grade': 'the stored model grade (or its absence)',
             'assessment_status': 'the stored assessment status',
             'explanation_status': 'the stored visual explanation status',
             'reason_code': 'the recorded reason code (including when none was available)'}
    if not receipt.fields or any(field not in names for field in receipt.fields):
        return reply('not_available', 'Verified field-level provenance is unavailable for that answer.')
    message = ('The previous answer used ' + ' and '.join(names[field] for field in receipt.fields) +
               f'. It referred to the {context["eye"]} eye in screening {context["encounter_id"]}, '
               f'revision {context["revision"]}. The stored model version is {context["model_version"]}.')
    return reply(checked['status'], message, data_kind=checked['data_kind'], intent='RECORDED_RESULT', question_id='P088',
                 provenance_for_question_id=receipt.question_id,
                 fields_used=list(receipt.fields), record_context=context,
                 record_source=checked['record_source'])
