"""Tests for resumable PyTorch training harness and interrupt-resume equivalence."""
import pytest
import torch
import torch.nn as nn
from sleepmo.models.train_resumable import ResumableTrainer, test_mode_model as make_test_model


def test_model_construction():
    model = make_test_model()
    x = torch.randn(2, 10)
    out = model(x)
    assert out.shape == (2, 1)


def test_pytorch_interrupt_and_resume_reproducibility(tmp_path):
    dir_a = tmp_path / "run_uninterrupted"
    dir_b = tmp_path / "run_interrupted"
    dir_a.mkdir()
    dir_b.mkdir()

    # Fixed synthetic dataset (2 batches of 8 samples)
    torch.manual_seed(999)
    fixed_batches = [
        (torch.randn(8, 10), torch.randn(8, 1)),
        (torch.randn(8, 10), torch.randn(8, 1)),
    ]

    config = {"lr": 0.05, "momentum": 0.9, "seed": 42}

    # 1. Uninterrupted Run (2 epochs: epoch 0 and epoch 1)
    torch.manual_seed(42)
    model_a = make_test_model()
    opt_a = torch.optim.SGD(model_a.parameters(), lr=config["lr"], momentum=config["momentum"])
    trainer_a = ResumableTrainer(
        model=model_a,
        optimizer=opt_a,
        config=config,
        scratch_dir=dir_a,
        name="model",
        max_epochs=2,
        device="cpu",
    )
    hist_a = trainer_a.train(fixed_batches)

    # 2. Interrupted Run - Phase 1 (Train epoch 0, interrupt immediately)
    torch.manual_seed(42)
    model_b = make_test_model()
    opt_b = torch.optim.SGD(model_b.parameters(), lr=config["lr"], momentum=config["momentum"])
    trainer_b1 = ResumableTrainer(
        model=model_b,
        optimizer=opt_b,
        config=config,
        scratch_dir=dir_b,
        name="model",
        max_epochs=2,
        device="cpu",
    )
    trainer_b1.train(fixed_batches, stop_after_epoch=0)

    # 3. Interrupted Run - Phase 2 (Resume fresh instance from checkpoint and train epoch 1)
    model_b_resumed = make_test_model()
    opt_b_resumed = torch.optim.SGD(model_b_resumed.parameters(), lr=config["lr"], momentum=config["momentum"])
    trainer_b2 = ResumableTrainer(
        model=model_b_resumed,
        optimizer=opt_b_resumed,
        config=config,
        scratch_dir=dir_b,
        name="model",
        max_epochs=2,
        device="cpu",
    )
    hist_b = trainer_b2.train(fixed_batches)

    # Verify that model parameters match exactly between uninterrupted and resumed runs
    for (name_a, param_a), (name_b, param_b) in zip(
        model_a.named_parameters(), model_b_resumed.named_parameters()
    ):
        assert torch.allclose(param_a, param_b, atol=1e-6), f"Mismatch in parameter {name_a}"

    # Verify optimizer state momentum buffers match
    opt_state_a = opt_a.state_dict()["state"]
    opt_state_b = opt_b_resumed.state_dict()["state"]
    for k in opt_state_a:
        if "momentum_buffer" in opt_state_a[k]:
            buf_a = opt_state_a[k]["momentum_buffer"]
            buf_b = opt_state_b[k]["momentum_buffer"]
            assert torch.allclose(buf_a, buf_b, atol=1e-6)

    # Verify loss curves match
    assert hist_a["loss"] == hist_b["loss"]
