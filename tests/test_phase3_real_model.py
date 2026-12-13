"""Actual torch/checkpoint/tokenizer tests; not mocks or flight evidence."""
import json
from pathlib import Path
import pytest
torch=pytest.importorskip('torch')
pytest.importorskip('sentencepiece')
from src.llm.tiny_engine import TinyEngine

def test_original_real_parameters_and_tokenizer():
    e=TinyEngine('models/tinystories/original/stories260K.pt')
    assert sum(p.numel() for p in e.model.parameters())==260032
    assert e.tokenizer.vocab_size()==512
    assert e.model.tok_embeddings.weight.shape==(512,64)

def test_real_finetuned_inference_uses_token_logits():
    path=Path('config/tinystories_active.json')
    if not path.exists():pytest.skip('Full training not yet selected')
    selected=json.loads(path.read_text());e=TinyEngine(selected['checkpoint'])
    assert e.digest==selected['sha256']
    label=e.generate('s100? e100? v0000 p- d0 c0 h- aFLRBH =','FLRBH')
    assert label in 'FLRBH' and len(e.last_generation['token_ids'])>=2
    assert e.last_generation['decoding'].startswith('autoregressive')

def test_original_weights_are_preserved():
    import hashlib
    manifest=json.loads(Path('results/phase3/checkpoint-inspection.json').read_text())
    for name,entry in manifest['files'].items():
        assert hashlib.sha256((Path('models/tinystories/original')/name).read_bytes()).hexdigest()==entry['sha256']
