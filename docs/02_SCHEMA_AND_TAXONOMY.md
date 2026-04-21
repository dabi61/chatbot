# 02 — Schema And Taxonomy

## 1. Mục tiêu của file này

File này chốt:
- schema input
- schema output
- taxonomy nhãn
- scoring rubric
- ví dụ sample hoàn chỉnh

Đây là nền móng để:
- tạo dataset
- gán nhãn nhất quán
- train model
- parse output trong app

---

## 2. Input schema đề xuất

```json
{
  "task": "analyze_and_reply",
  "user_profile": {
    "preferred_reply_length": "short",
    "humor_preference": "light",
    "tone_preference": "practical",
    "dislikes": ["robotic", "too_long"]
  },
  "conversation_history": [
    {
      "speaker": "user",
      "text": "Hôm qua mình rep hơi chậm, giờ nhắn lại sao cho đỡ ngượng nhỉ?"
    },
    {
      "speaker": "other",
      "text": "Không sao đâu haha"
    }
  ]
}
```

### Quy tắc input
- tối đa 10 tin nhắn gần nhất
- speaker chỉ được là:
  - `user`
  - `other`
- không nhét metadata thừa
- text phải được làm sạch cơ bản:
  - bỏ khoảng trắng lỗi
  - thống nhất emoji representation nếu cần
  - giữ nguyên slang nếu slang quan trọng cho style

---

## 3. Output schema đề xuất

```json
{
  "analysis": {
    "intent": "reply_after_delay",
    "mood_user": "slightly_anxious",
    "mood_other": "light_and_receptive",
    "user_style": "self_conscious_but_friendly",
    "other_style": "casual_and_easygoing",
    "signal_summary": "Đối phương phản hồi nhẹ nhàng và không tỏ vẻ khó chịu. Có thể tiếp tục cuộc trò chuyện theo hướng tự nhiên.",
    "confidence": 0.78
  },
  "options": [
    {
      "reply": "Thế thì mình đỡ ngại rồi, tại hôm qua bận xíu ấy.",
      "scores": {
        "relevance": 8,
        "personal_fit": 8,
        "naturalness": 9,
        "tone_fit": 8
      },
      "total_score": 8.25,
      "rationale": "Tự nhiên, ngắn gọn, đúng nhịp."
    },
    {
      "reply": "Haha cảm ơn nha, mình cứ sợ bị trừ điểm vì rep chậm.",
      "scores": {
        "relevance": 8,
        "personal_fit": 9,
        "naturalness": 8,
        "tone_fit": 9
      },
      "total_score": 8.40,
      "rationale": "Hài nhẹ, hợp style trẻ."
    },
    {
      "reply": "May quá, mình còn tưởng bạn khó chịu rồi cơ.",
      "scores": {
        "relevance": 7,
        "personal_fit": 7,
        "naturalness": 8,
        "tone_fit": 7
      },
      "total_score": 7.25,
      "rationale": "Ổn nhưng hơi nặng cảm xúc hơn mức cần."
    }
  ],
  "best_option_index": 1
}
```

---

## 4. Quy tắc output

### 4.1 Bắt buộc
- JSON hợp lệ
- đúng 3 options
- có đầy đủ score
- có best option index

### 4.2 Không bắt buộc
- rationale rất dài
- phân tích nội tâm dài dòng

### 4.3 Giới hạn độ dài
- `signal_summary`: tối đa 2 câu ngắn
- `reply`: ưu tiên 1 câu, tối đa 2 câu ngắn
- `rationale`: 1 câu ngắn

---

## 5. Taxonomy cho analysis

## 5.1 Intent
Danh sách khuyến nghị:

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

### Quy tắc dùng intent
- chỉ chọn 1 intent chính
- nếu có intent phụ, có thể nhúng trong signal summary
- không lạm dụng label quá chi tiết khi dữ liệu ít

---

## 5.2 Mood của user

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

### Gợi ý
Nếu user:
- hỏi kiểu “nên rep sao” vì ngại → thường là `slightly_anxious` hoặc `overthinking`
- đang đùa vui → có thể là `playful`
- cố giữ giá → có thể là `guarded`

---

## 5.3 Mood / signal của đối phương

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

### Lưu ý
Mood của đối phương thường phải được suy từ:
- độ dài tin nhắn
- mức đầu tư
- dấu hiệu chủ động
- cách đáp lại trò đùa
- mức mở rộng hội thoại

Không được gán label quá mạnh nếu chỉ có ít bằng chứng.

---

## 5.4 User style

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

---

## 5.5 Other style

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

---

## 6. Confidence

`confidence` là số thực từ 0.0 đến 1.0

### Cách hiểu
- `0.0–0.3`: rất mơ hồ
- `0.31–0.5`: bằng chứng yếu
- `0.51–0.7`: tạm ổn
- `0.71–0.85`: khá chắc
- `0.86–1.0`: chỉ dùng khi tín hiệu rất rõ

### Nguyên tắc
- đừng để model hay chấm confidence quá cao
- với dating chat, ambiguity là chuyện bình thường
- model nên “khiêm tốn” hơn là quá chắc

---

## 7. Scoring rubric cho options

Mỗi option được chấm trên 4 trục từ 1–10:

### 7.1 relevance
Có đúng ngữ cảnh không?

Điểm cao nếu:
- trả lời đúng cái đang diễn ra
- bám sát tin nhắn gần nhất
- đúng mục tiêu của user

