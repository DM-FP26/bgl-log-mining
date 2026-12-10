from pathlib import Path

import torch

from bgllog.sequence import NextEventGRU, load_checkpoint, save_checkpoint


def test_checkpoint_roundtrip_leaves_no_temp_file(tmp_path: Path):
    path = tmp_path / "last.pt"
    payload = {"epoch": 3, "best": 0.42, "model": {"w": torch.ones(2)}}
    save_checkpoint(path, payload)
    assert path.exists()
    assert not (tmp_path / "last.pt.tmp").exists()
    assert load_checkpoint(path)["epoch"] == 3


def test_model_shape():
    model = NextEventGRU(vocab_size=11, embedding=4, hidden=8)
    logits = model(torch.zeros(3, 5, dtype=torch.long))
    assert logits.shape == (3, 5, 11)
