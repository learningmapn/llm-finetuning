> 🇻🇳 **Tiếng Việt** (bản này) · [🇬🇧 English](en/01_requirements.md)

# Tài liệu yêu cầu — LLM Fine-tuning Platform

## 1. Mục tiêu

Xây dựng nền tảng fine-tuning Qwen2.5 (1.5B/3B) cho phép người dùng:
- Quản lý tập dữ liệu hướng dẫn (instruction datasets) qua web UI.
- Chạy fine-tuning QLoRA, theo dõi tiến trình real-time.
- Đăng ký, so sánh, xuất các adapter LoRA / checkpoint.
- Thử nghiệm inference với mô hình đã fine-tune ngay trên web.

## 2. Phạm vi

### Trong phạm vi
- Fine-tuning supervised (SFT) với QLoRA 4-bit.
- Hai backbone: `Qwen/Qwen2.5-1.5B-Instruct`, `Qwen/Qwen2.5-3B-Instruct`.
- Format dữ liệu: Alpaca, ShareGPT, ChatML, JSONL tự do (qua mapping).
- Web UI (dark theme) + REST API + WebSocket cho metrics.

### Ngoài phạm vi (giai đoạn này)
- Pretraining từ đầu, RLHF/DPO/PPO (sẽ là extension về sau).
- Distributed multi-node training; bản đầu tập trung single-GPU / CPU debug.
- Multi-tenant với RBAC phức tạp; chỉ token API đơn giản.

## 3. Yêu cầu chức năng

### 3.1 Quản lý dữ liệu (FR-DATA)
| ID | Mô tả | Ưu tiên |
|----|-------|---------|
| FR-DATA-01 | Upload file JSON/JSONL/CSV qua UI hoặc API | Cao |
| FR-DATA-02 | Validate schema theo format (Alpaca/ShareGPT/ChatML) | Cao |
| FR-DATA-03 | Hiển thị thống kê: số mẫu, độ dài token, phân phối | Cao |
| FR-DATA-04 | Preview mẫu, lọc theo từ khóa | Trung bình |
| FR-DATA-05 | Split train/eval theo tỉ lệ tuỳ chỉnh | Cao |
| FR-DATA-06 | Tokenize trước với tokenizer của model đích, lưu cache | Cao |
| FR-DATA-07 | Loại bỏ trùng lặp, lọc theo độ dài tối thiểu/tối đa | Trung bình |
| FR-DATA-08 | Xuất dataset đã xử lý ra disk (Arrow/Parquet) | Trung bình |

### 3.2 Training (FR-TRAIN)
| ID | Mô tả | Ưu tiên |
|----|-------|---------|
| FR-TRAIN-01 | Tạo training job từ UI/API với config YAML | Cao |
| FR-TRAIN-02 | Chọn backbone Qwen2.5-1.5B / 3B | Cao |
| FR-TRAIN-03 | Cấu hình LoRA (r, alpha, dropout, target_modules) | Cao |
| FR-TRAIN-04 | Cấu hình hyperparameters (lr, batch, epochs, scheduler, warmup, weight_decay) | Cao |
| FR-TRAIN-05 | Bật/tắt 4-bit quantization, gradient checkpointing, packing | Cao |
| FR-TRAIN-06 | Chạy job nền không block API; queue đơn giản | Cao |
| FR-TRAIN-07 | Hủy job đang chạy (graceful) | Cao |
| FR-TRAIN-08 | Resume từ checkpoint cuối | Trung bình |
| FR-TRAIN-09 | Auto-save checkpoint mỗi N step | Cao |
| FR-TRAIN-10 | Eval định kỳ trên tập validation | Cao |

### 3.3 Theo dõi (FR-MON)
| ID | Mô tả | Ưu tiên |
|----|-------|---------|
| FR-MON-01 | Stream loss/lr/grad_norm/throughput qua WebSocket | Cao |
| FR-MON-02 | Hiển thị biểu đồ real-time (chart line) | Cao |
| FR-MON-03 | Stream log stdout/stderr qua WebSocket | Cao |
| FR-MON-04 | Hiển thị GPU/CPU/RAM utilization | Trung bình |
| FR-MON-05 | Lịch sử các job, có thể xem lại metrics | Cao |

### 3.4 Mô hình (FR-MODEL)
| ID | Mô tả | Ưu tiên |
|----|-------|---------|
| FR-MODEL-01 | Liệt kê adapter đã fine-tune | Cao |
| FR-MODEL-02 | Xem thông tin: backbone, dataset, metrics, kích thước | Cao |
| FR-MODEL-03 | Inference test trực tiếp trên UI (chat box) | Cao |
| FR-MODEL-04 | Merge adapter vào base, xuất safetensors | Trung bình |
| FR-MODEL-05 | Xóa / archive adapter | Trung bình |

### 3.5 Hệ thống (FR-SYS)
| ID | Mô tả | Ưu tiên |
|----|-------|---------|
| FR-SYS-01 | Authentication bằng API token | Cao |
| FR-SYS-02 | Hiển thị thông số phần cứng / driver | Trung bình |
| FR-SYS-03 | Cấu hình HF cache directory, hf token | Cao |

## 4. Yêu cầu phi chức năng

### Hiệu năng
- API list endpoints < 200 ms với ≤ 10k record.
- WebSocket latency log push < 500 ms.
- Tokenize 10k mẫu trung bình ≤ 30 s trên Apple M-series / x86 modern.

### Khả năng mở rộng
- Tách `services/` rõ ràng để có thể chuyển queue sang Celery/Redis về sau.
- Plugin training: thêm DPO/ORPO bằng cách bổ sung trainer mới mà không sửa core.

### Bảo mật
- API token bắt buộc cho mọi endpoint trừ `/health`.
- Hash token trong DB; không log raw token.
- Whitelist mime-type và giới hạn dung lượng upload (mặc định 200 MB).

### Khả năng quan sát
- Structured JSON logging.
- Mỗi request có request-id; mỗi job có job-id, được nhúng vào tất cả log.

### Khả năng vận hành
- Backend chạy được trên macOS (MPS), Linux (CUDA), CPU-only (debug).
- Frontend build static, deploy được qua Nginx hoặc bất kỳ static host nào.

### Tính tương thích
- Python 3.10+ (3.10/3.11/3.12 verified).
- Node 18+.
- Trình duyệt: Chrome/Edge/Firefox/Safari mới nhất.

## 5. Người dùng mục tiêu (Personas)

- **ML Engineer**: cần fine-tune nhanh, theo dõi metrics, export adapter để serving.
- **Data Curator**: cần nhập/làm sạch dữ liệu, kiểm tra phân phối token.
- **Product Engineer**: cần thử nghiệm prompt với adapter, không quan tâm chi tiết training.

## 6. Tiêu chí nghiệm thu

1. Upload dataset Alpaca 1k mẫu → preview → split → tokenize không lỗi.
2. Chạy fine-tune Qwen2.5-1.5B QLoRA 50 step trên dataset trên, có loss giảm.
3. Web UI hiển thị biểu đồ loss real-time và log streaming.
4. Sau khi job xong, có thể vào Models → chat thử với adapter.
5. Toàn bộ tài liệu trong `/docs` được sinh đầy đủ.
