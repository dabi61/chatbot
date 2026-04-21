# 06 — SFT With Unsloth

## 1. Mục tiêu của giai đoạn SFT

Dùng Supervised Fine-Tuning để dạy model:

- hiểu đúng task của app
- xuất JSON đúng schema
- phân tích hội thoại thận trọng hơn
- sinh 3 reply tự nhiên hơn
- chấm điểm hợp lý hơn
- chọn best option đỡ sai hơn

SFT **chưa phải** bước tối ưu gu preference sâu nhất.
Nó là bước để model:
- đúng format
- đúng phong cách
- đúng nhiệm vụ

---

## 2. Base model khuyến nghị

Bắt đầu với:
- `Qwen2.5-3B-Instruct`

### Vì sao
- phù hợp hơn 7B cho local Android
- instruction following khá tốt
- hợp structured output
- đủ mạnh cho bài toán hội thoại nhẹ + ranking cơ bản

---

## 3. Cách chia nhiệm vụ khi train

### Giai đoạn SFT v1
Cho model học **đầu ra đầy đủ**:

- analysis
- 3 options
- score từng option
- best option

### Có nên chia nhiều loại sample?
Có.

Bạn nên trộn:
1. sample đầy đủ JSON
2. sample chỉ phân tích
3. sample chỉ generation
4. sample chỉ ranking

### Vì sao
- giúp model hiểu từng nhiệm vụ con
- không bị lệ thuộc một kiểu output duy nhất
- ổn hơn khi inference 2-pass

---

## 4. Định dạng dataset

Nên dùng JSONL theo format chat:

```json
{
  "messages": [
    {"role": "system", "content": "..."},
    {"role": "user", "content": "..."},
    {"role": "assistant", "content": "..."}
  ]
}
```

### System prompt nên cố định
Nội dung system nên nhấn mạnh:
- dating assistant tiếng Việt
- thận trọng với suy diễn
- ưu tiên tự nhiên, ngắn gọn
- luôn trả JSON hợp lệ

---

## 5. Trộn dữ liệu ra sao

### Tập SFT v1 gợi ý
- 60% full-task samples
- 15% analysis-focused samples
- 15% generation-focused samples
- 10% ranking-focused samples

### Ý nghĩa
- full-task để model nắm end-to-end
- analysis-focused để tăng chất lượng hiểu hội thoại
- generation-focused để làm reply tự nhiên hơn
- ranking-focused để tăng consistency của score/best option

---

## 6. Chuẩn bị train notebook

Notebook hoặc script nên có các phần:

1. cài thư viện
2. load model/tokenizer
3. load dataset
4. preprocess
5. train
6. validate
7. save adapter
8. test inference
9. export GGUF sau này

---

## 7. Những việc phải log khi train

- training loss
- validation loss
- thời gian mỗi epoch
- số sample
- prompt template version
- dataset version
- model version
- output ví dụ sau mỗi checkpoint nếu có thể

### Vì sao
Nếu quality tụt, bạn cần biết:
- do dataset version nào
- do prompt nào
- do train settings nào

---

## 8. Mục tiêu chất lượng của SFT

Sau SFT, bạn muốn thấy:

1. JSON parse ổn định hơn
2. analysis ít overclaim hơn
3. 3 options tự nhiên hơn
4. 3 options bớt giống nhau
5. score bớt vô lý
6. best option gần người chấm hơn

---

## 9. Những lỗi SFT hay gặp

### Lỗi 1
Model học rất tốt format nhưng vẫn reply cứng.

Nguyên nhân:
- dữ liệu quá formal
- synthetic data quá sạch
- thiếu slang / nhịp chat thật

### Lỗi 2
Model học phân tích quá nặng, reply bị “thông minh quá”

Nguyên nhân:
- analysis trong target quá dài
- rationale quá dài
- prompt khuyến khích giải thích nhiều

### Lỗi 3
Model chọn best option dựa trên wording đẹp

Nguyên nhân:
- best option labels chưa chuẩn
- rubric chưa rõ
- dữ liệu thích câu “hay văn”

### Lỗi 4
3 options ít đa dạng

Nguyên nhân:
- data examples không đa dạng
- prompt không yêu cầu khác biệt
- targets quá giống nhau

---

## 10. Chiến lược prompt trong training

### Prompt style nên dùng
Rõ ràng, ngắn, ít dư thừa.

Ví dụ:

```text
Bạn là trợ lý dating assistant tiếng Việt.
Nhiệm vụ:
1. Phân tích hội thoại thận trọng.
2. Không khẳng định chắc chắn ý định của đối phương khi bằng chứng yếu.
3. Sinh đúng 3 reply ngắn, tự nhiên, không máy móc.
4. Chấm điểm và chọn best option.
5. Trả về JSON hợp lệ.
```

### Không nên
- prompt quá dài
- prompt triết lý
- prompt có chain-of-thought dài

---

## 11. Quy trình train đề xuất

### Bước 1
Train SFT v1 trên dataset sạch, chưa quá lớn nhưng chất lượng cao.

### Bước 2
Chạy eval offline.

### Bước 3
Phân tích lỗi.

### Bước 4
Sửa dataset / guideline.

### Bước 5
Train SFT v2.

---

## 12. Cách quyết định SFT đã đủ hay chưa

SFT đủ tốt để chuyển sang deploy thử nếu:
- JSON ổn định
- naturalness ổn
- overclaim ở mức thấp
- ranking tương đối hợp lý
- Android benchmark còn chấp nhận được

Nếu chưa đạt ở ranking nhưng generation đã ổn:
- cân nhắc preference training sau đó

---

## 13. Kế hoạch thử nghiệm inference

Bạn nên test 2 mode:

### Mode A — full output một lần
- cho model trả toàn bộ JSON

### Mode B — 2 pass
- pass 1: analysis + options
- pass 2: score + best option

### Mục tiêu
Xem mode nào:
- nhanh hơn
- ổn định hơn
- dễ parse hơn
- cho ranking hợp lý hơn

---

## 14. Kết quả mong muốn sau file này

Bạn nên có:
- dataset SFT chuẩn
- notebook train đầu tiên
- checkpoint SFT v1
- báo cáo eval đầu tiên

---

## 15. Việc cần làm tiếp theo

Nếu SFT đã ra chất lượng nền ổn:
mở tiếp:
`07_PREFERENCE_TRAINING_DPO_OR_ORPO.md`
