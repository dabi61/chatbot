# 17 — Model Training And Eval Execution Plan

File này chuyển phần baseline, SFT và preference trong `05`, `06`, `07` thành một execution plan liền mạch.

Mục tiêu:
- không train mù
- không lẫn giữa lỗi data và lỗi model
- luôn có artifact đủ để so sánh giữa các vòng

---

## 1. Trật tự huấn luyện bắt buộc

Thứ tự chuẩn:
1. baseline
2. error analysis
3. SFT v1
4. offline eval
5. data/guideline fix nếu cần
6. SFT v2 nếu cần
7. preference training nếu và chỉ nếu ranking còn là bottleneck

Không được:
- nhảy thẳng vào DPO/ORPO khi generation còn yếu
- đổi prompt trong lúc so sánh cùng một baseline
- lấy benchmark Android làm thước đo duy nhất cho quality model

---

## 2. Baseline phase

### Mục tiêu

Đo base model gốc trước khi fine-tune.

### Inputs

- fixed baseline prompt
- fixed test set `50–100` sample
- fixed scoring sheet

### Outputs

- `baseline_eval_v1.csv`
- `baseline_eval_summary.md`
- `error_analysis_v1.md`
- thư mục raw outputs trong `runs/baseline/`

### Metrics phải ghi

- `json_valid`
- `analysis_score`
- `naturalness_score`
- `diversity_score`
- `ranking_score`
- `overclaim_flag`
- `notes`

### Acceptance của baseline phase

Phase baseline xong khi:
- có raw outputs được lưu
- có bảng chấm tay
- có top lỗi rõ ràng
- biết lỗi chính nằm ở format, analysis, generation hay ranking

---

## 3. SFT phase

### Mục tiêu

Làm cho model:
- đúng task
- đúng format
- đúng phong cách
- ít overclaim hơn baseline

### Cách train khuyến nghị

- dùng Unsloth
- bắt đầu bằng adapter-based fine-tuning
- ưu tiên QLoRA/LoRA để iteration nhanh
- giữ system prompt rõ và cố định theo version
- execution target mặc định là `Google Colab Pro`

### Môi trường train khuyến nghị

- dùng Colab Pro làm nơi chạy chính cho SFT và preference
- repo local giữ source of truth cho datasets, prompts và configs
- artifacts của Colab phải được lưu ra Drive rồi đồng bộ summary quan trọng về repo local

### Dataset mix

- `60% full_task`
- `15% analysis_only`
- `15% generation_only`
- `10% ranking_only`

### Artifacts phải có

Trong mỗi run SFT:
- training config
- dataset version
- prompt version
- model version
- checkpoint id
- train/val loss
- sample outputs
- offline eval summary

### Checkpoint selection

Chọn checkpoint theo thứ tự ưu tiên:
1. không vỡ format
2. naturalness tốt hơn
3. overclaim không tăng
4. ranking không tệ hơn rõ rệt

Không chọn checkpoint chỉ vì val loss thấp nếu sample outputs nhìn bot-like hơn.

---

## 4. Eval sau SFT

### Phải chạy lại

Dùng lại cùng test set của baseline.

### Phải so sánh

- JSON validity
- analysis quality
- naturalness
- option diversity
- ranking sanity
- overclaim

### Câu hỏi bắt buộc sau eval

- model đã bớt bot hơn chưa?
- 3 options có khác nhau hơn chưa?
- best option đã hợp lý hơn chưa?
- lỗi lớn nhất còn lại là gì?

### Khi nào SFT được coi là đủ

SFT đủ để sang phase deploy thử nếu:
- final output parse ổn định hơn baseline
- naturalness tăng rõ
- overclaim giữ thấp
- ranking không còn vô lý thường xuyên

---

## 5. Preference phase

### Chỉ mở phase này khi

- generation đã ổn
- format đã ổn
- lỗi chính còn lại là chọn sai hoặc ưu tiên câu “đẹp” hơn câu hợp user

### Inputs

- chosen/rejected pairs chất lượng cao
- prompt format cố định
- benchmark ranking từ bản SFT tốt nhất

### Outputs

- preference training run
- eval so sánh với SFT
- summary về:
  - best option accuracy
  - score consistency
  - human preference win rate
  - naturalness delta
  - overclaim delta

### Rule

- nếu preference training làm reply cứng hơn, phải xem đó là regression
- nếu win rate tăng nhưng naturalness tụt mạnh, không promote model đó

---

## 6. Run management

Tên run khuyến nghị:
- `YYYYMMDD_baseline_v1`
- `YYYYMMDD_sft_v1`
- `YYYYMMDD_sft_v2`
- `YYYYMMDD_preference_v1`

Mỗi run phải có file manifest tóm tắt:
- mục tiêu run
- input datasets
- prompt version
- config version
- checkpoint promoted
- lý do promote

---

## 7. Acceptance criteria

Training/eval phase được coi là quản lý đúng khi:
- mọi run đều truy được dataset/prompt/config version
- có raw outputs và summary cho baseline và SFT
- quyết định promote model dựa trên eval thật, không chỉ dựa vào loss
- preference training chỉ được mở khi gate đã qua

---

## 8. Việc cần làm tiếp theo

Khi có checkpoint SFT đủ tốt:
- sang `18_ANDROID_RUNTIME_AND_INTEGRATION_PLAN.md`

Nếu quality vẫn không ổn:
- quay lại `16_DATA_PIPELINE_EXECUTION_PLAN.md`
- sửa dataset và guideline trước khi train thêm
