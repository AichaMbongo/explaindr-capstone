"""Eight-category loss for Gemma's existing, distinct first label tokens."""
from collections import Counter
import torch
import torch.nn.functional as F


def balanced_weights(labels, targets):
    counts = Counter(targets)
    if set(counts) != set(labels):
        raise ValueError("Every category must occur in training.")
    return [len(targets) / (len(labels) * counts[label]) for label in labels]


def category_loss(logits, attention_mask, first_token_ids, targets, weights):
    # Prefixes are right-padded. Read each prompt's actual final token.
    positions = attention_mask.sum(dim=1) - 1
    rows = torch.arange(logits.shape[0], device=logits.device)
    scores = logits[rows, positions][:, first_token_ids].float()
    losses = F.cross_entropy(scores, targets, reduction="none")
    # Multiply before the batch mean: weighted CE's default mean would cancel
    # the class weight with the pilot's batch size of one.
    weight_tensor = torch.as_tensor(weights, device=logits.device, dtype=scores.dtype)
    return (losses * weight_tensor[targets]).mean()
