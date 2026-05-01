"""Custom callback đẩy event qua một queue (multiprocessing.Queue) cho parent.

Lazy-import transformers để module này có thể import được trên môi trường không có
torch/transformers (vd: backend chỉ dùng API quản lý dữ liệu).
"""

from __future__ import annotations

import time
from typing import Any


def make_streaming_callback(event_queue: Any, total_steps_estimate: int | None = None):
    """Tạo callback object — gọi trong worker process (sau khi đã import transformers)."""
    from transformers.trainer_callback import TrainerCallback, TrainerControl, TrainerState
    from transformers.training_args import TrainingArguments

    class StreamingCallback(TrainerCallback):
        """Đẩy log/metric/state ra `event_queue` (multiprocessing.Queue).

        Format event:
          {"type": "metric", "step": int, "loss": float, "lr": float,
           "grad_norm": float, "throughput": float, "ts": float}
          {"type": "eval", "step": int, "eval_loss": float, "ts": float}
          {"type": "status", "status": "running", "current_step": int, "total_steps": int, "ts": float}
          {"type": "log", "level": "info", "message": str, "ts": float}
        """

        def __init__(self, q: Any, total_steps: int | None = None) -> None:
            self.q = q
            self._last_ts: float | None = None
            self._last_step: int | None = None
            self.total_steps_estimate = total_steps

        def _put(self, event: dict[str, Any]) -> None:
            try:
                event.setdefault("ts", time.time())
                self.q.put_nowait(event)
            except Exception:
                pass

        def on_train_begin(self, args: TrainingArguments, state: TrainerState, control: TrainerControl, **kwargs):
            self._put(
                {
                    "type": "status",
                    "status": "running",
                    "current_step": state.global_step,
                    "total_steps": int(state.max_steps) if state.max_steps > 0 else (self.total_steps_estimate or 0),
                }
            )
            self._put({"type": "log", "level": "info", "message": "Training bắt đầu."})

        def on_log(self, args: TrainingArguments, state: TrainerState, control: TrainerControl, logs=None, **kwargs):
            if not logs:
                return
            now = time.time()
            throughput = None
            if self._last_ts is not None and self._last_step is not None and state.global_step > self._last_step:
                dt = max(1e-6, now - self._last_ts)
                throughput = (state.global_step - self._last_step) / dt
            self._last_ts = now
            self._last_step = state.global_step

            if "loss" in logs:
                self._put(
                    {
                        "type": "metric",
                        "step": state.global_step,
                        "loss": float(logs.get("loss", 0.0)),
                        "lr": float(logs.get("learning_rate", 0.0)),
                        "grad_norm": float(logs.get("grad_norm", 0.0)) if "grad_norm" in logs else None,
                        "throughput": throughput,
                    }
                )
            if "eval_loss" in logs:
                self._put(
                    {
                        "type": "eval",
                        "step": state.global_step,
                        "eval_loss": float(logs["eval_loss"]),
                    }
                )

        def on_save(self, args: TrainingArguments, state: TrainerState, control: TrainerControl, **kwargs):
            self._put(
                {
                    "type": "log",
                    "level": "info",
                    "message": f"Đã lưu checkpoint tại step {state.global_step}.",
                }
            )

        def on_train_end(self, args: TrainingArguments, state: TrainerState, control: TrainerControl, **kwargs):
            self._put({"type": "log", "level": "info", "message": "Training kết thúc."})

    return StreamingCallback(event_queue, total_steps_estimate)
