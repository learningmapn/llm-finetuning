"""Thống kê dataset (độ dài, role distribution, duplicate)."""

from __future__ import annotations

from statistics import mean, median
from typing import Any, Iterable


def _approx_token_count(text: str) -> int:
    """Ước lượng số token nhanh (≈ 0.75 từ + 1 ký tự đặc biệt). Dùng tạm trước khi
    tokenize thật. Nếu cần chính xác, gọi tokenizer ở bước process."""
    if not text:
        return 0
    words = text.split()
    return max(1, int(len(words) / 0.75))


def compute_stats(records: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Records ở format ChatML chuẩn."""
    n = 0
    user_lens: list[int] = []
    asst_lens: list[int] = []
    sys_lens: list[int] = []
    total_lens: list[int] = []
    role_counter: dict[str, int] = {}
    seen_hashes: set[int] = set()
    duplicates = 0

    for rec in records:
        n += 1
        msgs = rec.get("messages", [])
        joined = []
        for m in msgs:
            role = m.get("role", "?")
            content = m.get("content", "") or ""
            tok = _approx_token_count(content)
            role_counter[role] = role_counter.get(role, 0) + 1
            if role == "user":
                user_lens.append(tok)
            elif role == "assistant":
                asst_lens.append(tok)
            elif role == "system":
                sys_lens.append(tok)
            joined.append(content)
        total = sum(_approx_token_count(c) for c in joined)
        total_lens.append(total)
        h = hash("".join(joined))
        if h in seen_hashes:
            duplicates += 1
        else:
            seen_hashes.add(h)

    def _summary(xs: list[int]) -> dict[str, float]:
        if not xs:
            return {"count": 0, "min": 0, "max": 0, "mean": 0.0, "median": 0.0, "p95": 0}
        s = sorted(xs)
        idx95 = max(0, int(len(s) * 0.95) - 1)
        return {
            "count": len(s),
            "min": s[0],
            "max": s[-1],
            "mean": round(mean(s), 2),
            "median": round(median(s), 2),
            "p95": s[idx95],
        }

    return {
        "num_samples": n,
        "duplicates": duplicates,
        "role_distribution": role_counter,
        "user_tokens": _summary(user_lens),
        "assistant_tokens": _summary(asst_lens),
        "system_tokens": _summary(sys_lens),
        "total_tokens_per_sample": _summary(total_lens),
        "estimated_total_tokens": sum(total_lens),
    }
