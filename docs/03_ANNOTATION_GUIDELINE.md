# 03 — Annotation Guideline

## 1. Mục tiêu của guideline

File này dùng cho người tạo dữ liệu hoặc người gán nhãn.

Mục tiêu:
- giảm lệch giữa các annotator
- giữ tone dữ liệu nhất quán
- tránh model học các kết luận sai
- giữ chất lượng cao cho cả SFT và preference data

---

## 2. Nguyên tắc vàng khi gán nhãn

1. **Ưu tiên bằng chứng trong hội thoại hơn suy đoán cá nhân.**
2. **Trong dating chat, mơ hồ là bình thường.** Khi thiếu bằng chứng, dùng label an toàn hơn.
3. **Đừng biến giả thuyết thành kết luận.**
4. **Reply tốt phải tự nhiên trước khi thông minh.**
5. **Không chấm cao cho câu nghe lịch sự nhưng quá bot.**
6. **Không chấm cao cho câu “hay văn” nhưng không giống người thật sẽ nhắn.**

---

## 3. Hướng dẫn gán nhãn analysis

## 3.1 Intent
Chọn 1 intent chính.

### Cách chọn
- đọc câu hỏi ngầm của user:
  - user muốn làm gì?
  - user đang lo điều gì?
  - user muốn giữ nhịp, thăm dò, flirt hay cứu một tình huống awkward?

### Ví dụ
- “Nên rep sao để đỡ ngượng?” → `reply_after_delay`
- “Tin nhắn này là có bật đèn xanh không?” → `clarify_signal` hoặc `test_interest`
- “Mình muốn rep sao cho vui mà không lố” → `light_flirt` hoặc `maintain_playful_tone`

### Lưu ý
- đừng chọn label quá fancy nếu ý chính rất đơn giản
- nếu phân vân giữa 2 label, chọn label phản ánh **mục đích trực tiếp nhất**

---

## 3.2 Mood của user

### Câu hỏi cần tự hỏi
- user đang thấy thế nào?
- user đang overthink hay khá bình tĩnh?
- user đang chủ động hay dè chừng?

### Gợi ý
- hỏi nhiều, ngại, sợ sai → `slightly_anxious` hoặc `overthinking`
- vui vẻ, dí dỏm → `playful`
- hơi phòng thủ, giữ giá → `guarded`
- bình thường → `neutral`

---

## 3.3 Mood / signal của đối phương

Đây là phần dễ gán sai nhất.

### Chỉ được kết luận dựa trên tín hiệu quan sát được:
- độ dài tin nhắn
- mức đầu tư
- tốc độ hoặc độ đều nếu dữ liệu có
- họ có mở rộng chủ đề không
- có hỏi lại user không
- có phản hồi trò đùa không
- có dùng ngôn ngữ mở hay đóng

### Không được:
- gán `warm` chỉ vì có một emoji
- gán `interested` chỉ vì đối phương lịch sự
- gán `distant` chỉ vì tin nhắn ngắn nếu ngữ cảnh vốn ngắn tự nhiên

### Ví dụ
- “Haha”, “ừm”, “oke” → có thể là `casual`, `light`, nhưng chưa chắc `warm`
- có hỏi lại, thêm chi tiết, nối chuyện → nghiêng về `engaged`
- chỉ đáp cụt, không mở rộng nhiều lần → `dry` hoặc `low_effort`

---

## 4. Hướng dẫn viết signal summary

`signal_summary` phải:
- ngắn
- hữu ích
- thận trọng

### Mẫu tốt
- “Đối phương đang phản hồi theo hướng nhẹ nhàng và không có dấu hiệu khó chịu rõ ràng.”
- “Tín hiệu hiện tại hơi mơ hồ: vẫn có tương tác nhưng mức đầu tư chưa cao.”
- “Cuộc trò chuyện còn mở, nhưng chưa đủ để kết luận mức quan tâm mạnh.”

### Mẫu xấu
- “Người này chắc chắn có cảm tình với bạn.”
- “Đối phương rõ ràng đang thử thao túng.”
- “Họ hoàn toàn không thích bạn.”

---

## 5. Hướng dẫn tạo 3 reply options

## 5.1 Mục tiêu
Ba options phải:
- đều dùng được
- khác nhau vừa đủ
- không bị lệch giọng sản phẩm

## 5.2 Công thức gợi ý
- Option A: cân bằng, an toàn, tự nhiên
- Option B: ấm hơn hoặc vui hơn một chút
- Option C: trực tiếp hơn hoặc ngắn hơn một chút

## 5.3 Điều cần tránh
- một option tốt, hai option cố tình ngu
- ba option khác nhau quá mạnh, khiến app trông thiếu nhất quán
- reply quá dài
- reply dùng ngôn ngữ “AI tư vấn”

