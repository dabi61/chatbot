# 11 — File-By-File Walkthrough

Tài liệu này là lớp diễn giải triển khai cho bộ `00` đến `10`.

Mỗi file được đọc theo cùng một khung:
- mục tiêu
- điểm chính
- quyết định khóa
- rủi ro / lỗ hổng
- việc chuyển tiếp sang file sau

Tài liệu này không thay thế file gốc. Nó dùng để:
- giúp người triển khai hiểu vai trò của từng file
- nhìn ra các quyết định đã được khóa
- thấy rõ những chỗ còn thiếu trước khi chuyển sang xây repo, data pipeline, training pipeline và app runtime

---

## 00 — README_START_HERE

### Mục tiêu
Đóng vai trò entrypoint cho toàn bộ bộ tài liệu. File này chốt phạm vi bài toán, target thiết bị, base model khởi điểm và thứ tự đọc tài liệu.

### Điểm chính
- Bài toán là một `dating assistant` chạy local trên Android.
- Input là `10 tin nhắn gần nhất + user profile`.
- Output mong muốn gồm `analysis + 3 reply options + scoring + best option`.
- Hướng kiến trúc v1 là `1 model vật lý + 2 pass logic`.
- Hướng base model khởi đầu là `Qwen2.5-3B-Instruct`.

### Quyết định khóa
- Không tách thành 2 model vật lý trong giai đoạn đầu.
- Không benchmark bằng prompt đồ chơi; chỉ benchmark bằng prompt thật.
- Không train khi chưa có rubric, schema và guideline rõ.
- Không để model overclaim ý định của đối phương.

### Rủi ro / lỗ hổng
- README mới khóa hướng đi, chưa khóa contract cụ thể cho pass 1 và pass 2.
- Cây thư mục trong README dùng `annotated/`, trong khi các file sau nghiêng về `reviewed/`.
- Danh sách docs trong cây thư mục không liệt kê `00` và `10`, nên đây là mô tả định hướng chứ chưa phải index hoàn chỉnh của repo tài liệu.

### Chuyển tiếp sang file sau
Sang `01_PRODUCT_TASK_SPEC.md` để chốt hành vi sản phẩm: model được phép làm gì, không được làm gì, và thế nào là output tốt.

---

## 01 — PRODUCT_TASK_SPEC

### Mục tiêu
Chuyển bài toán chung ở README thành một product contract: nhiệm vụ model, giới hạn hành vi và chuẩn chất lượng đầu ra.

### Điểm chính
- Model phải đọc hội thoại gần nhất và hồ sơ user rồi:
  - phân tích ngữ cảnh
  - sinh 3 câu trả lời
  - chấm điểm từng câu
  - chọn câu tốt nhất
- Output tốt phải:
  - đúng ngữ cảnh
  - tự nhiên
  - hợp gu user
  - cân bằng giữa chủ động và thận trọng
- Output tệ thường rơi vào:
  - hiểu sai mood
  - nói như bot
  - 3 options quá giống nhau
  - score và best option vô lý

### Quyết định khóa
- Reply phải ngắn, ưu tiên 1 câu hoặc 2 câu ngắn.
- Không yêu cầu chain-of-thought dài.
- Model được phép nêu giả thuyết thận trọng, nhưng không được khẳng định chắc chắn ý định của đối phương khi bằng chứng yếu.
- Kiến trúc giai đoạn đầu vẫn là `1 model + 2 pass`.

### Rủi ro / lỗ hổng
- File này nói output JSON đầy đủ có `analysis`, `options`, `best_option_index`, nhưng chưa tách riêng contract của từng pass.
- Chưa chốt index của `best_option_index` là 0-based hay 1-based.
- Chưa khóa thứ tự message trong `conversation_history`.

### Chuyển tiếp sang file sau
Sang `02_SCHEMA_AND_TAXONOMY.md` để chuyển các khái niệm ở file 01 thành schema, enum và scoring rule dùng được trong code, dataset và parser.

---

## 02 — SCHEMA_AND_TAXONOMY

### Mục tiêu
Đây là file schema trung tâm của toàn bộ dự án. Nó chốt input, output, taxonomy và công thức chấm điểm.

### Điểm chính
- Input schema chuẩn gồm:
  - `task`
  - `user_profile`
  - `conversation_history`
- Output schema chuẩn gồm:
  - `analysis`
  - `options`
  - `best_option_index`
- `analysis` có các trường cốt lõi:
  - `intent`
  - `mood_user`
  - `mood_other`
  - `user_style`
  - `other_style`
  - `signal_summary`
  - `confidence`
- Mỗi option có:
  - `reply`
  - `scores`
  - `total_score`
  - `rationale`
