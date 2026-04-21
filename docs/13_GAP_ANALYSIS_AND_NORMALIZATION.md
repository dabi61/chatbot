# 13 — Gap Analysis And Normalization

Tài liệu này liệt kê những điểm chưa khớp hoặc chưa đủ rõ trong `00–10`, rồi chốt một chuẩn triển khai duy nhất để không còn quyết định treo.

---

## 1. Lệch giữa output schema đầy đủ và runtime 2-pass

### Vấn đề
- `01` và `02` mô tả final output đầy đủ gồm `analysis`, `options`, `scores`, `total_score`, `best_option_index`.
- `00`, `01` và `08` lại mô tả runtime v1 là `2 pass`, trong đó pass 1 sinh `analysis + options`, pass 2 sinh `scores + best option`.

### Chuẩn hóa
- Giữ `final merged output` làm public contract cho app và evaluator.
- Định nghĩa thêm 2 intermediate contracts:
  - `pass_1_output`: `analysis + options[{reply, rationale}]`
  - `pass_2_output`: `options[{reply, rationale, scores, total_score}] + best_option_index`
- App merge `pass_1_output` và `pass_2_output` thành final JSON chuẩn.

### Tác động triển khai
- Parser và validator phải hỗ trợ cả 3 shape:
  - pass 1
  - pass 2
  - final merged output

---

## 2. `best_option_index` chưa nói rõ base

### Vấn đề
`02` có ví dụ `best_option_index = 1`, ngầm hiểu là 0-based, nhưng tài liệu không nói thẳng.

### Chuẩn hóa
- Chốt `best_option_index` là `0-based`.
- Giá trị hợp lệ chỉ là `0`, `1`, `2`.

### Tác động triển khai
- App và evaluator phải reject index ngoài `[0, 2]`.
- Dataset generator phải dùng cùng quy ước.

---

## 3. `conversation_history` chưa khóa thứ tự

### Vấn đề
Các file đều nói “10 tin nhắn gần nhất” nhưng chưa ghi rõ mảng phải được sắp theo chiều thời gian nào.

### Chuẩn hóa
- `conversation_history` luôn được sắp từ `cũ nhất -> mới nhất`.
- Tin nhắn cuối cùng trong mảng là tin nhắn gần nhất mà model cần bám sát nhất.

### Tác động triển khai
- Preprocessor dữ liệu và prompt builder phải dùng cùng quy ước này.

---

## 4. `user_profile` chưa được khóa đầy đủ trong schema ví dụ

### Vấn đề
- `01` liệt kê `conversation_goal` như field hữu ích.
- `02` dùng input example không có field này.

### Chuẩn hóa
- Canonical `user_profile` có 5 field:
  - `preferred_reply_length`
  - `humor_preference`
  - `tone_preference`
  - `dislikes`
  - `conversation_goal`
- Cho phép input thiếu:
  - `dislikes`: default `[]`
  - `conversation_goal`: default `keep_chat_natural`

### Tác động triển khai
- Validator nên thêm default trước khi build prompt.
- Dataset creation nên cố gắng luôn ghi đủ 5 field để giảm ambiguity.

---

## 5. `annotated/` và `reviewed/` bị lệch tên

### Vấn đề
- `00` dùng cây thư mục có `annotated/`.
- `04` và `09` lại dùng `reviewed/`.

### Chuẩn hóa
- Chốt `reviewed/` là thư mục canonical.
- Từ `annotated` vẫn có thể dùng ở mức ngôn ngữ mô tả, nhưng không dùng làm tên thư mục chuẩn.

### Tác động triển khai
- Mọi script và notebook tương lai phải đọc từ `data/reviewed/`.
- Nếu cần tương thích ngược, có thể cho phép import từ `annotated/` rồi migrate sau.

---

## 6. README không liệt kê đầy đủ tài liệu gốc

### Vấn đề
Cây thư mục ví dụ trong `00` không có `00_README_START_HERE.md` và `10_REFERENCE_NOTES.md`.

### Chuẩn hóa
- Xem cây thư mục trong README là minh họa, không phải source of truth đầy đủ.
- Source of truth là danh sách file thật trong repo.

### Tác động triển khai
- Khi dựng repo thực tế, danh sách docs nên được tạo từ file thật hoặc được cập nhật lại.

---

