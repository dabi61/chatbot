# 08 — GGUF And Android Deployment

## 1. Mục tiêu của file này

File này giúp bạn:
- chuẩn bị model để chạy local
- export sang GGUF
- benchmark trên Android
- chọn trade-off giữa tốc độ và chất lượng

---

## 2. Vì sao GGUF

GGUF phù hợp cho:
- local inference
- llama.cpp
- quantization nhiều mức
- triển khai gọn hơn trên thiết bị giới hạn tài nguyên

---

## 3. Kiến trúc triển khai khuyến nghị

### Bản v1
- 1 model GGUF
- inference theo 2 pass

### Pass 1
- input: profile + 10 tin nhắn
- output: analysis + 3 options

### Pass 2
- input: profile + 10 tin nhắn + 3 options
- output: score + best option

### Lợi ích
- chỉ giữ 1 model trên máy
- tách logic rõ
- dễ debug và đo latency

---

## 4. Những gì phải benchmark

### 4.1 First load time
Thời gian load model vào app.

### 4.2 First token latency
Thời gian từ lúc bấm tới lúc model bắt đầu trả lời.

### 4.3 End-to-end latency
Tổng thời gian hoàn thành output.

### 4.4 Peak RAM
Mức RAM tối đa.

### 4.5 Nhiệt và pin
Thiết bị có nóng quá không?
Có tụt pin mạnh không?

---

## 5. Benchmark bằng prompt thật

Không benchmark bằng prompt toy.

Bạn phải benchmark bằng:
- user profile thật
- 10 tin nhắn gần nhất
- schema JSON đầy đủ
- output đủ cả analysis + options + ranking

### Vì sao
Prompt thật dài hơn, output thật cũng dài hơn.
Kết quả toy sẽ làm bạn đánh giá sai.

---

## 6. Tối ưu output để giảm latency

### Nên làm
- giới hạn reply ngắn
- giới hạn rationale ngắn
- summary ngắn
- tránh yêu cầu giải thích dài
- chỉ dùng field cần thiết

### Không nên
- bắt model viết phân tích quá chi tiết
- bắt model reasoning nhiều đoạn
- dùng output verbose

---

## 7. Quy trình export

Sau khi train xong:
1. lưu checkpoint/adapters
2. merge nếu cần
3. export GGUF
4. tạo nhiều bản quantization
5. benchmark từng bản

---

## 8. Chọn quantization

Bạn nên thử ít nhất 2–3 mức khác nhau:
- một bản ưu tiên tốc độ
- một bản cân bằng
- một bản ưu tiên chất lượng

### Mục tiêu
Tìm điểm cân bằng tốt nhất giữa:
- quality
- latency
- RAM

---

## 9. Tích hợp Android

Bạn cần một lớp runtime chịu trách nhiệm:
- load GGUF
- build prompt
- parse JSON
- retry nếu JSON lỗi
- fallback nếu output không parse được

### Rất nên có
- timeout
- schema validator
- logging output lỗi
- guardrail cho JSON parser

---

## 10. Kế hoạch xử lý output lỗi

Nếu model:
- thiếu field
- vỡ JSON
- score sai format

Hệ thống nên:
1. thử parse mềm
2. nếu fail, chạy reformat prompt ngắn
3. nếu vẫn fail, fallback sang chế độ:
   - chỉ lấy reply text
   - hoặc gọi pass nhẹ hơn

---

## 11. Các rủi ro chính trên Android

### Rủi ro 1
Latency không đạt 2–3 giây.

### Rủi ro 2
Prompt quá dài làm inference chậm.

### Rủi ro 3
JSON dài làm tăng token output.

### Rủi ro 4
Máy nóng hoặc ngốn pin.

### Rủi ro 5
Tốc độ khác nhau quá nhiều giữa các thiết bị.

---

## 12. Cách giảm độ trễ trong thực tế

1. rút gọn schema
2. cắt context đúng 10 tin nhắn
3. tránh output verbose
4. có thể cache phần profile formatting
5. chỉ chạy pass 2 khi thật sự cần
6. giới hạn max tokens cho response

---

## 13. Điều kiện để lên production beta

- model chạy ổn trên ít nhất 2–3 thiết bị Android mục tiêu
- JSON parse pass ở tỷ lệ đủ cao
- quality không tụt quá mạnh khi quantize
- nhiệt và pin vẫn chấp nhận được

---

## 14. Việc cần làm tiếp theo

Sau khi xong benchmark:
- gom lại thành checklist thực thi hằng ngày

Mở tiếp:
`09_EXECUTION_CHECKLIST.md`
