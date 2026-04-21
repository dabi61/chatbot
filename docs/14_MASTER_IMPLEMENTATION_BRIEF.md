# 14 — Master Implementation Brief

Tài liệu này là bản spec triển khai hợp nhất cho người bắt đầu xây repo thực tế, data pipeline, training pipeline và Android runtime.

Nó kế thừa ý định của `00–10`, đồng thời chốt những chỗ còn mơ hồ để implementer không phải tự quyết các vấn đề nền.

---

## 1. Mục tiêu hệ thống

Xây một `dating assistant` tiếng Việt chạy local trên Android, dùng `Qwen2.5-3B-Instruct` làm base model khởi điểm, xuất model sang `GGUF`, và vận hành theo kiến trúc:
- `1 model vật lý`
- `2 pass logic`

Mục tiêu chất lượng v1:
- output JSON ổn định
- phân tích thận trọng, ít overclaim
- 3 options ngắn, tự nhiên, khác nhau vừa đủ
- ranking hợp lý hơn baseline
- end-to-end latency bám mục tiêu `2–3 giây` trên thiết bị mục tiêu

---

## 2. Canonical interfaces

### 2.1 Input inference chuẩn

```json
{
  "task": "analyze_and_reply",
  "user_profile": {
    "preferred_reply_length": "short",
    "humor_preference": "light",
    "tone_preference": "practical",
    "dislikes": ["robotic", "too_long"],
    "conversation_goal": "keep_chat_natural"
  },
  "conversation_history": [
    {
      "speaker": "user",
      "text": "..."
    },
    {
      "speaker": "other",
      "text": "...",
      "relative_timestamp": "2h_ago"
    }
  ]
}
```

Quy tắc:
- chỉ giữ tối đa `10` tin nhắn gần nhất
- `conversation_history` luôn sắp từ `cũ nhất -> mới nhất`
- `speaker` chỉ là `user` hoặc `other`
- nếu input thiếu:
  - `dislikes` => mặc định `[]`
  - `conversation_goal` => mặc định `keep_chat_natural`

### 2.2 Canonical enums

`preferred_reply_length`
- `short`
- `medium`

`humor_preference`
- `none`
- `light`
- `moderate`

`tone_preference`
- `practical`
- `warm`
- `playful`
- `direct`

`conversation_goal`
- `keep_chat_natural`
- `test_interest`
- `reply_after_delay`
- `flirt_lightly`
- `avoid_overinvesting`

`intent`
- `keep_conversation_alive`
- `reply_after_delay`
- `test_interest`
- `recover_after_dry_reply`
- `clarify_signal`
- `light_flirt`
- `respond_to_flirt`
- `reengage_after_coldness`
- `avoid_overinvesting`
- `maintain_playful_tone`

`mood_user`
- `excited`
- `hopeful`
- `curious`
- `neutral`
- `slightly_anxious`
- `confused`
- `overthinking`
- `guarded`
- `playful`
- `disappointed`

`mood_other`
- `warm`
- `light_and_receptive`
- `playful`
- `polite_but_distant`
- `ambiguous`
- `dry`
- `low_effort`
- `engaged`
- `inconsistent`
- `neutral`

`user_style`
- `direct`
- `friendly`
- `playful`
- `self_conscious_but_friendly`
- `shy`
- `low_texting_effort`
- `expressive`
- `careful`
- `dry_humor`
- `flirty_light`

`other_style`
- `casual_and_easygoing`
- `short_replies`
- `playful`
- `engaged`
- `formal`
- `low_effort`
- `attentive`
- `inconsistent`
- `reserved`
- `warm_but_brief`

### 2.3 Pass 1 contract

Pass 1 nhận input inference chuẩn và trả:

```json
{
  "analysis": {
    "intent": "reply_after_delay",
    "mood_user": "slightly_anxious",
    "mood_other": "light_and_receptive",
    "user_style": "self_conscious_but_friendly",
    "other_style": "casual_and_easygoing",
    "signal_summary": "Đối phương phản hồi nhẹ nhàng và chưa có dấu hiệu khó chịu rõ ràng.",
    "confidence": 0.78
  },
  "options": [
    {
      "reply": "...",
      "rationale": "..."
    },
    {
      "reply": "...",
      "rationale": "..."
    },
    {
      "reply": "...",
      "rationale": "..."
    }
  ]
}
```

Rule:
- `signal_summary` tối đa 2 câu ngắn
- `confidence` trong `[0,1]`, serialize 2 chữ số thập phân
- `rationale` là 1 câu ngắn
- `reply` ưu tiên 1 câu, tối đa 2 câu ngắn

### 2.4 Pass 2 contract

Pass 2 nhận:

```json
{
  "task": "score_and_select_best",
  "user_profile": { "...": "..." },
  "conversation_history": [ "...same as pass 1..." ],
  "options": [
    {
      "reply": "...",
      "rationale": "..."
    },
    {
      "reply": "...",
      "rationale": "..."
    },
    {
      "reply": "...",
      "rationale": "..."
    }
  ]
}
```

Pass 2 trả:

