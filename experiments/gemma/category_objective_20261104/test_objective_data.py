import unittest
from objective_data import make_example

class ObjectiveDataTests(unittest.TestCase):
    def test_first_target_uses_the_same_causal_position_and_input(self):
        full=make_example([1,2,3],[4,5,6])
        first=make_example([1,2,3],[4,5,6],True)
        self.assertEqual(full['input_ids'],first['input_ids'])
        self.assertEqual(full['attention_mask'],first['attention_mask'])
        self.assertEqual(first['labels'],[-100,-100,-100,4,-100,-100])
        # Causal shift: logits at final prompt position predict first label token.
        self.assertEqual(first['labels'][1:][2],4)
        self.assertTrue(all(v==-100 for v in first['labels'][:3]))

    def test_empty_and_overlength_inputs_are_rejected(self):
        with self.assertRaises(ValueError):make_example([], [1],True)
        with self.assertRaises(ValueError):make_example([1], [],True)
        with self.assertRaises(ValueError):make_example([1]*384,[2],True)

if __name__=='__main__':unittest.main()
