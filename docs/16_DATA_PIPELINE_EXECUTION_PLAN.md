# 16 — Data Pipeline Execution Plan

File này biến phần data trong `04` và `14` thành work plan cụ thể.

Mục tiêu:
- tạo dòng chảy dữ liệu rõ từ raw tới reviewed, rồi sang SFT và preference
- chốt metadata và QC để dataset không bị “đủ số lượng nhưng không dùng được”
- ưu tiên tốc độ vừa phải nhưng không hy sinh chất lượng đầu vào

---

## 1. Kết quả đầu ra của phase data

Phase này phải tạo ra:
- batch `100–300` sample reviewed đầu tiên
- split `train/val/test`
- `sft/*.jsonl`
- preference seed set nếu có đủ dữ liệu
- QC log đủ để biết lỗi dữ liệu nằm ở đâu

---

## 2. Pipeline chuẩn

Luồng dữ liệu canonical:

```text
raw -> anonymized -> reviewed -> sft/preference
```

Ý nghĩa:
- `raw`: dữ liệu thô, chưa dùng cho train
- `anonymized`: đã xóa PII
- `reviewed`: đã qua review nội dung, schema và tone
- `sft`: dữ liệu đã chuyển sang format `messages[]`
- `preference`: dữ liệu `prompt/chosen/rejected`

---

## 3. Metadata cần có cho mỗi sample

Mỗi sample ở `reviewed/` nên có metadata nội bộ tối thiểu:
- `sample_id`
- `source_type`
- `source_batch`
- `version`
- `split`
- `case_category`
- `review_status`

`source_type` chỉ dùng:
- `manual`
- `real`
- `synthetic_reviewed`

`case_category` nên dùng:
- `warm_positive`
- `ambiguous`
- `dry_low_effort`
- `reply_after_delay`
- `light_flirt`
- `overthinking`
- `avoid_overinvesting`
- `mixed_signals`

`review_status` nên dùng:
- `draft`
- `reviewed`
- `approved`
- `rejected`

---

## 4. Work plan theo bước

### Bước 1 — Chuẩn bị template

Tạo template reviewed sample gồm:
- input inference chuẩn
- analysis labels
- 3 options
- scores
- best option
- metadata nội bộ

Tạo thêm template QC log gồm:
- `sample_id`
- `reviewer`
- `issue_type`
- `severity`
- `notes`

### Bước 2 — Tạo batch manual đầu tiên

Mục tiêu batch đầu:
- `100–300` sample
- phủ đủ các nhóm case quan trọng
- ưu tiên naturalness hơn số lượng

Phân bổ khuyến nghị cho `200` sample đầu:
- `20%` ambiguous
- `15%` reply_after_delay
- `15%` dry_low_effort
- `15%` overthinking
- `10%` warm_positive
- `10%` avoid_overinvesting
- `10%` light_flirt
- `5%` mixed_signals

### Bước 3 — Ẩn danh và chuẩn hóa

Cho mọi sample có nguồn thật:
- thay toàn bộ PII bằng placeholder
- chuẩn hóa spacing
- giữ slang nếu slang có giá trị về style
- cắt còn đúng `10` tin nhắn gần nhất
- sắp `conversation_history` theo `cũ nhất -> mới nhất`

### Bước 4 — Review nội dung

Checklist review bắt buộc:
- đúng schema
- không lộ PII
- intent hợp lý
- mood_other không bị overclaim
- signal summary đủ thận trọng
- 3 options khác nhau vừa đủ
- best option không chọn theo kiểu “văn hay”

### Bước 5 — Chốt reviewed set

Chỉ sample có `review_status = approved` mới được đi tiếp sang:
- `data/sft/`
- `data/preference/`

### Bước 6 — Build SFT set

Từ reviewed set, tạo:
- `train.jsonl`
- `val.jsonl`
- `test.jsonl`

Theo mix:
- `60% full_task`
- `15% analysis_only`
- `15% generation_only`
- `10% ranking_only`

### Bước 7 — Build preference set

Chỉ build preference set từ sample đủ rõ chosen/rejected:
- chosen và rejected đều dùng được
- rejected không được quá tệ
- pair phải dạy được ranh giới tinh tế

---

## 5. QC policy

### QC theo lô

Mỗi `50–100` sample:
- lấy ngẫu nhiên `20` sample
- 1 người review chéo
- ghi lỗi vào QC log
- cập nhật guideline nếu cùng lỗi lặp lại

### Các lỗi QC chính

- `schema_error`
- `pii_leak`
- `overclaim`
- `robotic_reply`
- `option_similarity`
- `wrong_best_option`
- `bad_score_alignment`

---

## 6. Split policy

- split mặc định `80/10/10`
- test set phải khác train về tình huống và phrasing
- không để nhiều sample cùng template rơi vào cả train và test
- nếu sample thuộc cùng một hội thoại gốc, phải nằm cùng split

---

## 7. Acceptance criteria

Phase data được coi là xong khi:
- có reviewed set batch đầu tiên đủ `100–300` sample
- không còn PII trong reviewed set
- có đủ `train/val/test` cho SFT
- metadata provenance đầy đủ
- QC log chỉ ra được top lỗi chính
- có ít nhất một batch preference seed nếu chất lượng cho phép

---

## 8. Việc cần làm tiếp theo

Khi data phase xong:
- chạy `17_MODEL_TRAINING_AND_EVAL_EXECUTION_PLAN.md`

Nếu Android runtime đang được làm song song:
- chỉ cho phép app dùng mock data hoặc reviewed samples
- chưa dùng raw data làm demo
