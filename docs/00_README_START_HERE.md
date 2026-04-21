# Dating Assistant Local Model Plan — Bắt đầu từ đây

Bộ tài liệu này được viết cho bài toán:

- **Input**: 10 tin nhắn gần nhất + thông tin user
- **Output**:
  - phân tích intent
  - phân tích mood của user
  - phân tích mood/tín hiệu của đối phương
  - phân tích style nói chuyện của user
  - phân tích style nói chuyện của đối phương
  - sinh 3 câu trả lời
  - chấm điểm từng câu trả lời
  - chọn best option
- **Use case**: dating assistant
- **Target**: Android local inference, model khoảng 3B, GGUF, độ trễ mục tiêu 2–3 giây

## Cách dùng bộ tài liệu này

Làm đúng thứ tự sau:

1. `01_PRODUCT_TASK_SPEC.md`
2. `02_SCHEMA_AND_TAXONOMY.md`
3. `03_ANNOTATION_GUIDELINE.md`
4. `04_DATA_COLLECTION_AND_CURATION.md`
5. `05_BASELINE_AND_EVAL_PLAN.md`
6. `06_SFT_WITH_UNSLOTH.md`
7. `07_PREFERENCE_TRAINING_DPO_OR_ORPO.md`
8. `08_GGUF_AND_ANDROID_DEPLOYMENT.md`
9. `09_EXECUTION_CHECKLIST.md`

## Mục tiêu của từng file

### 01_PRODUCT_TASK_SPEC.md
Chốt bài toán sản phẩm và hành vi mong muốn của model.

### 02_SCHEMA_AND_TAXONOMY.md
Chốt format dữ liệu, format output, và bộ label.

### 03_ANNOTATION_GUIDELINE.md
Quy định cách gán nhãn để dữ liệu nhất quán.

### 04_DATA_COLLECTION_AND_CURATION.md
Cách thu thập, lọc, ẩn danh và chuẩn hóa dữ liệu.

### 05_BASELINE_AND_EVAL_PLAN.md
Cách đo base model trước khi fine-tune và cách đánh giá sau train.

### 06_SFT_WITH_UNSLOTH.md
Kế hoạch huấn luyện SFT bằng Unsloth từng bước.

### 07_PREFERENCE_TRAINING_DPO_OR_ORPO.md
Khi nào cần preference training và cách chuẩn bị dataset chosen/rejected.

### 08_GGUF_AND_ANDROID_DEPLOYMENT.md
Cách export GGUF, benchmark, và tích hợp Android local.

### 09_EXECUTION_CHECKLIST.md
Checklist tác vụ cụ thể để bạn làm tuần tự.

---

## Kiến trúc khuyến nghị

### Phiên bản v1
- **1 model vật lý**
- **2 pass logic**

#### Pass 1
- Input: 10 tin nhắn gần nhất + user profile
- Output:
  - analysis
  - 3 reply options

#### Pass 2
- Input:
  - conversation
  - user profile
  - 3 options đã sinh
- Output:
  - score từng option
  - best option

### Vì sao chọn hướng này
- Phù hợp Android local hơn 2 model riêng.
- Dễ debug hơn 1 pass làm tất cả.
- Sau này có thể nâng cấp sang preference tuning mà không phá vỡ pipeline.

---

## Mốc triển khai gợi ý

### Mốc 1 — Prototype
- Chốt task spec
- Chốt schema
- Tự tạo 100–300 sample đầu tiên
- Baseline với model gốc
- Train SFT v1

### Mốc 2 — Internal test
- Đánh giá offline
- Export GGUF
- Benchmark Android thật
- Tích hợp 2-pass inference

### Mốc 3 — Quality upgrade
- Thu feedback user
- Tạo chosen/rejected dataset
- Train DPO hoặc ORPO
- Tối ưu ranking và personalization

---

## Kết quả bạn nên nhắm tới ở bản đầu

- Output JSON ổn định
- Phân tích hội thoại không quá suy diễn
- 3 options không bị giống nhau
- Câu trả lời nghe tự nhiên, ngắn vừa phải, thực tế, hài hước nhẹ
- Không quá máy móc
- Không khẳng định chắc chắn ý đồ của đối phương

---

## Những nguyên tắc không được bỏ qua

1. **Không train khi chưa có rubric rõ.**
2. **Không để output format thay đổi lung tung.**
3. **Không dùng dữ liệu synthetic chưa qua sửa tay làm phần lớn tập train.**
4. **Không để model khẳng định chắc chắn ý định của đối phương.**
5. **Không benchmark bằng prompt giả ngắn — phải benchmark bằng prompt thật.**
6. **Không cố làm 2 model vật lý ngay ở giai đoạn đầu.**

---

## Gợi ý thư mục dự án

```text
dating-assistant-model/
├── docs/
│   ├── 01_PRODUCT_TASK_SPEC.md
│   ├── 02_SCHEMA_AND_TAXONOMY.md
│   ├── 03_ANNOTATION_GUIDELINE.md
│   ├── 04_DATA_COLLECTION_AND_CURATION.md
│   ├── 05_BASELINE_AND_EVAL_PLAN.md
│   ├── 06_SFT_WITH_UNSLOTH.md
│   ├── 07_PREFERENCE_TRAINING_DPO_OR_ORPO.md
│   ├── 08_GGUF_AND_ANDROID_DEPLOYMENT.md
│   └── 09_EXECUTION_CHECKLIST.md
├── data/
│   ├── raw/
│   ├── anonymized/
│   ├── annotated/
│   ├── sft/
│   └── preference/
├── notebooks/
├── scripts/
├── runs/
└── exports/
```

---

## Khuyến nghị base model

Bắt đầu với:
- `Qwen2.5-3B-Instruct`

Vì model này đủ nhỏ để target local hơn 7B, lại khá phù hợp cho instruction following và structured JSON.

---

## Sau khi đọc xong README này, hãy mở ngay file:
`01_PRODUCT_TASK_SPEC.md`