- Công thức `total_score` dùng trọng số:
  - `0.35 relevance`
  - `0.30 personal_fit`
  - `0.25 naturalness`
  - `0.10 tone_fit`

### Quyết định khóa
- `confidence` là số thực `0.0` đến `1.0`.
- `signal_summary` phải ngắn, tối đa 2 câu.
- `reply` ưu tiên 1 câu, tối đa 2 câu ngắn.
- Ba option phải đều hợp lệ và khác nhau vừa đủ về sắc thái.

### Rủi ro / lỗ hổng
- Ví dụ output ngầm cho thấy `best_option_index` là 0-based, nhưng không nói thẳng.
- Ví dụ input không chứa `conversation_goal`, dù file 01 coi đây là field hữu ích.
- Chưa khóa rule làm tròn cho `confidence` và `total_score`.
- Chưa có schema trung gian cho pass 1 và pass 2.

### Chuyển tiếp sang file sau
Sang `03_ANNOTATION_GUIDELINE.md` để biến schema và taxonomy thành quy trình annotate nhất quán.

---

## 03 — ANNOTATION_GUIDELINE

### Mục tiêu
Giữ cho dữ liệu con người tạo ra hoặc gán nhãn có cùng tiêu chuẩn, tránh việc model học từ nhãn lệch hoặc tone lệch.

### Điểm chính
- Annotator phải ưu tiên bằng chứng trong hội thoại hơn suy đoán cá nhân.
- Với dating chat, ambiguity là bình thường; nên chọn label an toàn hơn khi thiếu bằng chứng.
- `signal_summary` phải ngắn, hữu ích, thận trọng.
- 3 options phải theo công thức:
  - A cân bằng
  - B ấm hơn hoặc vui hơn
  - C trực tiếp hơn hoặc ngắn hơn
- Best option là câu hợp ngữ cảnh và hợp user nhất, không phải câu “văn hay” nhất.

### Quyết định khóa
- Không gán `warm` hoặc `interested` chỉ dựa trên tín hiệu yếu.
- Không chấm cao cho câu formal hoặc bot-like dù nghe “đẹp”.
- Nếu hai phương án gần ngang nhau, ưu tiên câu ngắn hơn, tự nhiên hơn và ít rủi ro hơn.
- QC định kỳ theo batch `50–100` sample.

### Rủi ro / lỗ hổng
- File này mô tả hành vi annotate rất rõ nhưng chưa có template QC log hay disagreement log.
- Chưa định nghĩa workflow bán tự động: bước nào mô hình đề xuất trước, bước nào annotator chốt lại.
- Chưa nói rõ cách version guideline khi label set thay đổi.

### Chuyển tiếp sang file sau
Sang `04_DATA_COLLECTION_AND_CURATION.md` để tổ chức nguồn dữ liệu và pipeline làm sạch theo đúng guideline đã khóa.

---

## 04 — DATA_COLLECTION_AND_CURATION

### Mục tiêu
Biến bài toán annotate thành một data pipeline có cấu trúc: thu thập, ẩn danh, review, chia tập và chuẩn bị cho SFT/preference.

### Điểm chính
- Dự án có 3 lớp dữ liệu:
  - analysis data
  - SFT generation data
  - preference data
- Nguồn dữ liệu nên theo thứ tự chất lượng:
  - viết tay
  - hội thoại thật đã ẩn danh
  - synthetic đã qua review thủ công
- Dataset phải phủ đủ các nhóm case:
  - warm
  - ambiguous
  - dry
  - reply_after_delay
  - light flirt
  - overthinking
  - avoid_overinvesting
  - mixed signals
- Kích thước dataset tăng theo phase từ `100–300` lên `2000+` sample.

### Quyết định khóa
- PII bắt buộc bị thay thế bằng placeholder như `[NAME_USER]`, `[NAME_OTHER]`, `[LOCATION]`.
- Split mặc định là `80/10/10`.
- Test set phải khác train theo tình huống và cách diễn đạt, không chỉ khác ID mẫu.
- Thư mục dữ liệu chuẩn dùng `raw`, `anonymized`, `reviewed`, `sft`, `preference`.

### Rủi ro / lỗ hổng
- README vẫn nhắc `annotated/`, tạo lệch với `reviewed/`.
- Chưa có rule cụ thể cho data provenance: sample nào là manual, real hay synthetic cần được gắn nhãn nguồn ra sao.
- Chưa nói rõ cách de-duplicate sample gần giống nhau.

### Chuyển tiếp sang file sau
Sang `05_BASELINE_AND_EVAL_PLAN.md` để đo base model trước khi train, tránh train mù.

---

## 05 — BASELINE_AND_EVAL_PLAN