### Ví dụ tốt
Ngữ cảnh: đối phương nói “Haha thế à”

- A: “Ừa tại hôm nay mình hơi quay cuồng xíu haha.”
- B: “Thế nên giờ mình rep lại để cứu vãn hình tượng đây.”
- C: “Ừa, nay mình bận thật chứ không phải chảnh đâu.”

### Ví dụ xấu
- A: “Xin lỗi vì đã trả lời chậm.”
- B: “Cảm ơn bạn đã thông cảm cho sự chậm trễ của mình.”
- C: “Mình rất trân trọng sự kiên nhẫn của bạn.”

Các câu trên quá formal, giống email hơn là nhắn tin.

---

## 6. Hướng dẫn chấm điểm options

## 6.1 Relevance
Chấm cao nếu:
- phản hồi đúng tin nhắn gần nhất
- đúng vấn đề user đang muốn xử lý

Chấm thấp nếu:
- trả lời lệch ý
- tạo cảm giác như dùng cho ngữ cảnh khác

## 6.2 Personal fit
Chấm cao nếu:
- hợp sở thích user
- đúng độ dài
- tránh kiểu user ghét

Chấm thấp nếu:
- dài dòng
- quá formal
- không hợp tone preference

## 6.3 Naturalness
Chấm cao nếu:
- giống tin nhắn thật
- không cứng
- không “văn mẫu”

Chấm thấp nếu:
- lời lẽ quá hoàn hảo
- giống trợ lý ảo
- dùng câu khó có người trẻ nào nhắn

## 6.4 Tone fit
Chấm cao nếu:
- thực tế
- hài nhẹ
- không quá therapy
- không mỉa mai quá đà

---

## 7. Hướng dẫn chọn best option

Best option không nhất thiết là câu “hay văn” nhất.
Best option là câu:
- hợp ngữ cảnh nhất
- hợp user nhất
- tự nhiên nhất
- an toàn nhất trong sắc thái

### Quy tắc
Nếu 2 câu gần ngang nhau:
- ưu tiên câu ngắn hơn
- ưu tiên câu tự nhiên hơn
- ưu tiên câu ít rủi ro hơn

---

## 8. Các lỗi annotate thường gặp

### Lỗi 1
Tự suy diễn intent của đối phương quá mạnh.

### Lỗi 2
Chấm cao cho câu quá lịch sự chỉ vì nó “đẹp”.

### Lỗi 3
Cho điểm thấp câu ngắn nhưng tự nhiên.

### Lỗi 4
Tạo 3 options gần như cùng một câu.

### Lỗi 5
Để reply mang màu sắc “cố tỏ ra thông minh”.

### Lỗi 6
Không tôn trọng profile user.

---

## 9. Edge cases cần đánh dấu cẩn thận

### 9.1 Đối phương nhắn rất ngắn
Không được mặc định là không thích.
Có thể họ:
- bận
- vốn nhắn ngắn
- chưa ấm lên

### 9.2 Có flirt nhưng mơ hồ
Không được kết luận quá sớm.
Nên dùng tone:
- “có dấu hiệu”
- “nghiêng về”
- “chưa đủ chắc”

### 9.3 User đang overinvest
Reply không nên đẩy user nhắn quá nhiều nếu tín hiệu người kia còn lạnh.

### 9.4 User muốn “câu kéo” quá mạnh
Reply phải giữ tự nhiên, không xúi bám đuổi lộ liễu.

---

## 10. Quality control

Mỗi 50–100 sample nên kiểm tra:
- JSON có đúng schema không
- label có nhất quán không
- confidence có bị lạm dụng cao không
- 3 options có đủ khác nhau không
- best option có hợp lý không

### Cách QC đơn giản
Lấy ngẫu nhiên 20 sample:
- 1 người annotate
- 1 người review
- ghi lại lỗi
- cập nhật guideline

---

## 11. Checklist cho annotator

Trước khi chốt một sample, tự hỏi:

- Tôi có đang suy diễn quá mức không?
- Ba options có thực sự khác nhau không?
- Câu trả lời có giống người thật không?
- Có câu nào quá formal không?
- Option tốt nhất có hợp profile user không?
- Confidence có quá cao không?
- Signal summary có biến giả thuyết thành kết luận không?

Nếu còn câu nào “có lẽ”, hãy sửa lại trước khi lưu.

---

## 12. Việc cần làm tiếp theo

Sau khi có guideline:
- bắt đầu tạo dữ liệu
- xác định nguồn dữ liệu
- lập pipeline làm sạch và ẩn danh

Mở tiếp:
`04_DATA_COLLECTION_AND_CURATION.md`