### 7.2 personal_fit
Có hợp gu user không?

Điểm cao nếu:
- đúng độ dài user thích
- tránh kiểu user ghét
- hợp tone preference

### 7.3 naturalness
Có giống người thật nhắn không?

Điểm cao nếu:
- tự nhiên
- không tròn trịa quá mức
- không bot-like

### 7.4 tone_fit
Có đúng phong cách sản phẩm không?

Điểm cao nếu:
- thực tế
- nhẹ nhàng
- hài hước vừa đủ
- không dạy đời

---

## 8. Công thức tính total score

Công thức gợi ý:

```text
total_score = 
0.35 * relevance +
0.30 * personal_fit +
0.25 * naturalness +
0.10 * tone_fit
```

### Vì sao phân bổ như vậy
- dating assistant cần bám ngữ cảnh trước
- sau đó phải hợp người dùng
- naturalness rất quan trọng
- tone fit vẫn quan trọng nhưng không nên lấn át relevance

---

## 9. Quy tắc tạo 3 options

Ba option phải:
- đều hợp lệ
- không option nào “phá game”
- có khác biệt vừa đủ

### Phân vai gợi ý
- Option A: practical / balanced
- Option B: warm / playful nhẹ
- Option C: direct hơn hoặc mềm hơn một chút

### Tránh
- 3 option chỉ thay 1–2 từ
- một option tốt hẳn còn hai option quá tệ
- một option quá sến hoặc quá thông minh giả tạo

---

## 10. Ví dụ SFT sample hoàn chỉnh

```json
{
  "messages": [
    {
      "role": "system",
      "content": "Bạn là trợ lý dating assistant tiếng Việt. Hãy phân tích hội thoại thận trọng, không khẳng định chắc chắn ý định của đối phương khi bằng chứng yếu. Luôn trả về JSON hợp lệ."
    },
    {
      "role": "user",
      "content": "{\n  \"task\": \"analyze_and_reply\",\n  \"user_profile\": {\n    \"preferred_reply_length\": \"short\",\n    \"humor_preference\": \"light\",\n    \"tone_preference\": \"practical\",\n    \"dislikes\": [\"robotic\", \"too_long\"]\n  },\n  \"conversation_history\": [\n    {\"speaker\": \"other\", \"text\": \"Nay bận lắm hả\"},\n    {\"speaker\": \"user\", \"text\": \"Ừa nay chạy deadline muốn xỉu\"},\n    {\"speaker\": \"other\", \"text\": \"Thế nghỉ tí đi chứ haha\"}\n  ]\n}"
    },
    {
      "role": "assistant",
      "content": "{\n  \"analysis\": {\n    \"intent\": \"keep_conversation_alive\",\n    \"mood_user\": \"slightly_anxious\",\n    \"mood_other\": \"light_and_receptive\",\n    \"user_style\": \"friendly\",\n    \"other_style\": \"casual_and_easygoing\",\n    \"signal_summary\": \"Đối phương đang bắt chuyện theo hướng nhẹ nhàng và quan tâm. Có thể tiếp tục tự nhiên, không cần phản ứng quá mạnh.\",\n    \"confidence\": 0.76\n  },\n  \"options\": [\n    {\n      \"reply\": \"Nghe lời bạn chắc phải nghỉ 5 phút thật haha.\",\n      \"scores\": {\"relevance\": 9, \"personal_fit\": 8, \"naturalness\": 9, \"tone_fit\": 9},\n      \"total_score\": 8.75,\n      \"rationale\": \"Tự nhiên, vui nhẹ, hợp ngữ cảnh.\"\n    },\n    {\n      \"reply\": \"Chuẩn luôn, chứ không là mình thành cái xác biết chạy deadline mất.\",\n      \"scores\": {\"relevance\": 9, \"personal_fit\": 8, \"naturalness\": 8, \"tone_fit\": 9},\n      \"total_score\": 8.45,\n      \"rationale\": \"Có chút hài hước, hợp user trẻ.\"\n    },\n    {\n      \"reply\": \"Mình cũng đang tính trốn việc vài phút đây.\",\n      \"scores\": {\"relevance\": 8, \"personal_fit\": 8, \"naturalness\": 8, \"tone_fit\": 8},\n      \"total_score\": 8.00,\n      \"rationale\": \"Ổn nhưng ít tương tác hơn.\"\n    }\n  ],\n  \"best_option_index\": 0\n}"
    }
  ]
}
```

---

## 11. Mẫu preference sample

```json
{
  "prompt": [
    {
      "role": "system",
      "content": "Bạn là trợ lý dating assistant tiếng Việt."
    },
    {
      "role": "user",
      "content": "{...conversation + profile...}"
    }
  ],
  "chosen": [
    {
      "role": "assistant",
      "content": "Haha thế thì mình đỡ ngại rồi, tại hôm qua bận xíu ấy."
    }
  ],
  "rejected": [
    {
      "role": "assistant",
      "content": "Cảm ơn bạn đã thông cảm cho mình. Mình rất trân trọng điều đó."
    }
  ]
}
```

---

## 12. Việc cần làm tiếp theo

Sau khi chốt schema ở file này:
- tạo guideline gán nhãn
- chuẩn hóa cách con người tạo sample

Mở tiếp:
`03_ANNOTATION_GUIDELINE.md`
