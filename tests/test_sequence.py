import pytest

torch = pytest.importorskip("torch")

from bgllog.sequence import NextEventGRU, evaluate, restore_rng, rng_state


def make_batch(size=8, width=5, vocab=10):
    inputs = torch.randint(1, vocab, (size, width))
    targets = torch.randint(1, vocab, (size, width))
    return inputs, targets


def test_evaluate_restores_training_mode():
    model = NextEventGRU(10, 4, 4)
    inputs, targets = make_batch()

    model.train()
    evaluate(model, inputs, targets, torch.device("cpu"), 10)
    assert model.training

    model.eval()
    evaluate(model, inputs, targets, torch.device("cpu"), 10)
    assert not model.training


def test_evaluate_accuracy_keys_and_range():
    model = NextEventGRU(10, 4, 4)
    inputs, targets = make_batch()
    metrics = evaluate(model, inputs, targets, torch.device("cpu"), 10)
    assert set(metrics) == {"all", "unk_free", "change"}
    assert all(0.0 <= value <= 1.0 for value in metrics.values())


def test_rng_state_roundtrip():
    torch.manual_seed(1)
    state = rng_state()
    first = torch.rand(3)
    restore_rng(state)
    second = torch.rand(3)
    assert torch.equal(first, second)
