# 12 — Locked Decisions Register

Tài liệu này gom các quyết định đã được khóa cho toàn dự án.

Quy ước:
- `Locked by source`: đã được nêu rõ trong `00–10`
- `Normalized default`: được chốt thêm để lấp khoảng trống và làm cho spec triển khai trở nên decision-complete

---

## Product And Runtime

| Chủ đề | Quyết định | Trạng thái | Nguồn |
|---|---|---|---|
| Use case | Sản phẩm là `dating assistant` tiếng Việt | Locked by source | 00, 01 |
| Target device | Chạy local trên Android | Locked by source | 00, 01, 08 |
| Model family | Bắt đầu với `Qwen2.5-3B-Instruct` | Locked by source | 00, 06, 10 |
| Runtime topology | `1 model vật lý + 2 pass logic` | Locked by source | 00, 01, 08, 10 |
| Max context | Chỉ dùng `10 tin nhắn gần nhất` | Locked by source | 00, 01, 02, 08 |
| Latency target | Mục tiêu end-to-end là `2–3 giây` | Locked by source | 00, 01, 08 |
| Pass 2 policy | Chỉ gọi pass 2 khi app cần ranking/best option | Locked by source | 08 |
| Retry limit | Tối đa `1` lần reformat sau parse fail | Normalized default | 08 + 14 |
| Final fallback | Nếu vẫn fail, app trả `reply_only_fallback` nếu trích được reply; nếu không thì trả lỗi có kiểm soát | Normalized default | 08 + 14 |

---

## Public Inference Schema

| Chủ đề | Quyết định | Trạng thái | Nguồn |
|---|---|---|---|
| Input root | Input inference chuẩn có `task`, `user_profile`, `conversation_history` | Locked by source | 02 |
| Task name | Task mặc định là `analyze_and_reply` | Locked by source | 02 |
| Message order | `conversation_history` được sắp từ cũ nhất đến mới nhất | Normalized default | 01, 02 + 14 |
| Message shape | Mỗi message có `speaker`, `text`, optional `relative_timestamp` | Locked by source | 01, 02 |
| Speaker enum | `speaker` chỉ là `user` hoặc `other` | Locked by source | 01, 02 |
| User profile fields | Canonical profile gồm `preferred_reply_length`, `humor_preference`, `tone_preference`, `dislikes`, `conversation_goal` | Normalized default | 01, 02 + 14 |
| Optional field policy | `dislikes` default `[]`; `conversation_goal` default `keep_chat_natural` nếu thiếu | Normalized default | 01 + 14 |
| Output root | Final output chuẩn có `analysis`, `options`, `best_option_index` | Locked by source | 01, 02 |
| Option count | `options` luôn có đúng `3` phần tử | Locked by source | 01, 02 |
| Best option base | `best_option_index` dùng chỉ số `0-based` | Normalized default | 02 example + 14 |
| Confidence range | `confidence` trong `[0.0, 1.0]` | Locked by source | 02 |
| Confidence precision | Làm tròn `2` chữ số thập phân khi serialize | Normalized default | 02 + 14 |
| Score range | Mỗi score con là số nguyên `1–10` | Locked by source | 02 |
| Total score formula | `0.35 relevance + 0.30 personal_fit + 0.25 naturalness + 0.10 tone_fit` | Locked by source | 02 |
| Total score precision | `total_score` làm tròn `2` chữ số thập phân | Normalized default | 02 + 14 |

---

## Taxonomy

| Chủ đề | Quyết định | Trạng thái | Nguồn |
|---|---|---|---|
| Intent taxonomy | Dùng bộ intent trong file 02; mỗi sample chỉ chọn `1` intent chính | Locked by source | 02, 03 |
| Mood user taxonomy | Dùng enum `excited` đến `disappointed` như file 02 | Locked by source | 02 |
| Mood other taxonomy | Dùng enum `warm` đến `neutral` như file 02 | Locked by source | 02 |
| User style taxonomy | Dùng enum `direct` đến `flirty_light` như file 02 | Locked by source | 02 |
| Other style taxonomy | Dùng enum `casual_and_easygoing` đến `warm_but_brief` như file 02 | Locked by source | 02 |
| Signal policy | `signal_summary` phải thận trọng, ngắn, không biến giả thuyết thành kết luận | Locked by source | 01, 02, 03 |
| Ambiguity policy | Khi bằng chứng yếu, ưu tiên label an toàn hơn | Locked by source | 03 |

