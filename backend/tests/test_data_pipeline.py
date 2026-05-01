"""Test pipeline xử lý dữ liệu (không cần torch/transformers)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.data.formatters import to_chatml
from app.data.loaders import iter_jsonl, load_records, save_jsonl
from app.data.processor import process_dataset
from app.data.stats import compute_stats
from app.data.validators import ValidationError, validate_records


@pytest.fixture
def alpaca_records():
    return [
        {"instruction": "Q1", "input": "ctx", "output": "A1"},
        {"instruction": "Q2", "output": "A2"},
    ]


def test_load_jsonl(tmp_path: Path):
    p = tmp_path / "x.jsonl"
    p.write_text('{"a":1}\n{"a":2}\n', encoding="utf-8")
    assert load_records(p) == [{"a": 1}, {"a": 2}]


def test_load_json(tmp_path: Path):
    p = tmp_path / "x.json"
    p.write_text('[{"a":1},{"a":2}]', encoding="utf-8")
    assert load_records(p) == [{"a": 1}, {"a": 2}]


def test_validate_alpaca_ok(alpaca_records):
    n = validate_records(alpaca_records, "alpaca")
    assert n == 2


def test_validate_alpaca_missing_output():
    with pytest.raises(ValidationError):
        validate_records([{"instruction": "x"}], "alpaca")


def test_validate_chatml_ok():
    records = [{"messages": [{"role": "user", "content": "hi"}]}]
    assert validate_records(records, "chatml") == 1


def test_validate_chatml_bad_role():
    bad = [{"messages": [{"role": "alien", "content": "hi"}]}]
    with pytest.raises(ValidationError):
        validate_records(bad, "chatml")


def test_to_chatml_alpaca(alpaca_records):
    out = list(to_chatml(alpaca_records, "alpaca"))
    assert len(out) == 2
    msgs = out[0]["messages"]
    assert msgs[0]["role"] == "system"
    assert msgs[1]["role"] == "user"
    assert msgs[2]["role"] == "assistant"
    assert "ctx" in msgs[1]["content"]


def test_to_chatml_sharegpt():
    rec = [{"conversations": [{"from": "human", "value": "hi"}, {"from": "gpt", "value": "hello"}]}]
    out = list(to_chatml(rec, "sharegpt"))
    msgs = out[0]["messages"]
    assert msgs[0]["role"] == "system"
    assert [m["role"] for m in msgs[1:]] == ["user", "assistant"]


def test_compute_stats(alpaca_records):
    chat = list(to_chatml(alpaca_records, "alpaca"))
    s = compute_stats(chat)
    assert s["num_samples"] == 2
    assert s["role_distribution"]["user"] == 2
    assert s["assistant_tokens"]["count"] == 2


def test_save_jsonl(tmp_path: Path):
    n = save_jsonl(tmp_path / "o.jsonl", [{"x": 1}, {"x": 2}])
    assert n == 2
    assert list(iter_jsonl(tmp_path / "o.jsonl")) == [{"x": 1}, {"x": 2}]


def test_process_dataset_end_to_end(tmp_path: Path):
    src = tmp_path / "src.json"
    src.write_text(
        json.dumps(
            [{"instruction": f"q{i}", "output": f"a{i}"} for i in range(20)],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    out = tmp_path / "out"
    info = process_dataset(src, fmt="alpaca", out_dir=out, eval_ratio=0.1)
    assert info["num_train"] + info["num_eval"] == 20
    assert info["num_eval"] >= 1
    assert Path(info["train_path"]).exists()
    assert Path(info["eval_path"]).exists()