## 7. Rounding policy chưa được nói rõ

### Vấn đề
- `confidence` là float `0.0–1.0`, chưa có rule serialize.
- `total_score` là weighted sum, chưa khóa số chữ số sau dấu phẩy.

### Chuẩn hóa
- `confidence`: làm tròn `2` chữ số thập phân khi lưu hoặc trả JSON.
- `total_score`: làm tròn `2` chữ số thập phân sau khi tính từ score gốc.

### Tác động triển khai
- Evaluator phải so sánh `total_score` sau khi làm tròn.
- App không nên tự tính lại `total_score` bằng công thức khác nếu model đã trả field này.

---

## 8. Format của sample phụ cho SFT chưa được nói rõ

### Vấn đề
`06` nói nên trộn 4 loại sample nhưng chỉ mô tả rõ full-task sample.

### Chuẩn hóa
- `analysis-only`:
  - user prompt chứa input inference chuẩn
  - assistant chỉ trả `analysis`
- `generation-only`:
  - user prompt chứa input inference chuẩn cộng `analysis` gold
  - assistant trả `options[{reply, rationale}]`
- `ranking-only`:
  - user prompt chứa input inference chuẩn cộng 3 options
  - assistant trả `options[{reply, rationale, scores, total_score}] + best_option_index`
- `full-task`:
  - assistant trả final merged output đầy đủ

### Tác động triển khai
- Dataset preprocessor cần gắn `sample_type` để dễ audit tỷ lệ mix.

---

## 9. Data provenance chưa được khóa

### Vấn đề
`04` mô tả nhiều nguồn dữ liệu nhưng chưa có metadata bắt buộc để truy xuất nguồn của từng sample.

### Chuẩn hóa
- Mỗi sample ở `reviewed`, `sft` và `preference` nên có metadata nội bộ:
  - `sample_id`
  - `source_type`: `manual`, `real`, `synthetic_reviewed`
  - `split`
  - `version`

### Tác động triển khai
- Không cần đưa metadata vào prompt cho model.
- Cần lưu metadata trong pipeline data để audit và lọc dataset.

---

## 10. Retry/fallback trên Android chưa đủ chặt

### Vấn đề
`08` nói app nên parse mềm, reformat prompt và fallback, nhưng chưa khóa số lần retry và shape fallback.

### Chuẩn hóa
- Trình tự xử lý lỗi:
  1. strict parse
  2. soft parse/repair
  3. nếu fail, chạy `1` lần reformat prompt
  4. nếu vẫn fail nhưng trích được reply hợp lệ, trả `reply_only_fallback`
  5. nếu không trích được reply, trả controlled error cho app

### Tác động triển khai
- Logging phải ghi rõ parse stage nào fail.
- App không được retry vô hạn vì sẽ phá mục tiêu latency.

---

## 11. Acceptance criteria còn thiên về định tính

### Vấn đề
`05`, `06`, `08` chủ yếu dùng ngôn ngữ định tính như “tốt hơn”, “ổn hơn”, “chấp nhận được”.

### Chuẩn hóa
- Giai đoạn prototype dùng tiêu chí chuẩn hóa tối thiểu:
  - final JSON parse pass trên phần lớn sample test
  - không overclaim ở các case mơ hồ rõ ràng
  - 3 options không bị trùng nghĩa trắng trợn
  - Android benchmark bám target `2–3 giây` trên thiết bị mục tiêu
- Các ngưỡng định lượng cụ thể sẽ được giữ ở mức artifact/report layer thay vì hard-code trong docs gốc.

### Tác động triển khai
- Eval report phải luôn có số liệu thực đo, dù spec gốc dùng ngôn ngữ định tính.

---

## 12. Kết luận normalization

Sau khi áp dụng các chuẩn hóa trên, bộ `00–10` có thể dùng như một bộ spec triển khai nhất quán với các nguyên tắc sau:
- final public contract vẫn giữ đúng tinh thần của `01–02`
- runtime 2-pass của `00–08` được định nghĩa đủ rõ để app và evaluator cùng dùng
- data pipeline có tên thư mục và metadata nhất quán
- training pipeline có sample types rõ ràng
- retry/fallback không còn để implementer tự đoán

Các quyết định normalized ở đây được đóng gói thành spec hành động trong `14_MASTER_IMPLEMENTATION_BRIEF.md`.