---

## Data Pipeline

| Chủ đề | Quyết định | Trạng thái | Nguồn |
|---|---|---|---|
| Data layers | Có `analysis`, `sft`, `preference` data | Locked by source | 04 |
| Data priority | Ưu tiên manual > real anonymized > reviewed synthetic | Locked by source | 04 |
| PII handling | Bắt buộc ẩn danh bằng placeholder chuẩn | Locked by source | 04 |
| Canonical data dirs | Dùng `raw`, `anonymized`, `reviewed`, `sft`, `preference` | Locked by source | 04, 09 |
| README mismatch policy | `annotated` trong README được xem là cũ; `reviewed` là tên thư mục canonical | Normalized default | 00, 04, 09 + 13 |
| Split ratio | `train/val/test = 80/10/10` | Locked by source | 04 |
| Prototype size | Phase đầu dùng `100–300` sample manual chất lượng cao | Locked by source | 00, 04 |
| Preference seed size | Batch đầu cho preference là `200–500` pairs | Locked by source | 07 |
| Source tagging | Mỗi sample reviewed cần có provenance `manual`, `real`, hoặc `synthetic_reviewed` trong metadata nội bộ | Normalized default | 04 + 14 |

---

## Training And Evaluation

| Chủ đề | Quyết định | Trạng thái | Nguồn |
|---|---|---|---|
| Baseline first | Phải chạy baseline trước fine-tune | Locked by source | 05 |
| Baseline set size | Baseline nên có `50–100` sample test | Locked by source | 05 |
| Baseline metrics | Đo `json_valid`, `analysis`, `naturalness`, `diversity`, `ranking`, `overclaim` | Locked by source | 05 |
| SFT dataset format | Dùng `messages[]` theo chat format | Locked by source | 06 |
| SFT mix | `60/15/15/10` cho full / analysis / generation / ranking | Locked by source | 06 |
| System prompt policy | System prompt phải rõ, ngắn và cố định trong dataset version | Locked by source | 06 |
| Train logging | Phải log loss, val loss, dataset version, prompt version, model version, sample outputs | Locked by source | 06 |
| Preference gate | Chỉ vào DPO/ORPO khi generation đã ổn, ranking còn là bottleneck | Locked by source | 05, 07 |
| Preference quality rule | Chosen/rejected phải khác nhau tinh tế, không quá obvious | Locked by source | 07 |
| Acceptance direction | Sau SFT hoặc preference, naturalness không giảm và overclaim không tăng | Locked by source | 05, 07 |

---

## Deployment And Operations

| Chủ đề | Quyết định | Trạng thái | Nguồn |
|---|---|---|---|
| Export target | Model deploy ở dạng `GGUF` | Locked by source | 08, 10 |
| Quantization policy | Benchmark ít nhất `3` mức quantization: tốc độ, cân bằng, chất lượng | Locked by source | 08 |
| Android benchmarks | Đo load, first token, end-to-end, RAM, nhiệt, pin | Locked by source | 08 |
| Benchmark prompts | Chỉ benchmark bằng prompt thật và output thật | Locked by source | 00, 08 |
| App runtime responsibilities | App phải có prompt builder, parser, validator, retry, fallback, logging | Locked by source | 08 |
| Device count | Production beta chỉ khi đã test trên ít nhất `2–3` thiết bị mục tiêu | Locked by source | 08 |
| Artifact retention | Mỗi run cần giữ prompt version, dataset version, checkpoint id, eval summary và benchmark summary | Normalized default | 05, 06, 08 + 14 |

---

## Ghi chú sử dụng

- Khi quyết định đã có trong `00–10`, ưu tiên bám đúng wording gốc.
- Khi tài liệu gốc mơ hồ hoặc hơi lệch nhau, dùng `Normalized default` làm chuẩn triển khai.
- Mọi normalized default trong file này đều được triển khai đầy đủ ở `13` và `14`.
