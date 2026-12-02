import unittest
import torch
from category_loss import balanced_weights, category_loss


class CategoryLossTests(unittest.TestCase):
    def test_total_weight_per_class_equal_and_mean_weight_one(self):
        labels = ["a", "b", "c"]
        targets = ["a"] * 6 + ["b"] * 3 + ["c"]
        weights = balanced_weights(labels, targets)
        totals = [weights[i] * targets.count(label) for i, label in enumerate(labels)]
        self.assertAlmostEqual(sum(totals), len(targets))
        self.assertEqual(totals[0], totals[1])
        self.assertEqual(totals[1], totals[2])
        with self.assertRaises(ValueError):
            balanced_weights(labels, ["a"])

    def test_single_example_class_weight_is_not_cancelled(self):
        logits = torch.zeros(1, 2, 5, requires_grad=True)
        mask = torch.ones(1, 2, dtype=torch.long)
        target = torch.tensor([1])
        plain = category_loss(logits, mask, [1, 3], target, [1, 1])
        weighted = category_loss(logits, mask, [1, 3], target, [1, 4])
        self.assertAlmostEqual(weighted.item(), 4 * plain.item())

    def test_padding_and_non_category_vocabulary_do_not_affect_loss(self):
        logits = torch.randn(2, 4, 9, requires_grad=True)
        mask = torch.tensor([[1, 1, 0, 0], [1, 1, 1, 1]])
        targets = torch.tensor([0, 1])
        loss = category_loss(logits, mask, [2, 5], targets, [1, 1])
        loss.backward()
        self.assertEqual(logits.grad[0, 2:].abs().sum().item(), 0)
        self.assertEqual(logits.grad[:, :, 8].abs().sum().item(), 0)
        self.assertGreater(logits.grad[0, 1, [2, 5]].abs().sum().item(), 0)


if __name__ == "__main__":
    unittest.main()
