"""Serve in-app documentation từ thư mục docs/ ở project root.

Chỉ expose subset hợp lý cho web UI (bỏ requirements/installation vì
người dùng đã đọc trước khi UI chạy).
"""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException, Query

from .deps import Auth

router = APIRouter(prefix="/docs", tags=["docs"], dependencies=[Auth])


# Project root (= parent của backend/)
_DOCS_ROOT = Path(__file__).resolve().parents[3] / "docs"


# slug → {file, title_vi, title_en, icon, order}
_CATALOG: dict[str, dict[str, str | int]] = {
    "user_guide": {
        "file": "04_user_guide.md",
        "title_vi": "Hướng dẫn sử dụng",
        "title_en": "User guide",
        "icon": "📘",
        "order": 1,
    },
    "training_guide": {
        "file": "06_training_guide.md",
        "title_vi": "Hướng dẫn training (QLoRA)",
        "title_en": "Training guide (QLoRA)",
        "icon": "🎓",
        "order": 2,
    },
    "terminal_training": {
        "file": "07_terminal_training.md",
        "title_vi": "Training qua terminal",
        "title_en": "Terminal training",
        "icon": "💻",
        "order": 3,
    },
    "api_reference": {
        "file": "05_api_reference.md",
        "title_vi": "Tham chiếu API",
        "title_en": "API reference",
        "icon": "🔌",
        "order": 4,
    },
    "architecture": {
        "file": "02_architecture.md",
        "title_vi": "Kiến trúc hệ thống",
        "title_en": "System architecture",
        "icon": "🏗️",
        "order": 5,
    },
}


def _resolve_path(filename: str, lang: str) -> Path:
    """Lấy path file theo lang. VI ở docs/, EN ở docs/en/."""
    base = _DOCS_ROOT if lang == "vi" else _DOCS_ROOT / "en"
    return base / filename


@router.get("/list")
async def list_docs(lang: str = Query("vi", pattern="^(vi|en)$")) -> dict:
    items = []
    for slug, meta in sorted(_CATALOG.items(), key=lambda kv: kv[1]["order"]):
        path = _resolve_path(meta["file"], lang)  # type: ignore[arg-type]
        title = meta["title_vi"] if lang == "vi" else meta["title_en"]
        items.append(
            {
                "slug": slug,
                "title": title,
                "icon": meta["icon"],
                "available": path.exists(),
                "available_langs": [
                    l for l in ("vi", "en") if _resolve_path(meta["file"], l).exists()  # type: ignore[arg-type]
                ],
            }
        )
    return {"lang": lang, "items": items}


@router.get("/{slug}")
async def get_doc(slug: str, lang: str = Query("vi", pattern="^(vi|en)$")) -> dict:
    meta = _CATALOG.get(slug)
    if meta is None:
        raise HTTPException(404, detail=f"Unknown doc slug: {slug}")

    path = _resolve_path(meta["file"], lang)  # type: ignore[arg-type]
    if not path.exists():
        # fallback ngược lại nếu không có lang đó
        fallback = "vi" if lang == "en" else "en"
        path = _resolve_path(meta["file"], fallback)  # type: ignore[arg-type]
        if not path.exists():
            raise HTTPException(404, detail="Doc file not found")
        actual_lang = fallback
    else:
        actual_lang = lang

    text = path.read_text(encoding="utf-8")
    # Strip header switcher line (dòng "> 🇻🇳 ..." hoặc "> [🇻🇳 ...](...)")
    lines = text.splitlines()
    if lines and lines[0].startswith("> ") and ("🇻🇳" in lines[0] or "🇬🇧" in lines[0]):
        # bỏ dòng này + dòng trống ngay sau
        text = "\n".join(lines[1:]).lstrip("\n")

    return {
        "slug": slug,
        "lang": actual_lang,
        "requested_lang": lang,
        "title": meta["title_vi"] if actual_lang == "vi" else meta["title_en"],
        "icon": meta["icon"],
        "content": text,
        "available_langs": [
            l for l in ("vi", "en") if _resolve_path(meta["file"], l).exists()  # type: ignore[arg-type]
        ],
    }
