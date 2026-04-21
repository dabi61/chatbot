# 10 — Reference Notes

Tài liệu này chỉ để bạn ghi chú lại các điểm kỹ thuật quan trọng khi triển khai.

## Base model
- Qwen2.5-3B-Instruct
- ưu tiên vì kích thước vừa phải hơn cho local
- phù hợp instruction following và structured output

## Training
- bắt đầu bằng SFT
- chưa cần full fine-tune
- preference training chỉ làm sau khi generation đã ổn

## Deployment
- export GGUF
- benchmark thật trên Android
- đo cả latency, RAM, nhiệt, pin

## Kiến trúc app
- 1 model vật lý
- 2 pass logic
- parse JSON cẩn thận
- có fallback khi output lỗi
