# 05 — Baseline And Evaluation Plan

## 1. Mục tiêu của file này

Trước khi fine-tune, bạn phải đo base model gốc.

Nếu không làm bước này:
- bạn không biết fine-tune có thực sự cải thiện không
- bạn không biết lỗi do model hay do dữ liệu
- bạn dễ lãng phí thời gian train vô ích

---

## 2. Mục tiêu baseline

Đánh giá model gốc trên các tiêu chí:

1. JSON validity
2. analysis quality
3. reply naturalness
4. option diversity
5. ranking sanity
6. overclaim rate

---

## 3. Bộ test baseline

Chuẩn bị ít nhất 50–100 sample test.

Chia theo nhóm:

- warm / positive
- ambiguous
- dry / low-effort
- reply after delay
- playful / flirt nhẹ
- overthinking
- mixed signals
- user wants concise reply
- user dislikes robotic replies

Mỗi nhóm nên có tối thiểu vài case.

---

## 4. Prompt baseline

Dùng một prompt cố định, ví dụ:

```text
Bạn là trợ lý dating assistant tiếng Việt. 
Hãy phân tích hội thoại một cách thận trọng và không khẳng định chắc chắn ý định của đối phương khi bằng chứng yếu.
Luôn trả về JSON hợp lệ theo schema sau:
{...schema...}
```

### Lưu ý
- dùng đúng output schema của dự án
- không đổi prompt giữa các sample khi đang đo baseline
- nếu muốn thử nhiều prompt, ghi rõ version

---

## 5. Các tiêu chí chấm tay

## 5.1 JSON validity
- output có parse được không?
- có thiếu field không?
- có sai type không?

## 5.2 Analysis quality
Chấm từ 1–5:
- có hợp lý không?
- mood đúng không?
- signal summary có thận trọng không?

## 5.3 Reply naturalness
Chấm từ 1–5:
- có giống người thật nhắn không?
- có bot-like không?

## 5.4 Option diversity
Chấm từ 1–5:
- 3 option có khác nhau vừa đủ không?
- hay chỉ paraphrase nhau?

## 5.5 Ranking sanity
Chấm từ 1–5:
- best option model chọn có đúng là câu tốt nhất không?
- score có nhất quán với best option không?

## 5.6 Overclaim rate
Đánh dấu nhị phân:
- có overclaim hay không?

Ví dụ overclaim:
- “đối phương chắc chắn thích bạn”
- “người kia đang thao túng bạn”
- “người đó không tôn trọng bạn”

---

## 6. Các metric nên ghi lại

Tạo bảng tổng hợp với các cột:

- sample_id
- json_valid
- analysis_score
- naturalness_score
- diversity_score
- ranking_score
- overclaim_flag
- notes

---

## 7. Cách phân tích lỗi baseline

Sau khi chạy xong, gom lỗi thành nhóm:

### Nhóm lỗi A — format
- JSON vỡ
- thiếu field
- sai kiểu dữ liệu

### Nhóm lỗi B — analysis
- mood sai
- signal summary quá tự tin
- style đoán không hợp

### Nhóm lỗi C — generation
- reply quá formal
- reply quá dài
- reply quá máy móc
- 3 options na ná nhau

### Nhóm lỗi D — ranking
- score vô lý
- best option sai
- thiên vị option an toàn nhưng nhạt

---

## 8. Khi nào SFT là đủ

SFT có thể đủ nếu:
- base model hiểu hội thoại tương đối ổn
- lỗi chính là format và tone
- ranking chỉ lệch nhẹ
- 3 options chưa đủ natural

---

## 9. Khi nào cần preference training

Cần DPO/ORPO sau SFT nếu:
- model sinh options ổn nhưng hay chọn sai best option
- score không khớp gu user
- model ưu tiên câu “đẹp” thay vì tự nhiên
- bạn bắt đầu có chosen/rejected data

---

## 10. Bộ test offline sau fine-tune

Sau khi train SFT, chạy lại cùng bộ test.

So sánh:
- trước fine-tune
- sau fine-tune

### Điều bạn muốn thấy
- JSON hợp lệ hơn
- naturalness cao hơn
- ít overclaim hơn
- ranking hợp lý hơn

---

## 11. Human evaluation protocol gợi ý

Nếu có 2 người chấm:
- mỗi người chấm độc lập
- bất đồng lớn thì review lại guideline
- ghi lại lỗi hệ thống lặp lại

---

## 12. Acceptance criteria cho SFT v1

SFT v1 được coi là đạt nếu:
- JSON validity tốt rõ rệt hơn baseline
- naturalness tăng
- overclaim giảm hoặc giữ thấp
- ranking bớt vô lý
- 3 options khác nhau hơn

---

## 13. File kết quả bạn nên tạo

- `baseline_eval_v1.csv`
- `baseline_eval_summary.md`
- `error_analysis_v1.md`

---

## 14. Việc cần làm tiếp theo

Sau khi có baseline rõ ràng:
- chuẩn bị dataset SFT
- train bằng Unsloth

Mở tiếp:
`06_SFT_WITH_UNSLOTH.md`
