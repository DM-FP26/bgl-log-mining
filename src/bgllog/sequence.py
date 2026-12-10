"""GRU next-event model and crash-safe checkpoint helpers."""

from __future__ import annotations

import os
from pathlib import Path

import torch
from torch import nn


class NextEventGRU(nn.Module):
    def __init__(self, vocab_size: int, embedding: int = 32, hidden: int = 64):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embedding, padding_idx=0)
        self.gru = nn.GRU(embedding, hidden, batch_first=True)
        self.head = nn.Linear(hidden, vocab_size)

    def forward(self, tokens: torch.Tensor) -> torch.Tensor:
        hidden, _ = self.gru(self.embedding(tokens))
        return self.head(hidden)


def save_checkpoint(path: Path, payload: dict) -> None:
    """Atomic write: a crash never leaves a half-written checkpoint."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    torch.save(payload, tmp)
    os.replace(tmp, path)


def load_checkpoint(path: Path) -> dict:
    return torch.load(path, map_location="cpu", weights_only=False)
