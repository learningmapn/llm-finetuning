"""Chuyển dataset về dạng ChatML chuẩn `{messages:[{role,content}]}`."""

from __future__ import annotations

from typing import Any, Iterable, Iterator

DEFAULT_SYSTEM = "You are a helpful assistant."

_SHAREGPT_ROLE_MAP = {
    "human": "user",
    "user": "user",
    "gpt": "assistant",
    "assistant": "assistant",
    "system": "system",
    "tool": "tool",
}


def _alpaca_to_chatml(rec: dict[str, Any]) -> dict[str, Any]:
    instruction = rec.get("instruction", "").strip()
    inp = rec.get("input", "")
    if isinstance(inp, str) and inp.strip():
        user_content = f"{instruction}\n\n{inp.strip()}"
    else:
        user_content = instruction
    system = rec.get("system") or DEFAULT_SYSTEM
    return {
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user_content},
            {"role": "assistant", "content": rec.get("output", "")},
        ]
    }


def _sharegpt_to_chatml(rec: dict[str, Any]) -> dict[str, Any]:
    msgs: list[dict[str, str]] = []
    sys_seen = False
    for turn in rec.get("conversations", []):
        role = _SHAREGPT_ROLE_MAP.get(turn.get("from", "").lower(), "user")
        content = turn.get("value", "")
        if role == "system":
            sys_seen = True
        msgs.append({"role": role, "content": content})
    if not sys_seen:
        msgs.insert(0, {"role": "system", "content": DEFAULT_SYSTEM})
    return {"messages": msgs}


def _chatml_to_chatml(rec: dict[str, Any]) -> dict[str, Any]:
    msgs = list(rec.get("messages", []))
    if not msgs or msgs[0].get("role") != "system":
        msgs = [{"role": "system", "content": DEFAULT_SYSTEM}] + msgs
    return {"messages": msgs}


def _freeform_to_chatml(rec: dict[str, Any], mapping: dict[str, str] | None = None) -> dict[str, Any]:
    """Cho freeform: cần mapping {prompt_field, response_field} hoặc rec đã đúng schema."""
    if "messages" in rec:
        return _chatml_to_chatml(rec)
    mapping = mapping or {"prompt_field": "prompt", "response_field": "response"}
    p = rec.get(mapping["prompt_field"], "")
    r = rec.get(mapping["response_field"], "")
    return {
        "messages": [
            {"role": "system", "content": DEFAULT_SYSTEM},
            {"role": "user", "content": p},
            {"role": "assistant", "content": r},
        ]
    }


def to_chatml(
    records: Iterable[dict[str, Any]],
    fmt: str,
    *,
    freeform_mapping: dict[str, str] | None = None,
) -> Iterator[dict[str, Any]]:
    if fmt == "alpaca":
        for r in records:
            yield _alpaca_to_chatml(r)
    elif fmt == "sharegpt":
        for r in records:
            yield _sharegpt_to_chatml(r)
    elif fmt == "chatml":
        for r in records:
            yield _chatml_to_chatml(r)
    elif fmt == "freeform_jsonl":
        for r in records:
            yield _freeform_to_chatml(r, freeform_mapping)
    else:
        raise ValueError(f"Format không hỗ trợ: {fmt}")
