"""Validate dataset records theo từng format."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Literal

DatasetFormat = Literal["alpaca", "sharegpt", "chatml", "freeform_jsonl"]


@dataclass
class ValidationError(Exception):
    row: int
    field: str | None
    message: str

    def __str__(self) -> str:  # pragma: no cover
        loc = f"row={self.row}"
        if self.field:
            loc += f" field={self.field}"
        return f"[{loc}] {self.message}"


def _check_alpaca(rec: dict[str, Any], i: int) -> None:
    for f in ("instruction", "output"):
        if f not in rec or not isinstance(rec[f], str) or not rec[f].strip():
            raise ValidationError(i, f, f"thiếu hoặc rỗng trường '{f}'")


def _check_sharegpt(rec: dict[str, Any], i: int) -> None:
    convs = rec.get("conversations")
    if not isinstance(convs, list) or not convs:
        raise ValidationError(i, "conversations", "phải là list không rỗng")
    for j, turn in enumerate(convs):
        if not isinstance(turn, dict):
            raise ValidationError(i, f"conversations[{j}]", "phải là object")
        if "from" not in turn or "value" not in turn:
            raise ValidationError(i, f"conversations[{j}]", "thiếu 'from' hoặc 'value'")


def _check_chatml(rec: dict[str, Any], i: int) -> None:
    msgs = rec.get("messages")
    if not isinstance(msgs, list) or not msgs:
        raise ValidationError(i, "messages", "phải là list không rỗng")
    for j, m in enumerate(msgs):
        if not isinstance(m, dict):
            raise ValidationError(i, f"messages[{j}]", "phải là object")
        role = m.get("role")
        if role not in {"system", "user", "assistant", "tool"}:
            raise ValidationError(i, f"messages[{j}].role", f"role không hợp lệ: {role!r}")
        if not isinstance(m.get("content"), str):
            raise ValidationError(i, f"messages[{j}].content", "phải là string")


def _check_freeform(rec: dict[str, Any], i: int) -> None:
    if not isinstance(rec, dict) or not rec:
        raise ValidationError(i, None, "record phải là object không rỗng")


_VALIDATORS = {
    "alpaca": _check_alpaca,
    "sharegpt": _check_sharegpt,
    "chatml": _check_chatml,
    "freeform_jsonl": _check_freeform,
}


def validate_records(records: Iterable[dict[str, Any]], fmt: DatasetFormat) -> int:
    """Trả về số mẫu hợp lệ; raise `ValidationError` nếu phát hiện lỗi."""
    validator = _VALIDATORS.get(fmt)
    if not validator:
        raise ValueError(f"Format không hỗ trợ: {fmt}")

    n = 0
    for i, rec in enumerate(records):
        validator(rec, i)
        n += 1
    return n
