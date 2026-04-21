# 15 — Repo Bootstrap And Scaffolding Plan

File này chuyển bộ spec hiện có thành một repo làm việc thật.

Mục tiêu của file này:
- dựng khung repo để team bắt đầu làm mà không phải tự nghĩ cấu trúc
- tách rõ phần docs, data, config, scripts, notebook, runtime và artifacts
- khóa thứ tự bootstrap để không lẫn giữa “viết spec” và “bắt đầu build”

---

## 1. Kết quả đầu ra của phase này

Sau phase bootstrap, bạn phải có:
- một repo triển khai thật
- cây thư mục canonical
- các file schema và prompt version đầu tiên
- các script khung cho data, eval và inference validation
- chỗ lưu artifacts rõ ràng cho train và benchmark

Phase này **chưa** cần:
- model tốt
- Android app hoàn chỉnh
- benchmark cuối cùng

Phase này chỉ cần làm cho repo đủ sẵn sàng để các phase data, training và runtime bắt đầu.

---

## 2. Cấu trúc repo khuyến nghị

```text
dating-assistant-model/
├── docs/
│   ├── 00_README_START_HERE.md
│   ├── ...
│   ├── 14_MASTER_IMPLEMENTATION_BRIEF.md
│   ├── 15_REPO_BOOTSTRAP_AND_SCAFFOLDING_PLAN.md
│   ├── 16_DATA_PIPELINE_EXECUTION_PLAN.md
│   ├── 17_MODEL_TRAINING_AND_EVAL_EXECUTION_PLAN.md
│   ├── 18_ANDROID_RUNTIME_AND_INTEGRATION_PLAN.md
│   └── 19_DELIVERY_ROADMAP_AND_WORK_BREAKDOWN.md
├── configs/
│   ├── schemas/
│   ├── prompts/
│   ├── training/
│   └── android/
├── data/
│   ├── raw/
│   ├── anonymized/
│   ├── reviewed/
│   ├── sft/
│   └── preference/
├── scripts/
│   ├── data/
│   ├── eval/
│   ├── inference/
│   └── export/
├── notebooks/
├── runs/
│   ├── baseline/
│   ├── sft/
│   ├── preference/
│   └── benchmark/
├── exports/
├── android_runtime/
└── tests/
```

---

## 3. Những thứ phải tạo ngay

### 3.1 Schemas

Tạo trong `configs/schemas/`:
- `inference_input.schema.json`
- `pass_1_output.schema.json`
- `pass_2_output.schema.json`
- `final_output.schema.json`
- `reviewed_sample.schema.json`
- `sft_record.schema.json`
- `preference_record.schema.json`

### 3.2 Prompts

Tạo trong `configs/prompts/`:
- `baseline_v1.txt`
- `pass_1_v1.txt`
- `pass_2_v1.txt`
- `reformat_json_v1.txt`

Rule:
- prompt phải có version ngay từ đầu
- không lưu prompt inline trong notebook nếu có thể tránh được

### 3.3 Training configs

Tạo trong `configs/training/`:
- `sft_v1.yaml`
- `sft_v2.yaml`
- `preference_v1.yaml`

Không cần chốt hyperparameter quá nhiều ở phase bootstrap, nhưng phải có chỗ chứa config versioned.

### 3.4 Script entrypoints

Tạo trong `scripts/` các entrypoint khung:
- `data/build_review_queue.py`
- `data/build_sft_dataset.py`
- `data/build_preference_dataset.py`
- `eval/run_baseline.py`
- `eval/score_outputs.py`
- `inference/validate_json_output.py`
- `inference/merge_pass_outputs.py`
- `export/export_gguf.py`

Mục tiêu:
- thống nhất chỗ đặt lệnh
- để các phase sau chỉ việc điền logic

---

## 4. Trật tự bootstrap khuyến nghị

### Bước 1
Di chuyển toàn bộ bộ docs hiện tại vào thư mục `docs/` của repo triển khai thật.

### Bước 2
Tạo cây thư mục canonical ở phần `configs/`, `data/`, `scripts/`, `runs/`, `exports/`, `tests/`.

### Bước 3
Tạo các file schema JSON từ `14_MASTER_IMPLEMENTATION_BRIEF.md`.

### Bước 4
Tạo prompt files version `v1`.

### Bước 5
Tạo script entrypoints rỗng nhưng có CLI shape rõ.

### Bước 6
Tạo README của repo triển khai để giải thích:
- repo này dùng bộ docs nào làm source of truth
- chạy data pipeline từ đâu
- lưu artifacts ở đâu

---

## 5. Quy tắc đặt tên và versioning

- schema: `*_v1` chỉ dùng nếu wire shape thay đổi rõ; còn không thì giữ tên canonical và track version qua git hoặc metadata
- prompt: luôn có version trong tên file
- training config: luôn có version trong tên file
- run directory: dùng format `YYYYMMDD_<stage>_<version>`
- export directory: dùng format `modelname_<stage>_<quant>`

---

## 6. Acceptance criteria

Bootstrap phase được coi là xong khi:
- repo có đủ cây thư mục canonical
- có đủ các schema files
- có đủ các prompt files v1
- có đủ các script entrypoints khung
- README repo triển khai giải thích đúng source of truth
- không còn chỗ nào team phải hỏi “để file này ở đâu?”

---

## 7. Lỗi thường gặp ở phase bootstrap

- nhét prompt vào notebook rồi mất versioning
- để schema nằm rải rác ở nhiều chỗ
- để docs nói một kiểu, scripts lại đọc một kiểu
- trộn artifacts với source files
- dựng app runtime trước khi validator và schema xong

---

## 8. Việc cần làm tiếp theo

Sau khi bootstrap repo xong, mở tiếp:
- `16_DATA_PIPELINE_EXECUTION_PLAN.md`
- `17_MODEL_TRAINING_AND_EVAL_EXECUTION_PLAN.md`
- `18_ANDROID_RUNTIME_AND_INTEGRATION_PLAN.md`

Nếu phải chọn thứ tự thực thi ngay sau bootstrap:
1. data pipeline
2. baseline + SFT
3. Android runtime
