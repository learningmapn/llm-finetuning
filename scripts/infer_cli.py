"""CLI inference với adapter đã fine-tune — chạy chat trong terminal.

USAGE
    # Mode tương tác (REPL chat)
    python scripts/infer_cli.py outputs/adapters/job_1

    # Mode 1-shot (in & ra)
    python scripts/infer_cli.py outputs/adapters/job_1 --prompt "Định nghĩa fine-tuning."

    # Override sampling
    python scripts/infer_cli.py outputs/adapters/job_1 --temperature 0.3 --max-new-tokens 128

OPTIONS
    adapter_dir         Thư mục chứa adapter LoRA (đã có training_meta.json hoặc adapter_config.json)
    --base-model ID     Base model (override khi không có training_meta.json)
    --prompt TEXT       1-shot mode: chỉ inference 1 lần rồi thoát
    --system TEXT       System prompt (mặc định: trợ lý hữu ích)
    --temperature F     0.0-1.5 (mặc định 0.7)
    --top-p F           0.0-1.0 (mặc định 0.9)
    --max-new-tokens N  (mặc định 256)
    --no-adapter        Chỉ chạy base model, không apply adapter (dùng để so sánh)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))


class C:
    R = "\033[0m"; BOLD = "\033[1m"; DIM = "\033[2m"
    BLUE = "\033[34m"; CYAN = "\033[36m"; GREEN = "\033[32m"
    YELLOW = "\033[33m"; GREY = "\033[90m"


def _color(text: str, code: str) -> str:
    return f"{code}{text}{C.R}" if sys.stdout.isatty() else text


def _resolve_base_model(adapter_dir: Path) -> str | None:
    # Ưu tiên training_meta.json
    meta = adapter_dir / "training_meta.json"
    if meta.exists():
        try:
            return json.loads(meta.read_text())["base_model"]
        except Exception:
            pass
    # Fallback: adapter_config.json (PEFT)
    cfg = adapter_dir / "adapter_config.json"
    if cfg.exists():
        try:
            return json.loads(cfg.read_text()).get("base_model_name_or_path")
        except Exception:
            pass
    return None


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Chat với adapter LoRA đã fine-tune (interactive REPL hoặc 1-shot).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "VÍ DỤ:\n"
            "  python scripts/infer_cli.py outputs/adapters/job_1\n"
            "  python scripts/infer_cli.py outputs/adapters/job_1 --prompt 'Tóm tắt QLoRA.'\n"
        ),
    )
    parser.add_argument("adapter_dir", help="Đường dẫn thư mục adapter")
    parser.add_argument("--base-model", default=None, help="Base model HF id (override auto-detect)")
    parser.add_argument("--prompt", default=None, help="1-shot mode")
    parser.add_argument("--system", default="Bạn là trợ lý hữu ích, trả lời ngắn gọn, súc tích.")
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--top-p", type=float, default=0.9)
    parser.add_argument("--max-new-tokens", type=int, default=256)
    parser.add_argument("--repetition-penalty", type=float, default=1.05)
    parser.add_argument("--no-adapter", action="store_true",
                        help="Chỉ chạy base model (so sánh trước/sau fine-tune)")
    args = parser.parse_args()

    adapter_dir = Path(args.adapter_dir).resolve()
    if not args.no_adapter and not adapter_dir.exists():
        print(_color(f"ERROR: Không tìm thấy adapter dir: {adapter_dir}", C.YELLOW), file=sys.stderr)
        return 2

    base_model = args.base_model or _resolve_base_model(adapter_dir)
    if base_model is None:
        print(_color(
            "ERROR: Không xác định được base_model. Truyền --base-model hoặc đảm bảo "
            "adapter_dir có training_meta.json/adapter_config.json.",
            C.YELLOW,
        ), file=sys.stderr)
        return 2

    print(_color(f"Base model : {base_model}", C.CYAN))
    if args.no_adapter:
        print(_color("Adapter    : (none — base model only)", C.GREY))
    else:
        print(_color(f"Adapter    : {adapter_dir}", C.CYAN))
    print(_color("Loading…   (lần đầu sẽ download model nếu chưa có cache)", C.GREY))

    # Lazy import để --help không phải tải torch
    from app.training.inference import generate

    def call(messages: list[dict]) -> dict:
        return generate(
            base_model,
            None if args.no_adapter else str(adapter_dir),
            messages,
            temperature=args.temperature,
            top_p=args.top_p,
            max_new_tokens=args.max_new_tokens,
            repetition_penalty=args.repetition_penalty,
        )

    # 1-shot mode
    if args.prompt:
        msgs = [
            {"role": "system", "content": args.system},
            {"role": "user", "content": args.prompt},
        ]
        out = call(msgs)
        print(_color("\n=== Response ===", C.GREEN + C.BOLD))
        print(out["response"])
        return 0

    # REPL mode
    print(_color(
        "\nInteractive chat. Lệnh: /reset (xóa lịch sử), /system <text> (đổi system), /quit.",
        C.GREY,
    ))
    history: list[dict] = []
    while True:
        try:
            user = input(_color("\n> ", C.BOLD)).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not user:
            continue
        if user in ("/quit", "/exit", ":q"):
            break
        if user == "/reset":
            history = []
            print(_color("(cleared)", C.GREY))
            continue
        if user.startswith("/system "):
            args.system = user[len("/system "):].strip()
            history = []
            print(_color(f"(system updated, history cleared)", C.GREY))
            continue

        history.append({"role": "user", "content": user})
        msgs = [{"role": "system", "content": args.system}] + history
        try:
            out = call(msgs)
        except Exception as e:
            print(_color(f"ERROR: {e}", C.YELLOW))
            history.pop()
            continue
        resp = out["response"]
        history.append({"role": "assistant", "content": resp})
        print(_color("\n" + resp, C.GREEN))

    print(_color("\nGoodbye.", C.GREY))
    return 0


if __name__ == "__main__":
    sys.exit(main())
