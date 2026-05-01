"""Tokenize records ChatML thành input cho SFTTrainer.

SFTTrainer (TRL >= 0.10) có thể tự apply chat template nếu data có cột 'messages'.
Module này chỉ làm 2 việc:
  1) Tải tokenizer (cache trong-process).
  2) Filter các mẫu vượt max_length (sau khi áp chat template).
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any, Iterable, Iterator


@lru_cache(maxsize=8)
def get_tokenizer(model_id: str):
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    return tok


def render_chatml(tokenizer, messages: list[dict[str, str]]) -> str:
    """Render danh sách messages về string theo chat_template của tokenizer."""
    return tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=False)


def filter_by_length(
    records: Iterable[dict[str, Any]],
    tokenizer_id: str,
    max_length: int,
) -> Iterator[dict[str, Any]]:
    """Yield record nếu số token sau apply_chat_template <= max_length."""
    tokenizer = get_tokenizer(tokenizer_id)
    for rec in records:
        text = render_chatml(tokenizer, rec.get("messages", []))
        ids = tokenizer(text, add_special_tokens=False).input_ids
        if len(ids) <= max_length:
            yield rec


def count_tokens(text: str, tokenizer_id: str) -> int:
    tokenizer = get_tokenizer(tokenizer_id)
    return len(tokenizer(text, add_special_tokens=False).input_ids)
