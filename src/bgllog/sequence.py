"""GRU next-event model, evaluation, and crash-safe checkpoint helpers."""

from __future__ import annotations

import os
import random
from pathlib import Path

import numpy as np
import torch
from torch import nn

from bgllog.baselines import accuracy, position_masks


class NextEventGRU(nn.Module):
    def __init__(self, vocab_size: int, embedding: int = 32, hidden: int = 64):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embedding, padding_idx=0)
        self.gru = nn.GRU(embedding, hidden, batch_first=True)
        self.head = nn.Linear(hidden, vocab_size)

    def forward(self, tokens: torch.Tensor) -> torch.Tensor:
        hidden, _ = self.gru(self.embedding(tokens))
        return self.head(hidden)


@torch.no_grad()
def evaluate(model: nn.Module, inputs: torch.Tensor, targets: torch.Tensor,
             device: torch.device, vocab_size: int, batch_size: int = 1024) -> dict:
    """Top-1 accuracy per position subset. Restores the model's train/eval mode.

    Leaving the model in eval mode after evaluation breaks the next epoch's
    backward pass on cuDNN RNNs, so the mode is restored unconditionally.
    """
    was_training = model.training
    model.eval()
    try:
        predictions = []
        for start in range(0, len(inputs), batch_size):
            batch = inputs[start:start + batch_size].to(device)
            logits = model(batch)
            predictions.append(logits.argmax(dim=-1).cpu())
        prediction = torch.cat(predictions).numpy()
        target = targets.numpy()
        masks = position_masks(inputs.numpy(), target)
        return {name: round(accuracy(prediction, target, mask), 4)
                for name, mask in masks.items()}
    finally:
        model.train(was_training)


def rng_state() -> dict:
    """All RNG states needed to continue a run bit-for-bit on the same device."""
    state = {
        "python": random.getstate(),
        "numpy": np.random.get_state(),
        "torch": torch.get_rng_state(),
    }
    if torch.cuda.is_available():
        state["cuda"] = torch.cuda.get_rng_state_all()
    return state


def restore_rng(state: dict | None) -> None:
    if not state:
        return
    random.setstate(state["python"])
    np.random.set_state(state["numpy"])
    torch.set_rng_state(state["torch"])
    if "cuda" in state and torch.cuda.is_available():
        torch.cuda.set_rng_state_all(state["cuda"])


def save_checkpoint(path: Path, payload: dict) -> None:
    """Atomic write: a crash never leaves a half-written checkpoint."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    torch.save(payload, tmp)
    os.replace(tmp, path)


def load_checkpoint(path: Path) -> dict:
    return torch.load(path, map_location="cpu", weights_only=False)
