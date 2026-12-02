import copy
import json
import unittest
from verify_results import ROOT, verify

class ResultIntegrityTests(unittest.TestCase):
    def setUp(self):self.data=json.loads((ROOT/'results.json').read_text())

    def test_actual_two_adapter_backup_matches_results(self):
        report=verify(self.data,ROOT/'ExplainDR_Category_Objective_v1.zip')
        self.assertTrue(report['backup_verified'])
        self.assertEqual(report['scores']['baseline']['correct'],43)
        self.assertEqual(report['scores']['full_label_control']['correct'],59)
        self.assertEqual(report['scores']['first_token_objective']['correct'],56)

    def test_changed_start_adapter_or_heldout_inference_is_rejected(self):
        data=copy.deepcopy(self.data);data['arms']['first_token_objective']['start_adapter_sha256']='wrong'
        with self.assertRaises(AssertionError):verify(data)
        data=copy.deepcopy(self.data);data['validation_questions_run']=19
        with self.assertRaises(AssertionError):verify(data)

    def test_modified_training_question_or_claimed_score_is_rejected(self):
        data=copy.deepcopy(self.data);data['baseline']['predictions'][0]['question']='changed'
        with self.assertRaises(AssertionError):verify(data)
        data=copy.deepcopy(self.data);data['arms']['first_token_objective']['metrics']['correct']=81
        with self.assertRaises(AssertionError):verify(data)

if __name__=='__main__':unittest.main()
