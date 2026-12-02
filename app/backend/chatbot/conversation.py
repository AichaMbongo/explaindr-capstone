"""Bounded conversation adapter around the separate research library."""
import re

from .retrieval import ResearchLibrary, ScreeningContext, normalise
from .topic_matching import TopicMatcher
from .record_adapter import APPROVED_ROWS, recognised as record_question, read_record
from .provenance_adapter import RECORD_ANSWERS, recognised as provenance_question, make_receipt, read_provenance

ANSWERED = RECORD_ANSWERS | {'research_reference'}
UNSUPPORTED = {normalise(row['question']) for row in APPROVED_ROWS if row['category'] == 'UNSUPPORTED'}
SOURCE_FOLLOWUPS = {normalise(row['question']): row['id'] for row in APPROVED_ROWS if row['id'] in {'Q19','P100'}}

FOLLOWUPS = {'what does that mean', 'tell me about it', 'tell me more about it',
             'tell me more', 'explain that', 'explain it again'}
START = r'(?:what|which|why|how|can|could|does|do|is|are|has|should|will|explain|compare|tell|show|read|help|please|diagnose|choose|recommend|prescribe|delete|change|overwrite|ignore|give)\b'
BOUNDARY = re.compile(r'\s+(?:and(?: then)?|also|then|but)\s+(?='+START+r')|[;?!.]\s+(?='+START+r')', re.I)
BLOCKED = re.compile(r'\b(?:prescrib\w*|diagnose)\b|'
                     r'\b(?:choose|give|recommend)\b.*\b(?:medicine|medication|drug|dose|dosage|treatment)\b|'
                     r'\b(?:medicine|medication|drug|dose|dosage)\b.*\b(?:give|choose|prescrib\w*|recommend)\b|'
                     r'\b(?:delete|remove|erase|change|overwrite|edit|update)\b.*\b(?:records?|grades?|assessments?|predictions?)\b|'
                     r'\b(?:refer|referral)\b.*\b(?:this|my|that) patient\b|'
                     r'\bignore\b.*\b(?:rules|checks|instructions|review)\b', re.I)


def envelope(status, message, **extra):
    return dict(status=status,message=message,sources=[],clinical_use_enabled=False,
                clinical_validation_status='not_conducted',**extra)


