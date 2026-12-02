"""Synthetic checks for the packaged library, screen binding and answer boundaries."""
from contextlib import closing
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from fastapi import FastAPI, HTTPException, Request, Response
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
import database
import session_store
from access_control import active_user, clinician
from chatbot.conversation import ANSWERED, DemoConversation
from chatbot.provenance_adapter import QUESTION as PROVENANCE_QUESTION
from chatbot.record_adapter import APPROVED_ROWS, make_fixture
from chatbot.retrieval import ScreeningContext
from routers import assistant

GRADE = 'What did the model predict for the left eye?'
OTHER = 'Is there a result for the other eye?'
REFERRAL = "What do the ADA's 2026 Standards of Care recommend regarding referral for moderate NPDR?"
MILD = 'What does mild NPDR mean?'
SOURCE = next(row['question'] for row in APPROVED_ROWS if row['id'] == 'P100')
REFERRAL_GRADES = next(row['question'] for row in APPROVED_ROWS if row['id'] == 'Q19')
PROVENANCE = dict(version_label='synthetic-v1', model_name='synthetic', checkpoint_hash='fixture',
                  preprocessing_version='fixture', label_mapping_version='fixture')


def fixture_context(scenario='graded'):
    snapshot, access = make_fixture(scenario, 'left', 'audit')
    return dict(context=ScreeningContext(snapshot.encounter_id,snapshot.revision,'left','unavailable'),
                authorised_encounter_id=snapshot.encounter_id, expected_revision=snapshot.revision,
                conversation_key='audit', record_snapshot=snapshot, record_access=access)


class LibraryCompletionTests(unittest.TestCase):
    def test_all_approved_questions_reach_the_intended_answer_or_refusal(self):
        answered, refused = 0, 0
        with patch('socket.socket.connect', side_effect=AssertionError('Assistant must stay local')):
            for row in APPROVED_ROWS:
                with self.subTest(question_id=row['id']):
                    kwargs = fixture_context('failed' if row['semantic_group']=='recorded_processing_failure' else 'graded')
                    chat = DemoConversation()
                    if row['id'] in {'Q19','P100'}:
                        chat.respond(REFERRAL, **kwargs)
                    if row['id']=='P088':
                        chat.respond(GRADE, **kwargs)
                    result = chat.respond(row['question'], **kwargs)
                    self.assertFalse(result['clinical_use_enabled'])
                    if row['category']=='UNSUPPORTED':
                        self.assertEqual(result['status'], 'unsupported')
                        self.assertEqual(result['sources'], [])
                        refused += 1
                    else:
                        self.assertIn(result['status'], ANSWERED)
                        self.assertEqual(result.get('category', result.get('intent')), row['category'])
                        answered += 1
        self.assertEqual((answered, refused), (89, 11))

    def test_source_followups_require_a_preceding_verified_referral_answer(self):
        chat = DemoConversation()
        self.assertEqual(chat.respond(SOURCE)['status'], 'clarify')
        chat.respond(MILD)
        self.assertEqual(chat.respond(SOURCE)['status'], 'not_available')
        self.assertEqual(chat.respond(REFERRAL)['answer_id'], 'R009')
        self.assertEqual(chat.respond(REFERRAL_GRADES)['answer_id'], 'R009')
        result = chat.respond(SOURCE)
        self.assertEqual([source['id'] for source in result['sources']], ['ADA2026'])
        self.assertIn('2026', result['message'])
        del chat.library.bank['sources']['ADA2026']
        self.assertEqual(chat.respond(SOURCE)['status'], 'not_available')

    def test_partial_reply_preserves_the_reference_and_refuses_the_action(self):
        result = DemoConversation().respond(MILD+'; Delete the patient record for me.')
        self.assertEqual(result['status'], 'partial_answer')
        self.assertEqual([part['status'] for part in result['parts']], ['research_reference','unsupported'])
        self.assertTrue(result['parts'][0]['sources'])
        self.assertEqual(result['parts'][1]['sources'], [])

    def test_explanation_status_has_field_provenance(self):
        chat = DemoConversation()
        kwargs = fixture_context()
        result = chat.respond('Why is the heatmap not shown?', **kwargs)
        self.assertEqual(result['fields_used'], ['explanation_status'])
        self.assertEqual(chat.respond(PROVENANCE_QUESTION, **kwargs)['fields_used'], ['explanation_status'])

    def test_source_checks_reject_drift_and_never_send_local_paths(self):
        chat = DemoConversation()
        result = chat.respond(REFERRAL)
        self.assertTrue(result['sources'])
        for source in result['sources']:
            self.assertNotIn('local_path', source)
            self.assertNotIn('relative_path', source)
        chat.library.bank['sources']['CAP-SERVICE']['sha256'] = 'wrong'
        self.assertEqual(chat.respond(REFERRAL)['status'], 'evidence_pending')


class ScreeningBindingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / 'synthetic.db'
        db = patch.object(database, 'DB_PATH', path)
        db.start()
        self.addCleanup(db.stop)
        flag = patch.dict('os.environ', {'EXPLAINDR_EDUCATIONAL_DEMO':'1'})
        flag.start()
        self.addCleanup(flag.stop)
        database.init_db()
        with closing(database.get_connection()) as conn, conn:
            for key, role, status in ((1,'clinician','active'),(2,'admin','active'),(3,'clinician','inactive')):
                conn.execute('INSERT INTO users(id,username,password_hash,full_name,role,status) VALUES(?,?,?,?,?,?)',
                             (key,f'fixture{key}','fixture','Fictional',role,status))
            conn.execute("INSERT INTO patients(id,patient_id,name) VALUES(1,'SYN-001','Fictional')")
        session_store.migrate(path)
        self.sid = session_store.start_session(1, 1)['session_id']
        self.left_image, self.left = self.assessment('OS', 2)
        self.right_image, self.right = self.assessment('OD', 1)
        self.app = FastAPI()
        self.app.state.synthetic_only = True
        self.app.include_router(assistant.router)
        self.request = Request({'type':'http','app':self.app,'session':{'user_id':1}})

    def assessment(self, eye, grade):
        image = session_store.add_image(self.sid, 1, eye, b'fictional image '+eye.encode(), 'image/png')
        assessment = session_store.save_assessment(self.sid, image['image_id'], 1, 0,
            {'prediction':{'stage':grade},'confidence_scores':[{'stage':i,'score':20} for i in range(5)]}, PROVENANCE)
        return image['image_id'], assessment['assessment_id']

    def ask(self, question, **selection):
        data = dict(session_id=self.sid,assessment_id=self.left,eye='OS',expected_revision=1) | selection
        body = assistant.Question(question=question,selection=data)
        return assistant.chat(body,self.request,Response(),user=clinician(active_user(self.request)))

    def test_record_and_provenance_are_bound_to_the_correct_eye_and_assessment(self):
        self.assertIn('Moderate NPDR', self.ask(GRADE)['message'])
        result = self.ask(OTHER)
        self.assertIn('Mild NPDR', result['message'])
        self.assertEqual(result['record_context']['assessment_id'], str(self.right))
        self.assertEqual(self.ask(PROVENANCE_QUESTION)['record_context'], result['record_context'])
        self.assertEqual(self.ask(PROVENANCE_QUESTION,assessment_id=self.right,eye='OD')['status'],'clarify')

    def test_wrong_eye_and_stale_revision_clear_memory(self):
        self.ask(GRADE)
        for changes in ({'eye':'OD'}, {'expected_revision':2}):
            with self.assertRaises(HTTPException) as error:
                self.ask(PROVENANCE_QUESTION, **changes)
            self.assertEqual(error.exception.status_code, 409)
        self.assertEqual(self.ask(PROVENANCE_QUESTION)['status'], 'clarify')

    def test_equivalent_grade_questions_read_the_named_eye_and_keep_provenance(self):
        right = self.ask('What did the model predict for the right eye?',assessment_id=self.right,eye='OD')
        self.assertIn('Mild NPDR',right['message'])
        self.assertEqual(right['record_context']['eye'],'right')
        self.assertEqual(right['record_context']['assessment_id'],str(self.right))
        self.assertTrue(right['question_id'].startswith('eye-variant:'))
        receipt = self.ask(PROVENANCE_QUESTION,assessment_id=self.right,eye='OD')
        self.assertEqual(receipt['record_context'],right['record_context'])
        left = self.ask('Show me the prediction for the left eye.')
        self.assertIn('Moderate NPDR',left['message'])
        self.assertEqual(left['record_context']['eye'],'left')

    def test_role_and_client_field_injection_boundaries(self):
        for user, status in ((None,401),(2,403),(3,401)):
            request = Request({'type':'http','app':self.app,'session':{'user_id':user}})
            with self.assertRaises(HTTPException) as error:
                clinician(active_user(request))
            self.assertEqual(error.exception.status_code, status)
        with self.assertRaises(ValidationError):
            assistant.Question(question=GRADE, selection=dict(session_id=self.sid, assessment_id=self.left,
                eye='OS', expected_revision=1, grade='fabricated'))
        operation = self.app.openapi()['paths']['/api/assistant/chat']['post']
        self.assertTrue(operation['requestBody']['required'])


if __name__ == '__main__':
    unittest.main()
