# 18 — Android Runtime And Integration Plan

File này biến phần deploy trong `08` và `14` thành kế hoạch build runtime app thực tế.

Mục tiêu:
- làm cho model chạy được trên Android theo contract 2-pass
- parse được output ổn định
- có retry/fallback đủ an toàn
- benchmark được chất lượng và hiệu năng trên thiết bị thật

---

## 1. Phạm vi của phase này

Phase Android runtime phải làm:
- tích hợp model GGUF
- build pass 1 và pass 2 prompts
- parse/validate output
- merge output cuối
- benchmark trên thiết bị thật
- log lỗi inference

Phase này chưa cần:
- UI polished
- analytics production đầy đủ
- remote serving

---

## 2. Các module runtime cần có

Tạo các module logic sau:
- `ModelLoader`
- `PromptFormatter`
- `Pass1Runner`
- `Pass2Runner`
- `JsonParser`
- `SchemaValidator`
- `OutputMerger`
- `RetryHandler`
- `FallbackHandler`
- `BenchmarkRecorder`

Nếu app codebase chưa tồn tại, ít nhất phải có design doc hoặc interface draft cho từng module này.

---

## 3. Luồng chạy chuẩn

### Luồng mặc định

1. app nhận input inference chuẩn
2. normalize input
3. gọi pass 1
4. strict parse pass 1
5. nếu pass 1 hợp lệ và màn hình cần ranking:
   - build pass 2 input
   - gọi pass 2
   - parse pass 2
   - merge final output
6. nếu màn hình chỉ cần gợi ý reply:
   - có thể dừng ở pass 1

### Rule

- pass 2 không được tự sinh lại options mới
- pass 2 chỉ chấm các option từ pass 1
- final output phải luôn merge từ kết quả hợp lệ gần nhất

---

## 4. Parse and fallback flow

Thứ tự xử lý lỗi bắt buộc:

1. strict parse
2. soft parse / repair
3. nếu fail, chạy `1` lần reformat prompt
4. nếu vẫn fail nhưng trích được reply hợp lệ, trả `reply_only_fallback`
5. nếu không trích được reply, trả controlled error

`reply_only_fallback` nên có:
- `reply`
- `source = fallback`
- `reason = parse_failure`

### Logging bắt buộc

Mỗi lỗi parse phải log:
- model version
- quantization
- prompt version
- pass number
- failure stage
- raw output path hoặc truncated raw output

---

## 5. Benchmark plan

### Phải benchmark ít nhất 3 bản quantization

- bản ưu tiên tốc độ
- bản cân bằng
- bản ưu tiên chất lượng

### Chỉ số bắt buộc

- first load time
- first token latency
- end-to-end latency
- peak RAM
- nhiệt
- pin

### Benchmark cases

Chuẩn bị benchmark set nhỏ nhưng thật:
- ambiguous
- reply_after_delay
- dry_low_effort
- light_flirt
- overthinking

Mỗi case phải chạy:
- pass 1 only
- pass 1 + pass 2

---

## 6. Gating cho beta nội bộ

Chỉ lên beta nội bộ nếu:
- chạy được trên ít nhất `2–3` thiết bị mục tiêu
- final output parse pass đủ cao
- latency còn bám mục tiêu `2–3 giây` ở cấu hình được chọn
- nhiệt và pin không quá tệ
- fallback path không làm app rơi vào trạng thái mơ hồ

---

## 7. Lỗi thường gặp

- prompt pass 2 làm model sinh lại options
- parser chỉ parse được final shape mà không parse được intermediate shape
- retry vô hạn làm phá latency
- benchmark bằng prompt toy nên số liệu đẹp giả
- không log raw output nên không debug được parse fail

---

## 8. Việc cần làm tiếp theo

Khi Android runtime chạy được với model SFT đầu tiên:
- sang `19_DELIVERY_ROADMAP_AND_WORK_BREAKDOWN.md`

Nếu runtime chưa ổn:
- xem lại:
  - prompt size
  - output verbosity
  - quantization choice
  - parser/fallback implementation
