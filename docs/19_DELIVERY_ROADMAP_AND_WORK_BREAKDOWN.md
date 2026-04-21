# 19 — Delivery Roadmap And Work Breakdown

File này gom các plan từ `15` đến `18` thành một roadmap thực thi theo mốc.

Mục tiêu:
- biết làm gì trước, làm gì sau
- nhìn rõ critical path
- tránh việc nhiều phase chạy cùng lúc nhưng khóa nhau

---

## 1. Critical path

Critical path của dự án này là:

```text
repo bootstrap -> reviewed data -> baseline -> SFT -> GGUF export -> Android benchmark
```

Preference training không nằm trên critical path v1.

Nó chỉ mở khi:
- SFT đã ra chất lượng nền ổn
- ranking còn là bottleneck rõ ràng

---

## 2. Kế hoạch 4 mốc

### Mốc 1 — Repo ready

Mục tiêu:
- có repo triển khai thật
- có schema, prompt files, scripts entrypoints

Đầu ra bắt buộc:
- cây thư mục canonical
- schema files
- prompt files v1
- training configs khung

Nguồn chính:
- `15_REPO_BOOTSTRAP_AND_SCAFFOLDING_PLAN.md`

### Mốc 2 — Data and baseline ready

Mục tiêu:
- có reviewed set batch đầu
- có baseline đầy đủ

Đầu ra bắt buộc:
- `100–300` reviewed samples
- SFT split đầu tiên
- baseline raw outputs
- baseline summary
- error analysis summary

Nguồn chính:
- `16_DATA_PIPELINE_EXECUTION_PLAN.md`
- `17_MODEL_TRAINING_AND_EVAL_EXECUTION_PLAN.md`

### Mốc 3 — SFT model ready

Mục tiêu:
- có checkpoint SFT đủ tốt để deploy thử

Đầu ra bắt buộc:
- SFT run có version rõ
- eval so với baseline
- promoted checkpoint

Nguồn chính:
- `17_MODEL_TRAINING_AND_EVAL_EXECUTION_PLAN.md`

### Mốc 4 — On-device prototype ready

Mục tiêu:
- có model GGUF chạy được trên Android
- parse được output
- benchmark được trên thiết bị thật

Đầu ra bắt buộc:
- GGUF quant variants
- Android runtime logic
- benchmark summary
- fallback log examples

Nguồn chính:
- `18_ANDROID_RUNTIME_AND_INTEGRATION_PLAN.md`

---

## 3. Work breakdown theo tuần

### Tuần 1

- bootstrap repo
- dựng schema files
- dựng prompt files
- tạo reviewed sample templates
- bắt đầu batch manual đầu tiên

### Tuần 2

- đẩy reviewed set lên `100–300` sample
- chạy baseline
- làm error analysis
- build SFT dataset v1

### Tuần 3

- train SFT v1
- eval trên test set cố định
- sửa data/guideline nếu cần
- train lại nếu regression lớn

### Tuần 4

- export GGUF
- tích hợp runtime Android tối thiểu
- benchmark trên thiết bị thật
- quyết định quantization nào được promote

### Tuần 5 trở đi

- internal test
- log user feedback
- build preference pairs
- chỉ mở DPO/ORPO khi ranking còn là bottleneck

---

## 4. Làm gì song song được

Có thể làm song song:
- repo bootstrap và reviewed template design
- batch data đầu tiên và baseline harness
- Android runtime skeleton và training pipeline skeleton

Không nên làm song song:
- preference training trước khi xong eval SFT
- benchmark Android thật trước khi chốt parser/fallback
- mở rộng data synthetic lớn trước khi manual/reviewed tone đã ổn

---

## 5. Câu hỏi ra quyết định ở cuối mỗi mốc

### Sau mốc 1

- repo có còn chỗ nào chưa rõ source of truth không?
- schemas đã đủ để validator dùng chưa?

### Sau mốc 2

- lỗi lớn nhất hiện tại là data hay model?
- baseline prompt đã đủ ổn định để giữ cố định chưa?

### Sau mốc 3

- SFT đã đủ để lên Android thử chưa?
- ranking có còn là bottleneck thật không?

### Sau mốc 4

- latency có còn trong target không?
- parse fail và fallback có nằm trong mức chấp nhận được không?

---

## 6. Deliverables tối thiểu phải giữ

Theo mỗi mốc, luôn giữ:
- dataset version
- prompt version
- config version
- model/checkpoint version
- eval summary
- benchmark summary nếu có

Nếu thiếu một trong các thứ trên, mốc đó chưa được coi là đóng.

---

## 7. Kết luận

Nếu bám roadmap này, dự án sẽ đi theo một trục rõ:
- dựng repo
- làm data
- đo baseline
- train SFT
- chạy on-device
- rồi mới cân nhắc preference learning

Roadmap này giữ đúng tinh thần của toàn bộ bộ docs hiện tại:
- không nhảy bước
- không train mù
- không deploy mù
- không để runtime tự xử lý những chỗ mà schema và artifacts chưa khóa
