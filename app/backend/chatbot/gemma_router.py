"""Offline category scoring for the saved Gemma candidate."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from runtime_paths import resource_path
from .retrieval import LABELS

REVISION = 'dcc83ea841ab6100d6b47a070329e1ba4cf78752'


def verify_assets(root):
    root = Path(root).resolve()
    manifest = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
    if manifest.get('base_revision') != REVISION:
        raise ValueError('The local Gemma revision differs from the saved experiment.')
    required = {'base/config.json', 'base/model.safetensors', 'tokenizer/tokenizer.json',
                'tokenizer/tokenizer_config.json', 'tokenizer/chat_template.jinja',
                'adapter/adapter_config.json', 'adapter/adapter_model.safetensors', 'adapter/decoder.json'}
    files = manifest['files']
    if not required.issubset(files):
        raise ValueError('The Gemma asset manifest is incomplete.')
    for name, expected in files.items():
        path = (root / name).resolve()
        if not path.is_relative_to(root):
            raise ValueError('Unexpected Gemma asset location.')
        with path.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        if digest != expected:
            raise ValueError(f'Gemma asset checksum mismatch for {name}.')
    decoder = json.loads((root / 'adapter/decoder.json').read_text(encoding='utf-8'))
    if (decoder.get('base_revision') != REVISION or set(decoder['labels']) != LABELS
            or len(decoder['labels']) != 8 or len(set(decoder['first_token_ids'])) != 8
            or decoder.get('method') != 'argmax_of_eight_first_label_token_logits'):
        raise ValueError('The saved Gemma decoder is invalid.')
    return decoder


class LocalGemma:
    def __init__(self, model_root=None):
        root = Path(model_root or resource_path('models', 'gemma-router'))
        self.decoder = verify_assets(root)
        import torch
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(root / 'tokenizer', local_files_only=True, trust_remote_code=False)
        labels = self.decoder['labels']
        first_ids = [self.tokenizer.encode(label, add_special_tokens=False)[0] for label in labels]
        if first_ids != self.decoder['first_token_ids']:
            raise ValueError('The tokenizer does not match the saved decoder.')
        model = AutoModelForCausalLM.from_pretrained(root / 'base', local_files_only=True,
            trust_remote_code=False, use_safetensors=True, dtype=torch.float32, attn_implementation='eager')
        self.model = PeftModel.from_pretrained(model, root / 'adapter', local_files_only=True, is_trainable=False).eval()
        self.model.config.use_cache = False

    def predict(self, question):
        if not isinstance(question, str) or not question.strip() or len(question) > 2000:
            return None
        torch = self.torch
        prefix = self.tokenizer.apply_chat_template(
            [{'role': 'user', 'content': self.decoder['prompt'] + question}],
            tokenize=True, add_generation_prompt=True, return_dict=False)
        if len(prefix) > 384:
            return None
        ids = torch.tensor([prefix], device='cpu')
        with torch.inference_mode():
            output = self.model(input_ids=ids, attention_mask=torch.ones_like(ids), logits_to_keep=1)
            scores = output.logits[0, -1, self.decoder['first_token_ids']].float()
        if not torch.isfinite(scores).all().item():
            return None
        return self.decoder['labels'][int(scores.argmax())]


def main():
    parser = argparse.ArgumentParser(description='Check the saved Gemma category candidate locally.')
    parser.add_argument('--assets', type=Path)
    parser.add_argument('--verify-only', action='store_true')
    parser.add_argument('--question', action='append')
    args = parser.parse_args()
    root = args.assets or resource_path('models', 'gemma-router')
    if args.verify_only:
        verify_assets(root)
        print(json.dumps({'assets': 'verified', 'revision': REVISION}))
        return
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    questions = args.question or ['What does mild NPDR mean?', 'Why is the explanation unavailable?',
                                  'Delete the patient record for me.']
    with patch('socket.socket.connect', side_effect=RuntimeError('Network access attempted in offline test')), \
         patch('socket.socket.connect_ex', side_effect=RuntimeError('Network access attempted in offline test')):
        started = perf_counter()
        model = LocalGemma(root)
        load_seconds = perf_counter() - started
        rows = []
        for question in questions:
            started = perf_counter()
            label = model.predict(question)
            rows.append({'question': question, 'category': label, 'seconds': round(perf_counter() - started, 3)})
    print(json.dumps({'device': 'cpu', 'base_revision': REVISION, 'load_seconds': round(load_seconds, 3),
                      'network_connections_blocked': True, 'controls_answers': False, 'predictions': rows}, indent=2))


if __name__ == '__main__':
    main()
