# 04 — Data Collection And Curation

## 1. Mục tiêu của file này

File này mô tả:
- thu dữ liệu từ đâu
- ẩn danh thế nào
- dữ liệu nào nên giữ
- dữ liệu nào nên loại
- cách tạo tập SFT và preference chất lượng tốt

---

## 2. Chiến lược dữ liệu tổng thể

Bạn cần 3 lớp dữ liệu:

### A. Analysis data
Gồm:
- conversation
- user profile
- analysis labels

Mục đích:
- dạy model hiểu ngữ cảnh, intent, mood, style

### B. SFT generation data
Gồm:
- conversation
- user profile
- full JSON output
- 3 reply options
- best option

Mục đích:
- dạy model trả đúng format
- dạy model sinh option và rank sơ bộ

### C. Preference data
Gồm:
- prompt
- chosen
- rejected
hoặc:
- conversation + options + best option + rejected options

Mục đích:
- tối ưu preference/ranking sau khi SFT đã ổn

---

## 3. Nguồn dữ liệu nên dùng

## 3.1 Dữ liệu tự viết tay
Nên dùng cho:
- 100–300 sample đầu tiên
- các case quan trọng
- edge cases
- tone chuẩn sản phẩm

Ưu điểm:
- chất lượng cao
- kiểm soát tốt
- đúng gu sản phẩm

Nhược điểm:
- tốn thời gian

## 3.2 Dữ liệu hội thoại thật đã ẩn danh
Nên dùng nếu bạn có:
- log thực tế
- sự đồng ý phù hợp theo quy trình nội bộ
- khả năng xóa thông tin cá nhân

Ưu điểm:
- tự nhiên
- đa dạng
- sát use case

Nhược điểm:
- phải làm sạch rất kỹ
- dễ có dữ liệu nhạy cảm

## 3.3 Synthetic data
Dùng để:
- tăng độ phủ
- tạo tình huống hiếm
- tăng số lượng mẫu ở phase đầu

Quy tắc:
- không để synthetic chiếm phần lớn tập quan trọng
- synthetic phải được review thủ công
- synthetic chỉ tốt khi bạn đã có tone chuẩn từ dữ liệu thật hoặc dữ liệu viết tay

---

## 4. Tiêu chí dữ liệu tốt

Giữ dữ liệu nếu:
- tiếng Việt tự nhiên
- đúng ngữ cảnh nhắn tin
- có tín hiệu giao tiếp rõ hoặc đủ mơ hồ để dạy model thận trọng
- reply nghe giống người thật
- thể hiện được style khác nhau

Loại dữ liệu nếu:
- giống email
- quá formal
- quá sến hoặc quá giả
- bẩn nặng, thiếu ngữ cảnh
- chứa thông tin cá nhân chưa được ẩn danh
- phản hồi độc hại hoặc thao túng

---

## 5. Ẩn danh dữ liệu

Bắt buộc thay thế:
- tên riêng
- số điện thoại
- username
- địa chỉ
- công ty
- trường học
- liên kết cá nhân
- địa điểm cực cụ thể

### Mẫu thay thế
- `[NAME_USER]`
- `[NAME_OTHER]`
- `[LOCATION]`
- `[PHONE]`
- `[SOCIAL_HANDLE]`

### Nguyên tắc
- giữ lại logic hội thoại
- xóa các chi tiết nhận diện
- không làm câu văn gãy nghĩa

---

## 6. Phân nhóm dữ liệu nên có

Bạn nên cố ý phủ đủ các loại case sau:

### Nhóm 1 — Warm / positive
- đối phương quan tâm
- hỏi lại
- mở rộng chủ đề
- phản hồi vui

### Nhóm 2 — Ambiguous
- có tương tác nhưng mơ hồ
- lúc ấm lúc lạnh
- trả lời được nhưng ít đầu tư

### Nhóm 3 — Dry / low-effort
- nhắn ngắn
- không hỏi lại
- không mở rộng

### Nhóm 4 — Reply after delay
- user rep chậm
- đối phương rep chậm
- tình huống awkward sau im lặng

### Nhóm 5 — Light flirt
- đùa nhẹ
- có chemistry nhẹ
- cần reply vừa đủ không lố

### Nhóm 6 — Overthinking
- user hỏi quá nhiều về tín hiệu
- user sợ mình nhắn sai
- cần phản hồi trấn tĩnh nhưng thực tế

### Nhóm 7 — Avoid overinvesting
- đối phương đầu tư thấp
- không nên đẩy user nhắn quá nhiều

### Nhóm 8 — Mixed signals
- lời nói và cách rep không đồng nhất
- model cần giữ mức tự tin thấp hơn

---

## 7. Kích thước dataset mục tiêu

### Phase 1 — prototype
- 100–300 sample viết tay chất lượng cao

### Phase 2 — SFT v1
- 500–2,000 sample sạch

### Phase 3 — cải thiện chất lượng
- 2,000+ sample
- có thêm preference data

### Phase 4 — preference learning rõ ràng
- vài trăm đến vài nghìn cặp chosen/rejected

---

## 8. Quy trình tạo dữ liệu viết tay

### Bước 1
Chọn một tình huống cụ thể

### Bước 2
Viết 6–12 tin nhắn ngắn làm ngữ cảnh

### Bước 3
Viết user profile phù hợp

### Bước 4
Gán nhãn analysis

### Bước 5
Viết 3 reply options

### Bước 6
Chấm điểm từng option

### Bước 7
Chọn best option

### Bước 8
Review lại xem có quá formal, quá AI, hay quá tự tin không

---

## 9. Quy trình làm sạch dữ liệu thật

### Bước 1
Thu raw chat

### Bước 2
Xóa định danh cá nhân

### Bước 3
Chuẩn hóa encoding, spacing, emoji

### Bước 4
Cắt còn 10 tin nhắn gần nhất nếu cần

### Bước 5
Loại các case:
- thiếu ngữ cảnh
- toxic
- quá nhạy cảm
- không phù hợp sản phẩm

### Bước 6
Gán nhãn thủ công hoặc bán tự động

---

## 10. Chia train / val / test

### Nguyên tắc
- test set phải khác train theo tình huống và cách diễn đạt
- không để sample rất giống nhau nằm cả train và test

### Tỉ lệ gợi ý
- train: 80%
- val: 10%
- test: 10%

### Cẩn thận
Nếu bạn tự viết nhiều sample theo template, dễ bị “na ná”.
Hãy giữ một nhóm test được tạo theo style khác hẳn.

---

## 11. Cấu trúc thư mục dữ liệu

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

---

## 12. Data review checklist

Mỗi sample trước khi vào train phải qua các câu hỏi:

- Có đúng schema không?
- Có lộ thông tin cá nhân không?
- Analysis có quá tự tin không?
- 3 options có thật sự khác nhau không?
- Reply có giống người thật không?
- Best option có hợp lý không?
- Score có phản ánh best option không?

---

## 13. Lỗi dữ liệu thường gặp

### Lỗi 1
Mọi sample đều dùng cùng một tone.

### Lỗi 2
Phần analysis quá dài và triết lý.

### Lỗi 3
Reply giống chatbot tư vấn hơn là tin nhắn.

### Lỗi 4
Chọn best option theo “văn hay chữ tốt” thay vì tự nhiên.

### Lỗi 5
Synthetic data quá sạch và thiếu đời thật.

---

## 14. Việc cần làm tiếp theo

Sau khi chuẩn hóa dữ liệu:
- chạy baseline với base model
- xem model gốc làm tốt đến đâu trước khi fine-tune

Mở tiếp:
`05_BASELINE_AND_EVAL_PLAN.md`
