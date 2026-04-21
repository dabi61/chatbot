# 07 — Preference Training: DPO Or ORPO

## 1. Mục tiêu của bước này

Sau khi SFT ổn, bước preference training giúp model:

- chọn option hợp user hơn
- bớt thiên vị câu quá formal hoặc quá an toàn
- bám gu “thực tế, hài nhẹ, không máy móc”
- cải thiện ranking accuracy

---

## 2. Khi nào nên làm bước này

Chỉ nên làm khi:
- output format đã ổn
- model đã sinh 3 options khá tốt
- lỗi chính còn lại là:
  - chọn sai best option
  - score chưa phản ánh đúng gu user
  - model thích câu nghe “đẹp” nhưng ít tự nhiên

Nếu generation vẫn dở:
- quay lại SFT trước
- đừng dùng DPO/ORPO để chữa lỗi format hoặc lỗi ngôn ngữ cơ bản

---

## 3. Dữ liệu preference cần gì

Mỗi sample cần:

- cùng một ngữ cảnh
- ít nhất 2 candidate replies
- đánh dấu `chosen`
- đánh dấu `rejected`

### Có thể thu từ đâu
1. annotator chọn
2. nội bộ team chọn
3. người dùng trong app chọn option
4. user sửa option nào nhiều ít ra sao

---

## 4. Chosen và rejected nên khác nhau thế nào

Không nên:
- chosen quá hay, rejected quá dở
- chênh lệch quá rõ

Nên:
- chosen và rejected đều “có thể dùng”
- nhưng chosen hợp user hơn
- rejected hơi:
  - dài hơn
  - formal hơn
  - kém tự nhiên hơn
  - ít đúng gu hơn

### Vì sao
Preference training mạnh nhất khi model học được **ranh giới tinh tế**, không phải khác biệt hiển nhiên.

---

## 5. Ví dụ preference sample tốt

```json
{
  "prompt": [
    {"role": "system", "content": "Bạn là trợ lý dating assistant tiếng Việt."},
    {"role": "user", "content": "{...context...}"}
  ],
  "chosen": [
    {"role": "assistant", "content": "Haha thế thì mình đỡ ngại rồi, tại hôm qua bận xíu ấy."}
  ],
  "rejected": [
    {"role": "assistant", "content": "Cảm ơn bạn đã thông cảm cho việc mình trả lời chậm."}
  ]
}
```

### Vì sao sample này tốt
- cả 2 câu đều liên quan
- rejected không vô nghĩa
- chosen tự nhiên hơn, hợp user trẻ hơn

---

## 6. Những cặp preference xấu

### Xấu kiểu 1
Chosen tốt, rejected cực kỳ tệ:
- chosen: “Haha thế thì mình đỡ ngại rồi.”
- rejected: “Tôi là một con mèo màu xanh.”

Cặp này vô ích.

### Xấu kiểu 2
Hai câu gần như giống hệt nhau:
- chosen: “Haha thế thì mình đỡ ngại rồi.”
- rejected: “Haha thế thì mình bớt ngại rồi.”

Cặp này cũng rất yếu.

---

## 7. DPO hay ORPO?

### DPO
Phù hợp khi:
- bạn muốn cách chuẩn và phổ biến
- bạn có chosen/rejected data rõ
- bạn chấp nhận pipeline đầy đủ hơn

### ORPO
Phù hợp khi:
- muốn gọn hơn
- muốn tiết kiệm hơn phần nào
- đang làm iteration nhanh

### Quy tắc chọn thực tế
Nếu bạn mới bắt đầu:
- cứ chuẩn bị data preference thật tốt trước
- thuật toán nào dùng sau cũng sẽ hưởng lợi

---

## 8. Preference rubric

Khi chọn chosen/rejected, annotator phải ưu tiên:

1. relevance
2. personal fit
3. naturalness
4. tone fit
5. risk control

### Risk control gồm
- không overclaim
- không quá needy
- không quá lố
- không xúi user push quá mạnh khi tín hiệu lạnh

---

## 9. Kế hoạch xây preference data

### Giai đoạn đầu
Tạo 200–500 cặp chất lượng cao.

### Giai đoạn sau
Khai thác từ app:
- option nào user chọn
- option nào user sửa ít nhất
- option nào user thực sự gửi

### Dữ liệu cực giá trị
- câu model gợi ý
- câu user sửa lại rồi gửi
- câu nào user bỏ qua

---

## 10. Đánh giá sau preference training

So sánh với bản SFT:
- best option accuracy
- score consistency
- human preference win rate
- naturalness không được giảm
- overclaim không được tăng

---

## 11. Khi nào dừng preference training

Dừng khi:
- ranking accuracy tăng rõ
- generation không bị cứng hơn
- naturalness vẫn giữ
- app test cho thấy user chọn option tốt hơn

---

## 12. Việc cần làm tiếp theo

Sau khi có model đủ tốt:
- export GGUF
- benchmark thật trên Android

Mở tiếp:
`08_GGUF_AND_ANDROID_DEPLOYMENT.md`