### Mục tiêu
Xây bộ đo gốc cho base model, làm mốc so sánh trước và sau fine-tune.

### Điểm chính
- Baseline phải đo ít nhất 6 mặt:
  - JSON validity
  - analysis quality
  - reply naturalness
  - option diversity
  - ranking sanity
  - overclaim rate
- Bộ test nên có `50–100` sample và phủ đủ nhóm tình huống quan trọng.
- Prompt baseline phải cố định trong suốt vòng đo.
- Kết quả nên được lưu thành:
  - `baseline_eval_v1.csv`
  - `baseline_eval_summary.md`
  - `error_analysis_v1.md`

### Quyết định khóa
- Không đổi prompt lung tung trong khi đang đo một baseline.
- Sau SFT phải chạy lại cùng bộ test để so sánh ngang bằng.
- DPO/ORPO chỉ đáng làm khi lỗi chính còn lại là ranking hoặc preference fit, không phải format/generation cơ bản.

### Rủi ro / lỗ hổng
- File này nói rõ phải chấm tay nhưng chưa khóa rubric 1–5 cụ thể cho từng điểm.
- Chưa có threshold định lượng để tuyên bố SFT v1 “đạt”.
- Chưa nói rõ cách lưu raw outputs để phục vụ error analysis.

### Chuyển tiếp sang file sau
Sang `06_SFT_WITH_UNSLOTH.md` để chuyển baseline findings thành huấn luyện SFT có logging và dataset mix rõ ràng.

---

## 06 — SFT_WITH_UNSLOTH

### Mục tiêu
Định nghĩa vòng SFT đầu tiên để model học đúng format, đúng task và đúng phong cách sản phẩm.

### Điểm chính
- Base model khuyến nghị là `Qwen2.5-3B-Instruct`.
- Nên train hỗn hợp 4 loại sample:
  - full-task
  - analysis-only
  - generation-only
  - ranking-only
- Tỉ lệ mix khuyến nghị:
  - `60%` full-task
  - `15%` analysis
  - `15%` generation
  - `10%` ranking
- Training phải log:
  - loss
  - validation loss
  - thời gian epoch
  - dataset version
  - prompt version
  - model version
  - sample outputs

### Quyết định khóa
- System prompt trong dataset nên cố định.
- Prompt style phải rõ, ngắn, ít dư thừa.
- SFT đủ tốt khi:
  - JSON ổn định hơn
  - analysis ít overclaim hơn
  - options tự nhiên hơn
  - ranking bớt vô lý hơn

### Rủi ro / lỗ hổng
- Chưa mô tả format cụ thể cho 3 loại sample phụ ngoài full-task.
- Chưa có chiến lược checkpoint selection rõ ràng ngoài “eval offline”.
- Chưa định nghĩa output contract riêng cho mode inference 2-pass dù training được thiết kế để hỗ trợ nó.

### Chuyển tiếp sang file sau
Sang `07_PREFERENCE_TRAINING_DPO_OR_ORPO.md` để xử lý phần ranking và personal fit sau khi generation đã ổn.

---

## 07 — PREFERENCE_TRAINING_DPO_OR_ORPO

### Mục tiêu
Nâng chất lượng chọn câu tốt nhất và gu sản phẩm sau khi nền SFT đã ổn.

### Điểm chính
- Preference training chỉ nên làm sau khi:
  - format đã ổn
  - 3 options đã tương đối tốt
  - lỗi còn lại chủ yếu là chọn sai hoặc thiên vị câu “đẹp”
- Dữ liệu tốt nhất là chosen/rejected khác nhau tinh tế, không quá obvious.
- Có thể thu dữ liệu từ annotator, team nội bộ hoặc hành vi người dùng trong app.
- Giai đoạn đầu nên nhắm `200–500` cặp preference chất lượng cao.

### Quyết định khóa
- DPO và ORPO đều khả thi; chất lượng dữ liệu quan trọng hơn việc chọn thuật toán quá sớm.
- Khi đánh giá sau preference training, naturalness không được giảm và overclaim không được tăng.
- Nếu generation còn dở, phải quay lại SFT thay vì dùng DPO/ORPO để vá.

### Rủi ro / lỗ hổng
- Chưa có policy thống nhất cho việc dùng “user sửa lại câu model gợi ý” thành chosen/rejected sample.
- Chưa có rule cân bằng phân phối preference pairs theo case category.
- Chưa khóa rõ cách tính `human preference win rate`.

### Chuyển tiếp sang file sau
Sang `08_GGUF_AND_ANDROID_DEPLOYMENT.md` để đóng gói model và định nghĩa runtime app.

---

## 08 — GGUF_AND_ANDROID_DEPLOYMENT

