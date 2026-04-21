# 09 — Execution Checklist

## Mục tiêu
Checklist này để bạn triển khai tuần tự, tránh bị rối.

---

# Phase A — Chốt bài toán

## A1
Đọc và chốt `01_PRODUCT_TASK_SPEC.md`

- [ ] Chốt input
- [ ] Chốt output
- [ ] Chốt nguyên tắc an toàn
- [ ] Chốt definition of good output

## A2
Đọc và chốt `02_SCHEMA_AND_TAXONOMY.md`

- [ ] Chốt input schema
- [ ] Chốt output schema
- [ ] Chốt taxonomy
- [ ] Chốt scoring rubric
- [ ] Chốt công thức total score

## A3
Đọc và chốt `03_ANNOTATION_GUIDELINE.md`

- [ ] Chốt guideline cho annotator
- [ ] Chốt cách gán confidence
- [ ] Chốt cách viết signal summary
- [ ] Chốt cách tạo 3 options

---

# Phase B — Dữ liệu

## B1
Chuẩn bị cấu trúc thư mục dữ liệu

- [ ] `data/raw`
- [ ] `data/anonymized`
- [ ] `data/reviewed`
- [ ] `data/sft`
- [ ] `data/preference`

## B2
Tạo 100–300 sample đầu tiên

- [ ] đủ case warm
- [ ] đủ case ambiguous
- [ ] đủ case dry
- [ ] đủ case reply_after_delay
- [ ] đủ case overthinking
- [ ] đủ case playful nhẹ
- [ ] đủ case avoid_overinvesting

## B3
Review dữ liệu

- [ ] ẩn danh
- [ ] đúng schema
- [ ] không quá formal
- [ ] không quá bot
- [ ] 3 options khác nhau
- [ ] best option hợp lý

## B4
Chia train / val / test

- [ ] train
- [ ] val
- [ ] test
- [ ] test set không quá giống train

---

# Phase C — Baseline

## C1
Chạy model gốc

- [ ] build baseline prompt
- [ ] chạy trên 50–100 sample
- [ ] lưu output

## C2
Chấm baseline

- [ ] JSON validity
- [ ] analysis quality
- [ ] naturalness
- [ ] diversity
- [ ] ranking sanity
- [ ] overclaim

## C3
Viết lỗi chính

- [ ] top 10 lỗi lớn nhất
- [ ] lỗi format
- [ ] lỗi analysis
- [ ] lỗi generation
- [ ] lỗi ranking

---

# Phase D — SFT

## D1
Chuẩn bị dataset SFT

- [ ] JSONL đúng format
- [ ] messages format thống nhất
- [ ] system prompt rõ
- [ ] profile fields gọn

## D2
Chuẩn bị notebook train

- [ ] load model
- [ ] load dataset
- [ ] preprocess
- [ ] train
- [ ] validate
- [ ] save checkpoint

## D3
Train SFT v1

- [ ] log loss
- [ ] log dataset version
- [ ] log prompt version
- [ ] lưu sample outputs

## D4
Eval SFT v1

- [ ] so với baseline
- [ ] JSON tốt hơn
- [ ] naturalness tốt hơn
- [ ] overclaim không tăng
- [ ] ranking đỡ vô lý hơn

---

# Phase E — Preference training

## E1
Quyết định có cần hay chưa

- [ ] generation đã ổn chưa?
- [ ] ranking còn là bottleneck không?
- [ ] đã có chosen/rejected data chưa?

## E2
Chuẩn bị preference dataset

- [ ] prompt
- [ ] chosen
- [ ] rejected
- [ ] review chất lượng cặp

## E3
Train preference model

- [ ] chọn DPO hoặc ORPO
- [ ] chạy eval ranking
- [ ] so sánh với SFT

---

# Phase F — GGUF và Android

## F1
Export GGUF

- [ ] bản chất lượng
- [ ] bản cân bằng
- [ ] bản tốc độ

## F2
Benchmark

- [ ] load time
- [ ] first token
- [ ] end-to-end
- [ ] RAM
- [ ] nhiệt
- [ ] pin

## F3
Test output thật

- [ ] parse JSON
- [ ] fail-safe
- [ ] retry strategy
- [ ] fallback

---

# Phase G — Product loop

## G1
Internal test

- [ ] test trên nhiều tình huống
- [ ] log lỗi
- [ ] log case user thấy bot

## G2
Thu feedback

- [ ] option user chọn
- [ ] option user sửa
- [ ] option user bỏ qua

## G3
Cập nhật vòng sau

- [ ] sửa guideline
- [ ] thêm data
- [ ] train bản mới
- [ ] benchmark lại

---

# Câu hỏi ra quyết định quan trọng

Trước mỗi vòng train, tự hỏi:

- Dữ liệu có đủ tốt chưa?
- Lỗi lớn nhất hiện tại là gì?
- Tôi có đang dùng train để chữa lỗi dữ liệu không?
- Android benchmark có còn chấp nhận được không?
- Model có đang suy diễn quá đà về đối phương không?

---

# Trật tự làm việc khuyến nghị trong 7 ngày đầu

## Ngày 1
- chốt spec
- chốt schema
- chốt guideline

## Ngày 2
- tạo 30–50 sample đầu
- review tone

## Ngày 3
- tăng lên 100+ sample
- chạy baseline

## Ngày 4
- sửa schema/guideline nếu cần
- chuẩn bị dataset SFT

## Ngày 5
- train SFT v1

## Ngày 6
- eval lỗi
- sửa data

## Ngày 7
- train lại hoặc export thử GGUF benchmark

---

# Kết thúc checklist

Khi xong checklist này, bạn sẽ có:
- định nghĩa bài toán rõ ràng
- dataset có tổ chức
- baseline rõ
- model SFT đầu tiên
- hướng đi rõ cho preference và Android deploy