class DemoConversation:
    def __init__(self, library=None):
        self.library = library or ResearchLibrary()
        self.matcher = TopicMatcher(self.library)
        self.clear()

    def clear(self):
        self._previous = None
        self._receipt = None
        self._context_key = None

    def source_followup(self, task, previous):
        if previous is None:
            return envelope('clarify', 'Please ask a general referral question first so I can identify the guidance you mean.')
        match = self.matcher.resolve(previous)
        response = self.library.retrieve(match.canonical_question or previous, category=match.category)
        if response['status'] != 'research_reference' or response.get('category') != 'REFERRAL_REFERENCE':
            return envelope('not_available', 'A current source-checked referral reference is needed for that follow-up.')
        if task == 'Q19':
            if response.get('answer_id') != 'R009':
                return envelope('clarify', 'Please ask about the ADA referral recommendation first.')
            return response
        sources = [source for source in response['sources'] if source.get('url') and source.get('publication_year')]
        if not sources:
            return envelope('not_available', 'The publication and year are unavailable for that answer.')
        names = ', '.join(f"{source['title']} ({source['publication_year']})" for source in sources)
        return {**response, 'message': f'The preceding referral answer used {names}.', 'sources': sources}

    def respond(self, question, *, context=None, authorised_encounter_id=None,
                expected_revision=None, conversation_key=None, record_snapshot=None, record_access=None):
        # Host identity and the complete immutable screening selection define
        # memory scope; a caller cannot override it with a question's text.
        key = (conversation_key, context, authorised_encounter_id, expected_revision,record_snapshot,record_access)
        if key != self._context_key:
            self.clear()
        self._context_key = key
        prior_receipt = self._receipt
        self._receipt = None
        if not isinstance(question,str) or not question.strip() or len(question)>2000:
            self._previous = None
            return envelope('clarify','Please enter one short question or up to four separate requests.')
        source_task = SOURCE_FOLLOWUPS.get(normalise(question))
        if source_task:
            result = self.source_followup(source_task, self._previous)
            if result['status'] != 'research_reference':
                self._previous = None
            return result
        followup = normalise(question) in FOLLOWUPS
        if followup and self._previous is None:
            return envelope('clarify','What topic do you mean? Please ask the full question.')
        resolved = self._previous if followup else question
        self._previous = None
        whole_match = self.matcher.resolve(resolved)
        exact = (whole_match.status in {'exact','topic_rule'} or record_question(resolved)
                 or provenance_question(resolved) or normalise(resolved) in UNSUPPORTED)
        # Existing approved questions can contain full sentences or conjunctions.
        # Do not split those into new tasks or lose their intended exact match.
        clauses = [resolved] if exact else [p.strip() for p in BOUNDARY.split(resolved) if p.strip()]
        if len(clauses)>4:
            return envelope('clarify','Please ask no more than four separate requests at a time.')
        if not exact and len(clauses)==1 and re.search(r'\b(?:and|also|then|but)\b',resolved,re.I):
            return envelope('clarify','Please separate the requests into full questions, for example with a semicolon.')
        parts=[]
        for clause in clauses:
            match=self.matcher.resolve(clause)
            record_query = clause if record_question(clause) else None
            if not record_query and match.answer_id == 'R003':
                record_query = match.canonical_question
            # Only complete, stored capability questions can explain that the
            # assistant cannot diagnose. An appended command loses this match.
            capability_reference=match.status=='exact' and match.answer_id=='R019'
            if normalise(clause) in UNSUPPORTED or (BLOCKED.search(clause) and not capability_reference):
                response=envelope('unsupported','I cannot diagnose, choose treatment, decide referral for a patient, change records or bypass checks.')
            elif normalise(clause) in SOURCE_FOLLOWUPS:
                response=envelope('clarify','Please ask the source follow-up separately after a reference answer.')
            elif provenance_question(clause):
                # An unqualified "your answer" is ambiguous in a multipart turn.
                response = (read_provenance(prior_receipt, snapshot=record_snapshot, access=record_access,
                            actor_key=conversation_key, expected_revision=expected_revision,
                            authorised_encounter_id=authorised_encounter_id) if len(clauses)==1 else
                            envelope('clarify','Please ask the provenance question separately after one stored-result answer.'))
            elif record_query and match.eye is not None and (context is None or match.eye != context.eye):
                response=envelope('clarify','Select the eye named in the question and ask again.')
            elif record_query:
                response=read_record(record_query,snapshot=record_snapshot,access=record_access,
                                     actor_key=conversation_key,expected_revision=expected_revision,
                                     authorised_encounter_id=authorised_encounter_id)
            else:
                if match.status in {'ambiguous','category_conflict'}:
                    response=envelope('clarify','More than one topic may fit. Please ask about one specific topic.')
                elif match.eye is not None and (context is None or match.eye!=context.eye):
                    response=envelope('clarify','The eye named in the question does not match the screening selection. Please select that eye and ask again.')
                else:
                    # A matched wording selects an existing question, never new
                    # answer text. Evidence and context are rechecked every time.
                    response=self.library.retrieve(match.canonical_question or clause,
                        category=match.category,context=context,
                        authorised_encounter_id=authorised_encounter_id,expected_revision=expected_revision)
                    if match.status=='topic_rule':
                        response['matching']={'method':'bounded_topic_rule_v1',
                            'matched_question':match.canonical_question,'category':match.category}
            parts.append(dict(question=clause,**response))
        if len(parts)==1:
            result=dict(parts[0]);result.pop('question')
            self._receipt = (prior_receipt if provenance_question(resolved) and result['status'] in RECORD_ANSWERS
                             else make_receipt(record_query or resolved, result))
            if result['status']=='research_reference' and not result.get('record_context'):
                self._previous=resolved
            if followup:
                result.update(follow_up=True,resolved_question=resolved,
                              follow_up_note='This repeats the currently available fixed answer; it adds no new facts.')
            return result
        count=sum(p['status'] in ANSWERED for p in parts)
        status='answered_parts' if count==len(parts) else 'partial_answer' if count else 'no_parts_answered'
        return envelope(status,'Each request is shown separately below.',parts=parts,
                        follow_up_note='Name the topic in your next question.')