### Mục tiêu
Chốt mặt deploy: export GGUF, benchmark Android, parser và fallback.

### Điểm chính
- Runtime v1 vẫn giữ `1 model GGUF + 2 pass logic`.
- Benchmark bắt buộc phải đo:
  - first load
  - first token
  - end-to-end
  - peak RAM
  - nhiệt
  - pin
- Cần benchmark bằng prompt thật, schema thật, output thật.
- Runtime app cần có:
  - prompt builder
  - JSON parser
  - schema validator
  - retry path
  - fallback path

### Quyết định khóa
- Phải tạo nhiều bản quantization và benchmark từng bản.
- Nếu JSON lỗi, hệ thống cần:
  - parse mềm
  - reformat prompt ngắn
  - fallback sang chế độ nhẹ hơn nếu vẫn fail
- Chỉ chạy pass 2 khi cần để giữ latency thấp.

### Rủi ro / lỗ hổng
- File này xác nhận cần runtime contract nhưng chưa định nghĩa JSON shape riêng cho pass 1 và pass 2.
- Chưa chốt retry tối đa bao nhiêu lần.
- Chưa nói rõ app trả gì khi fallback thất bại hoàn toàn.

### Chuyển tiếp sang file sau
Sang `09_EXECUTION_CHECKLIST.md` để biến các quyết định ở các file trước thành chuỗi việc cụ thể.

---

## 09 — EXECUTION_CHECKLIST

### Mục tiêu
Nén toàn bộ bộ tài liệu thành checklist hành động tuần tự theo phase.

### Điểm chính
- Phase A: chốt bài toán, schema, guideline.
- Phase B: dựng thư mục dữ liệu, tạo sample đầu, review và split.
- Phase C: chạy baseline và gom lỗi.
- Phase D: chuẩn bị dataset, train SFT, eval lại.
- Phase E: chỉ vào preference training khi ranking là bottleneck.
- Phase F: export GGUF, benchmark và test fail-safe output.
- Phase G: internal test, thu feedback, lặp lại vòng cải tiến.

### Quyết định khóa
- 7 ngày đầu nên đi theo nhịp:
  - ngày 1 chốt spec
  - ngày 2–3 tạo sample và baseline
  - ngày 4 sửa schema/guideline
  - ngày 5 train SFT
  - ngày 6 eval lỗi
  - ngày 7 retrain hoặc export GGUF
- Checklist xem dữ liệu là nền, không dùng train để chữa lỗi dữ liệu.

### Rủi ro / lỗ hổng
- Checklist là nhịp độ tốt cho prototype nhưng chưa phải work breakdown đủ chi tiết cho một team nhiều người.
- Chưa có đầu việc riêng cho prompt versioning, dataset versioning và artifact retention.
- Chưa có task vận hành cho logging từ app sau internal test.

### Chuyển tiếp sang file sau
Sang `10_REFERENCE_NOTES.md` để dùng như trang đối chiếu nhanh, không thêm policy mới.

---

## 10 — REFERENCE_NOTES

### Mục tiêu
Đóng vai trò memo nhanh, giúp người triển khai nhớ lại các quyết định lớn mà không phải lục cả bộ tài liệu.

### Điểm chính
- Lặp lại 4 trụ chính:
  - base model
  - training order
  - deployment target
  - app architecture
- Tái khẳng định:
  - bắt đầu bằng SFT
  - preference training chỉ làm sau
  - GGUF là đích deploy
  - app giữ `1 model + 2 pass`

### Quyết định khóa
- File này không tạo policy mới.
- Nó chỉ hợp lệ khi mọi điểm trong file còn nhất quán với `00–09`.

### Rủi ro / lỗ hổng
- Vì quá ngắn nên nếu bộ spec chính thay đổi, file này rất dễ bị lỗi thời trước tiên.
- Không nên dùng file này làm nguồn duy nhất để triển khai.

### Chuyển tiếp sang bước sau
Sau file `10`, người triển khai nên dùng `12_LOCKED_DECISIONS_REGISTER.md`, `13_GAP_ANALYSIS_AND_NORMALIZATION.md` và `14_MASTER_IMPLEMENTATION_BRIEF.md` làm lớp spec thực thi.

---

## Kết luận walkthrough

Bộ `00–10` có cấu trúc tốt và đủ chặt để làm prototype nghiêm túc, nhưng còn thiếu 3 thứ nếu muốn giao cho người khác triển khai ngay:
- một decision register hợp nhất
- một lớp normalization để xử lý chỗ lệch giữa các file
- một master implementation brief chốt contract runtime, data và training

Ba tài liệu đó được bổ sung ở `12`, `13` và `14`.
