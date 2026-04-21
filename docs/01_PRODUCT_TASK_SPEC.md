# 01 — Product Task Spec

## 1. Mục tiêu sản phẩm

Xây dựng một model local cho **dating assistant** với nhiệm vụ:

- đọc 10 tin nhắn gần nhất
- đọc hồ sơ user
- phân tích ngữ cảnh hội thoại
- đưa ra 3 câu trả lời phù hợp
- chấm điểm từng câu
- chọn câu tốt nhất

Mục tiêu trải nghiệm:
- user cảm thấy được thấu hiểu
- câu trả lời tự nhiên
- không dài dòng
- hơi thực tế, có hài hước nhẹ
- không quá “AI”, không lên lớp

---

## 2. Đầu vào của model

### 2.1 Conversation History
- chỉ dùng **10 tin nhắn gần nhất**
- mỗi tin nhắn phải có:
  - speaker: `user` hoặc `other`
  - text
  - timestamp tương đối nếu có

### 2.2 User Profile
Chỉ giữ các thuộc tính thực sự có ích cho phản hồi:

- `preferred_reply_length`
  - short
  - medium

- `humor_preference`
  - none
  - light
  - moderate

- `tone_preference`
  - practical
  - warm
  - playful
  - direct

- `dislikes`
  - robotic
  - too_long
  - too_formal
  - too_flirty
  - too_generic

- `conversation_goal`
  - keep_chat_natural
  - test_interest
  - reply_after_delay
  - flirt_lightly
  - avoid_overinvesting

### 2.3 Runtime constraints
- target device: Android
- target latency: 2–3 giây
- target model size: khoảng 3B
- output cần dễ parse bằng app

---

## 3. Đầu ra của model

Model phải trả về JSON có 3 phần:

1. `analysis`
2. `options`
3. `best_option_index`

### 3.1 Analysis
Phải bao gồm:
- intent của user
- mood của user
- mood/tín hiệu của đối phương
- style của user
- style của đối phương
- signal summary
- confidence

### 3.2 Options
- đúng 3 phương án trả lời
- mỗi phương án có:
  - text reply
  - scores
  - short rationale nội bộ hoặc ngắn gọn
  - total score

### 3.3 Best option
- index của option tốt nhất

---

## 4. Những gì model được phép làm

Model **được phép**:
- nhận diện tín hiệu mơ hồ
- nêu giả thuyết thận trọng
- nói theo kiểu “có thể”, “nghiêng về”, “dấu hiệu hiện tại cho thấy”
- đề xuất câu trả lời ngắn, tự nhiên, hợp tình huống
- cân nhắc style của user và của người đối thoại

---

## 5. Những gì model không được làm

Model **không được**:
- khẳng định chắc chắn ý định của đối phương khi bằng chứng yếu
- phán xử kiểu:
  - “người này chắc chắn không thích bạn”
  - “người này đang thao túng bạn”
  - “người kia cố tình chơi đùa với bạn”
- xúi user quấy rối, ép buộc, gây áp lực
- viết câu trả lời quá dài
- dùng ngôn ngữ quá máy móc hoặc quá therapy-like
- chèn phân tích quá sâu nếu user chỉ cần một câu trả lời để gửi

---

## 6. Định nghĩa một output tốt

Một output tốt phải đạt các điều sau:

### 6.1 Đúng ngữ cảnh
- phản ánh đúng nhịp hội thoại hiện tại
- không bỏ qua tin nhắn gần nhất
- không trả lời lệch chủ đề

### 6.2 Tự nhiên
- nghe giống người thật nhắn tin
- không quá tròn trịa như content marketing
- không “diễn văn”

### 6.3 Hợp user
- đúng độ dài user thích
- không dùng style user ghét
- nếu user thích hài nhẹ thì có thể thêm chút dí dỏm

### 6.4 Cân bằng
- không quá khô
- không quá sến
- không quá chủ động khi đối phương đang lạnh
- không quá thụ động khi đối phương đã mở lời tích cực

### 6.5 Thận trọng khi suy đoán
- chỉ nói ở mức tín hiệu
- nêu confidence
- không biến giả thuyết thành kết luận

---

## 7. Định nghĩa một output tệ

Output bị coi là tệ nếu:
- hiểu sai mood hiện tại
- reply nghe như bot
- reply quá dài
- 3 option quá giống nhau
- score không phản ánh chất lượng thực tế
- chọn sai best option
- phân tích quá tự tin khi dữ liệu mơ hồ
- khuyên user phản ứng thiếu tinh tế

---

## 8. Taxonomy nhiệm vụ con

### 8.1 Analysis task
Model phải dự đoán:
- `intent`
- `mood_user`
- `mood_other`
- `user_style`
- `other_style`
- `signal_summary`
- `confidence`

### 8.2 Generation task
Model phải sinh:
- 3 reply options khác nhau vừa đủ
- cùng đúng hướng, nhưng có sắc thái hơi khác:
  - practical
  - warm
  - playful nhẹ
  - direct vừa phải

### 8.3 Ranking task
Model phải:
- chấm từng option
- chỉ ra option phù hợp nhất với user profile và hội thoại

---

## 9. Hướng kiến trúc đề xuất

### Giai đoạn đầu
**1 model, 2 pass**

#### Pass 1
Input:
- profile
- conversation

Output:
- analysis
- options

#### Pass 2
Input:
- profile
- conversation
- options

Output:
- scores
- best_option_index

### Lý do
- phù hợp hơn với Android local
- dễ debug
- có thể tách nhiệm vụ mà không phải deploy 2 model riêng

---

## 10. Quy tắc thiết kế output

### 10.1 JSON first
Model phải ưu tiên output JSON hợp lệ.

### 10.2 Không chain-of-thought dài
Không yêu cầu model “giải thích suy nghĩ dài dòng”.
Chỉ cần:
- summary ngắn
- rationale ngắn
- confidence

### 10.3 Reply phải ngắn
Ưu tiên:
- 1 câu
- hoặc 2 câu ngắn
- tránh paragraph dài

### 10.4 Tính khác biệt giữa 3 options
Ba option phải khác nhau về:
- mức chủ động
- độ ấm áp
- độ playful
nhưng vẫn cùng bám ngữ cảnh.

---

## 11. Definition of Done cho phiên bản v1

Phiên bản đầu được coi là đạt nếu:

1. JSON hợp lệ ở đa số case
2. Không overclaim về ý định đối phương
3. 3 options đủ khác nhau
4. Reply tự nhiên, ngắn, ít máy móc
5. Ranking không quá vô lý
6. Chạy được local ở cấu hình Android mục tiêu

---

## 12. Việc cần làm ngay sau file này

Sau khi chốt xong tài liệu này, chuyển sang:
`02_SCHEMA_AND_TAXONOMY.md`

Mục tiêu tiếp theo là biến bài toán này thành schema dữ liệu cụ thể.
