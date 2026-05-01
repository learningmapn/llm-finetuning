> 🇻🇳 **Tiếng Việt** (bản này) · [🇬🇧 English](en/04_user_guide.md)

# Hướng dẫn sử dụng

## 1. Đăng nhập

Mở `http://localhost:5173`, nhập API token (đặt trong `.env` của backend, biến `APP_API_TOKEN`). Token được lưu cục bộ trong `localStorage` và đính kèm vào mọi request.

## 2. Dashboard

Tổng quan các chỉ số: số dataset, số job đang chạy, số adapter, biểu đồ loss của job đang chạy gần nhất, log mới nhất.

## 3. Quản lý dataset

### 3.1 Tải dữ liệu

`Datasets → New dataset`:
- **Name**: tên gợi nhớ.
- **Format**: `alpaca`, `sharegpt`, `chatml`, `freeform_jsonl`.
- **File**: kéo thả `.json`, `.jsonl`, hoặc `.csv` (≤ 200 MB).
- **Notes**: ghi chú nguồn dữ liệu.

Sau khi upload:
- Backend tự validate schema, tính số mẫu, độ dài token trung bình/95th.
- Nếu lỗi schema, UI báo dòng vi phạm và cho phép tải lại.

### 3.2 Xử lý dataset

Tại trang chi tiết dataset:
1. Chọn **Tokenizer** (= base model dự định fine-tune).
2. Đặt **Max length** (mặc định 2048).
3. Đặt **Train/Eval split** (vd. 95/5).
4. Bấm **Process**. Hệ thống tạo ra `DatasetVersion` mới (đã tokenize) — đây là input của training job.

> Có thể tạo nhiều `DatasetVersion` cho cùng 1 dataset (vd. so sánh max_length 1024 vs 2048).

### 3.3 Preview & thống kê

Tab **Preview** cho phép xem các mẫu, tìm kiếm theo từ khóa. Tab **Stats** hiển thị histogram độ dài token, top user-roles (với ShareGPT), tỉ lệ trùng lặp.

## 4. Tạo training job

`Training → New job`:

| Trường | Mô tả |
|---|---|
| Name | Tên gợi nhớ |
| Base model | `Qwen/Qwen2.5-1.5B-Instruct` hoặc `3B-Instruct` |
| Dataset version | Bản đã tokenize |
| LoRA config | r, alpha, dropout, target_modules |
| Training | epochs, lr, batch_size, grad_accum, warmup_ratio, weight_decay |
| Optimizations | quantize_4bit, gradient_checkpointing, packing, bf16/fp16 |
| Eval | eval_steps, save_steps |
| Notes | ghi chú |

Bấm **Start**: job vào hàng đợi. Trang chi tiết job mở ra ngay với:
- **Status badge**: queued / running / completed / failed / cancelled.
- **Loss chart** (real-time, smoothed).
- **LR chart**, **Grad norm**.
- **Throughput**: tokens/sec, samples/sec.
- **Log stream**: thay thế cho việc theo dõi terminal.

## 5. Hủy / Resume

- **Cancel**: gửi tín hiệu graceful. Worker dừng sau step hiện tại, lưu adapter cuối.
- **Resume**: tạo job mới từ job cũ, chọn `resume_from=<checkpoint>`.

## 6. Mô hình & Playground

Sau khi job hoàn thành, một `Adapter` được đăng ký tại `Models`.

Tại **Playground**:
1. Chọn adapter.
2. Nhập system prompt và user message.
3. Hệ thống load base + apply adapter, sinh phản hồi.
4. Tham số: temperature, top_p, max_new_tokens.

> Playground dùng cho test nhanh; production serving nên dùng vLLM/TGI riêng.

## 7. Mẹo sử dụng

- Bắt đầu với dataset 500–1000 mẫu để verify pipeline trước khi train full.
- Với 1 GPU 12 GB và Qwen2.5-3B: `batch=1`, `grad_accum=16`, `max_len=1024`, `4bit=true`.
- Theo dõi `eval_loss` thay vì `train_loss` để tránh overfit.
- Lưu adapter có ý nghĩa với cặp `(base_model, dataset_version, lr, epochs)` — tên gợi nhớ giúp so sánh.

## 8. Hotkeys

| Phím | Hành động |
|---|---|
| `g d` | Vào Datasets |
| `g t` | Vào Training |
| `g m` | Vào Models |
| `?` | Hiển thị hotkeys |