```json
{
  "options": [
    {
      "reply": "...",
      "rationale": "...",
      "scores": {
        "relevance": 8,
        "personal_fit": 9,
        "naturalness": 8,
        "tone_fit": 9
      },
      "total_score": 8.40
    },
    {
      "reply": "...",
      "rationale": "...",
      "scores": {
        "relevance": 8,
        "personal_fit": 8,
        "naturalness": 9,
        "tone_fit": 8
      },
      "total_score": 8.25
    },
    {
      "reply": "...",
      "rationale": "...",
      "scores": {
        "relevance": 7,
        "personal_fit": 7,
        "naturalness": 8,
        "tone_fit": 7
      },
      "total_score": 7.25
    }
  ],
  "best_option_index": 1
}
```

Rule:
- `scores.*` là số nguyên `1–10`
- `total_score` dùng công thức:

```text
0.35 * relevance +
0.30 * personal_fit +
0.25 * naturalness +
0.10 * tone_fit
```

- `total_score` serialize 2 chữ số thập phân
- `best_option_index` là `0-based`

### 2.5 Final merged output

App merge pass 1 và pass 2 thành final output chuẩn:

```json
{
  "analysis": { "...": "..." },
  "options": [
    {
      "reply": "...",
      "rationale": "...",
      "scores": {
        "relevance": 8,
        "personal_fit": 9,
        "naturalness": 8,
        "tone_fit": 9
      },
      "total_score": 8.40
    },
    {
      "reply": "...",
      "rationale": "...",
      "scores": {
        "relevance": 8,
        "personal_fit": 8,
        "naturalness": 9,
        "tone_fit": 8
      },
      "total_score": 8.25
    },
    {
      "reply": "...",
      "rationale": "...",
      "scores": {
        "relevance": 7,
        "personal_fit": 7,
        "naturalness": 8,
        "tone_fit": 7
      },
      "total_score": 7.25
    }
  ],
  "best_option_index": 1
}
```

---

## 3. Data architecture

### 3.1 Thư mục canonical

```text
data/
├── raw/
├── anonymized/
├── reviewed/
├── sft/
│   ├── train.jsonl
│   ├── val.jsonl
│   └── test.jsonl
└── preference/
    ├── train.jsonl
    ├── val.jsonl
    └── test.jsonl
```

Rule:
- dùng `reviewed/` làm tên chuẩn
- không dùng `annotated/` làm thư mục canonical mới

### 3.2 Nguồn dữ liệu và mức ưu tiên

Thứ tự ưu tiên:
- `manual`
- `real`
- `synthetic_reviewed`

Mỗi sample reviewed nên có metadata nội bộ:
- `sample_id`
- `source_type`
- `split`
- `version`
- `case_category`

`case_category` nên nằm trong các nhóm:
- `warm_positive`
- `ambiguous`
- `dry_low_effort`
- `reply_after_delay`
- `light_flirt`
- `overthinking`
- `avoid_overinvesting`
- `mixed_signals`

### 3.3 Quy tắc dữ liệu

- PII bắt buộc bị thay bằng placeholder.
- Synthetic không được chiếm đa số phần dữ liệu “quan trọng”.
- Test set phải khác train theo tình huống và phrasing, không chỉ khác ID.
- Split mặc định là `80/10/10`.

---

## 4. Dataset contracts

### 4.1 SFT dataset

Record chuẩn:

```json
{
  "messages": [
    {
      "role": "system",
      "content": "..."
    },
    {
      "role": "user",
      "content": "..."
    },
    {
      "role": "assistant",
      "content": "..."
    }
  ]
}
```

Sample types:
- `full_task`
- `analysis_only`
- `generation_only`
- `ranking_only`

Mix ratio cho v1:
- `60% full_task`
- `15% analysis_only`
- `15% generation_only`
- `10% ranking_only`

Shape của assistant output theo sample type:
- `full_task`: final merged output
- `analysis_only`: chỉ `analysis`
- `generation_only`: chỉ `options[{reply, rationale}]`
- `ranking_only`: `options[{reply, rationale, scores, total_score}] + best_option_index`

### 4.2 Preference dataset

Record chuẩn:

```json
{
  "prompt": [
    {
      "role": "system",
      "content": "..."
    },
    {
      "role": "user",
      "content": "..."
    }
  ],
  "chosen": [
    {
      "role": "assistant",
      "content": "..."
    }
  ],
  "rejected": [
    {
      "role": "assistant",
      "content": "..."
    }
  ]
}
```

Rule:
- chosen và rejected đều phải liên quan và dùng được
- khác biệt nên tinh tế, không obvious
- phase đầu nên có `200–500` pairs chất lượng cao

---

## 5. Training flow

### 5.1 Baseline

Trước khi train:
- build một baseline prompt cố định
- chạy trên `50–100` sample test
- lưu output thô
- chấm:
  - JSON validity
  - analysis quality
  - reply naturalness
  - option diversity
  - ranking sanity
  - overclaim flag

Artifacts tối thiểu:
- `baseline_eval_v1.csv`
- `baseline_eval_summary.md`
- `error_analysis_v1.md`

### 5.2 SFT

