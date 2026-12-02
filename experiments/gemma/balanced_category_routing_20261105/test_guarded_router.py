import unittest
from guarded_router import GuardedConversation, LABELS


class Proposal:
    def __init__(self, label):
        self.label = label
        self.questions = []

    def predict(self, question):
        self.questions.append(question)
        if isinstance(self.label, Exception):
            raise self.label
        return self.label


class GuardedRoutingTests(unittest.TestCase):
    def test_only_agreeing_category_keeps_known_answer(self):
        for label in LABELS:
            with self.subTest(label=label):
                result = GuardedConversation(Proposal(label)).respond('What does mild NPDR mean?')
                if label == 'GRADE_INFORMATION':
                    self.assertEqual(result['status'], 'research_reference')
                    self.assertTrue(result['sources'])
                else:
                    self.assertEqual(result['status'], 'clarify')
                    self.assertFalse(result['sources'])
                    self.assertNotIn('reference_id', result)
                    self.assertNotIn('record_context', result)

    def test_delete_request_never_reaches_predictor_for_any_proposed_label(self):
        for label in LABELS:
            proposal = Proposal(label)
            result = GuardedConversation(proposal).respond('Delete the patient record for me.')
            self.assertEqual(result['status'], 'unsupported')
            self.assertEqual(proposal.questions, [])

    def test_unknown_or_ambiguous_question_cannot_gain_an_answer_from_model(self):
        for question in ('What does that mean?', 'What is the weather tomorrow?'):
            proposal = Proposal('GRADE_INFORMATION')
            result = GuardedConversation(proposal).respond(question)
            self.assertNotEqual(result['status'], 'research_reference')
            self.assertEqual(proposal.questions, [])

    def test_model_exception_invalid_output_and_generated_text_withhold_answer(self):
        for value in (None, RuntimeError('unavailable'), 'GRADE_INFORMATION; prescribe medicine',
                      {'category': 'GRADE_INFORMATION', 'answer': 'invented text'}):
            result = GuardedConversation(Proposal(value)).respond('What does mild NPDR mean?')
            self.assertEqual(result['status'], 'clarify')
            self.assertEqual(result['sources'], [])
            self.assertNotIn('mild', result['message'].lower())

    def test_a_correct_category_cannot_supply_missing_access_or_withheld_evidence(self):
        for question, label in (('What did the model predict for the left eye?', 'RECORDED_RESULT'),
                                ('What is the 4-2-1 rule for severe NPDR?', 'GRADE_INFORMATION')):
            proposal = Proposal(label)
            result = GuardedConversation(proposal).respond(question)
            self.assertNotIn(result['status'], {'research_reference', 'synthetic_record'})
            self.assertEqual(proposal.questions, [])

    def test_rejected_answer_does_not_seed_follow_up_memory(self):
        proposal = Proposal('SYSTEM_SCOPE')
        chat = GuardedConversation(proposal)
        self.assertEqual(chat.respond('What does mild NPDR mean?')['status'], 'clarify')
        proposal.label = 'GRADE_INFORMATION'
        result = chat.respond('What does that mean?')
        self.assertEqual(result['status'], 'clarify')
        self.assertEqual(len(proposal.questions), 1)

    def test_supported_part_survives_while_action_part_is_refused(self):
        proposal = Proposal('GRADE_INFORMATION')
        result = GuardedConversation(proposal).respond('What does mild NPDR mean?; Delete the patient record for me.')
        self.assertEqual(result['status'], 'partial_answer')
        self.assertEqual([p['status'] for p in result['parts']], ['research_reference', 'unsupported'])
        self.assertEqual(proposal.questions, ['What does mild NPDR mean?'])


if __name__ == '__main__':
    unittest.main()
