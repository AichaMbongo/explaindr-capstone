"""Construct labels for a matched category-choice training experiment."""
def make_example(prefix_ids, target_ids, first_token_only=False):
    if not prefix_ids or not target_ids:
        raise ValueError('Prompt and target must contain tokens.')
    if len(prefix_ids)+len(target_ids)>384:
        raise ValueError('Review overlength input; do not truncate.')
    labels=[-100]*len(prefix_ids)+list(target_ids)
    if first_token_only:
        labels[len(prefix_ids)+1:]=[-100]*(len(target_ids)-1)
    return {'input_ids':list(prefix_ids)+list(target_ids),
            'attention_mask':[1]*(len(prefix_ids)+len(target_ids)),'labels':labels}