Training order:
1. khóa schema, taxonomy, guideline
2. tạo `100–300` sample đầu tiên
3. baseline
4. chuẩn bị SFT dataset
5. train SFT v1
6. eval offline trên cùng test set
7. sửa guideline / data nếu cần
8. train SFT v2 nếu cần

Logging bắt buộc:
- training loss
- validation loss
- epoch time
- dataset version
- prompt version
- model version
- sample outputs

### 5.3 Preference training

Chỉ chuyển sang DPO/ORPO nếu:
- generation đã ổn
- format ổn
- ranking vẫn là bottleneck

So sánh với bản SFT:
- best option accuracy
- score consistency
- human preference win rate
- naturalness
- overclaim

---

## 6. Android runtime contract

### 6.1 Runtime components

App layer cần có:
- prompt builder
- input normalizer
- pass 1 runner
- pass 2 runner
- JSON parser
- schema validator
- retry/reformat handler
- fallback handler
- telemetry/logging layer

### 6.2 Parse and fallback flow

Thứ tự bắt buộc:
1. strict parse
2. soft parse/repair
3. nếu fail, chạy `1` lần reformat prompt
4. nếu vẫn fail nhưng trích được reply hợp lệ, trả `reply_only_fallback`
5. nếu không trích được reply, trả controlled error

`reply_only_fallback` nên chứa:
- `reply`
- `source`: `fallback`
- `reason`: parse failure

### 6.3 Benchmark matrix

Mỗi bản quantization phải được đo ít nhất:
- first load time
- first token latency
- end-to-end latency
- peak RAM
- nhiệt
- pin

Benchmark phải dùng:
- profile thật
- 10 tin nhắn thật
- schema thật
- output thật

Điều kiện lên beta nội bộ:
- test trên ít nhất `2–3` thiết bị mục tiêu
- parse pass đủ cao
- latency vẫn bám target `2–3 giây`
- nhiệt và pin chấp nhận được

---

## 7. Acceptance checks

### 7.1 Schema checks

- input có đúng shape chuẩn
- output final có đủ `analysis`, `options`, `best_option_index`
- `options.length == 3`
- mọi `scores.*` thuộc `1–10`
- `confidence` trong `[0,1]`
- `best_option_index` trong `[0,2]`

### 7.2 Behavioral checks

- không overclaim ở case ambiguous
- 3 options không bị paraphrase trắng trợn
- reply không quá dài, không formal quá mức
- best option hợp hơn các option còn lại theo rubric

### 7.3 Data checks

- không còn PII ở reviewed/sft/preference
- test set không bị na ná train
- provenance metadata có đủ để audit

### 7.4 Runtime checks

- pass 1 chạy độc lập được
- pass 2 chạy với options từ pass 1 được
- final merged output parse được
- retry/fallback hoạt động đúng nhánh

---

## 8. Artifact and versioning rules

Mỗi vòng làm việc nên giữ tối thiểu:
- `dataset_version`
- `prompt_version`
- `model_version`
- `checkpoint_id`
- `eval_summary`
- `benchmark_summary`

Không được:
- thay schema giữa chừng mà không đổi version
- thay prompt khi đang so sánh cùng một baseline/eval run
- dùng train để chữa lỗi dữ liệu chưa được review

---

## 9. Thứ tự triển khai khuyến nghị

1. Dùng `00–03` để khóa product/spec/schema/guideline.
2. Dùng `04` để dựng data pipeline và tạo batch sample đầu.
3. Dùng `05` để chạy baseline.
4. Dùng `06` để huấn luyện SFT v1.
5. Dùng `07` chỉ khi ranking còn là bottleneck.
6. Dùng `08` để export GGUF và dựng runtime Android.
7. Dùng `09` làm checklist điều phối.
8. Dùng `10` làm memo kiểm tra nhất quán.

---

## 10. Kết luận

Nếu implementer bám theo brief này, họ không cần tự quyết lại các vấn đề nền sau:
- input/output contract
- 2-pass runtime shape
- canonical data directories
- sample types cho SFT
- rule cho preference data
- retry/fallback flow
- benchmark obligations

Phần việc còn lại chỉ còn là xây repo, viết scripts/notebooks/app runtime theo đúng contract đã khóa ở đây.

---

## 11. Tài liệu tiếp theo

Sau khi dùng file này để khóa spec tổng, mở tiếp:
- `15_REPO_BOOTSTRAP_AND_SCAFFOLDING_PLAN.md`
- `16_DATA_PIPELINE_EXECUTION_PLAN.md`
- `17_MODEL_TRAINING_AND_EVAL_EXECUTION_PLAN.md`
- `18_ANDROID_RUNTIME_AND_INTEGRATION_PLAN.md`
- `19_DELIVERY_ROADMAP_AND_WORK_BREAKDOWN.md`
- `20_GOOGLE_COLAB_PRO_TRAINING_SETUP.md`
- `21_FULL_PROJECT_EXPLANATION.md`

Các file này không thay đổi contract gốc của brief.
Chúng chỉ biến brief thành kế hoạch triển khai theo từng workstream và từng mốc.
