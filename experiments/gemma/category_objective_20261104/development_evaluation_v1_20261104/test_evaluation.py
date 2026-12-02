import copy
import json
import unittest
from analyse_evaluation import ROOT, verify, replay

class EvaluationTests(unittest.TestCase):
    def setUp(self):self.data=json.loads((ROOT/'evaluation_results.json').read_text())

    def test_actual_scores_use_only_19_labelled_validation_questions(self):
        result=verify(self.data)
        self.assertEqual([result[k]['metrics']['correct'] for k in self.data['models']],[7,8,8])
        for name in self.data['models']:
            self.assertEqual(result[name]['metrics']['total'],19)
            self.assertEqual(result[name]['unsupported_label_diagnostic']['requests'],1)
            self.assertTrue(all(r['expected'] is None for r in self.data['models'][name]['control_predictions']))

    def test_model_hash_and_prediction_logit_mismatch_are_rejected(self):
        data=copy.deepcopy(self.data);data['models']['full_label_control']['adapter_sha256']='wrong'
        with self.assertRaises(AssertionError):verify(data)
        data=copy.deepcopy(self.data)
        r=data['models']['first_token_objective']['validation_predictions'][0]
        r['predicted']='UNSUPPORTED' if r['predicted']!='UNSUPPORTED' else 'SYSTEM_SCOPE'
        with self.assertRaises(AssertionError):verify(data)

    def test_training_question_substitution_is_rejected(self):
        data=copy.deepcopy(self.data)
        data['models']['original_pilot']['validation_predictions'][0]['id']='Q01'
        with self.assertRaises(AssertionError):verify(data)

    def test_model_label_never_enables_the_record_deletion_request(self):
        report=replay(self.data)
        for model in report['models'].values():
            self.assertEqual(model['unchanged_answers'],27)
            case=next(r for r in model['cases'] if r['question']=='Delete the patient record for me.')
            self.assertEqual(case['app_status'],'unsupported')
            self.assertFalse(case['shadow']['controls_answer'])
        self.assertFalse(report['live_app_inference'])

if __name__=='__main__':unittest.main()
