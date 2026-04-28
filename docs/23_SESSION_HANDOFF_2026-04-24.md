# Session Handoff - 2026-04-24

## Muc dich cua file nay

File nay la handoff moi cho ngay 2026-04-24, de resume nhanh ma khong can doc lai toan bo qua trinh 2026-04-21 -> 2026-04-24.

Trang thai tong quat cua du an hien tai:

- checkpoint chinh van la `runs/training/sft_v1_schema_forced/`
- promotion gate van la `internal_test_ready`
- Android benchmark gate van `pending`
- viec dang lam hien tai la `Phase 6/8: Android stability + benchmark validation`

## Ket luan ngan gon cua ngay hom nay

Hom nay da tiep tuc nhanh Android runtime branch theo huong overnight-safe:

- giu native baseline:
  - `N_THREADS_MAX = 3`
  - `BATCH_SIZE = 512`
- bo sung `pre-stage thermal guard` truoc:
  - `pass1`
  - `pass2`
  - `pass1_reformat`
  - `pass2_reformat`
- tach timeout theo stage:
  - `pass1 = 150000 ms`
  - `pass2 = 90000 ms`
  - `*_reformat = 45000 ms`
- chay ladder probe `4-case` tren `OnePlus 9R`
- ket qua: branch nay an toan hon ve stability, nhung khong giai duoc blocker chinh la `pass1 throughput collapse`

Noi ngan gon:

- khong con crash trong probe hom nay
- nhung khong dat acceptance de chay tiep `6-case` hoac `10-case`
- overnight branch da dung dung theo stop condition, khong tiep tuc dot may

## Cac thay doi da duoc commit vao workspace

### 1. Runtime thermal/stability orchestration

File chinh:

- `android_runtime/app/src/main/java/com/datingassistant/benchmark/core/BenchmarkEngine.kt`

Da them:

- `pre-stage thermal guard`
- `stage-specific timeout`
- ghi `thermal_guard_wait_ms=...` vao `notes`
- ghi `thermal_guard_abort ...` vao `notes` va `debug.parse_errors`
- tiep tuc giu `inter-case cooldown` da co tu hom truoc

Policy thermal guard hien tai:

- `< 42.0C` -> chay ngay
- `42.0C-43.4C` -> wait `10000 ms`
- `43.5C-44.4C` -> wait `30000 ms`
- `>= 44.5C` -> wait `60000 ms`, toi da `3` lan, sau do fail co kiem soat voi `stage_used = thermal_guard_abort`

Timeout policy hien tai:

- `pass1 = 150000 ms`
- `pass2 = 90000 ms`
- `*_reformat = 45000 ms`
- stage khac giu fallback `120000 ms`

### 2. Test branch hom nay

File test:

- `android_runtime/app/src/test/java/com/datingassistant/benchmark/BenchmarkEngineTest.kt`

Da them test cho:

- guard khong cho khi pin con mat
- guard cho dung muc `10s / 30s / 60s`
- guard abort dung sau `3` lan hot wait
- timeout tach rieng cho `pass1`, `pass2`, va `reformat`

Da xac nhan:

- `.\gradlew.bat testDebugUnitTest` pass
- `.\gradlew.bat assembleDebug` pass

### 3. Runtime native baseline khong doi trong ngay hom nay

File:

- `android_runtime/third_party/llama.cpp/examples/llama.android/lib/src/main/cpp/ai_chat.cpp`

Trang thai baseline van giu:

- `N_THREADS_MAX = 3`
- `BATCH_SIZE = 512`

Ly do:

- day la diem can bang tot nhat da co giua crash va throughput trong cac probe truoc
- hom nay khong tune native them, chi tune orchestration o tang `BenchmarkEngine`

## Artifact quan trong duoc tao ra hom nay

### Probe moi nhat can mo dau tien

Artifact probe hom nay:

- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_guard_stage_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe4_guard_stage_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_guard_stage_v1.txt`

Ket qua tong hop:

- `parse_pass_rate = 0.0`
- `reply_only_fallback_rate = 0.25`
- `controlled_error_rate = 0.75`
- `avg_first_token_latency_ms = 133842.0`
- `avg_end_to_end_latency_ms = 218176.0`
- `temperature_delta_c = 8.3`
- khong co `SIGABRT` / `SIGSEGV` trong logcat probe nay

Chi tiet 4 case:

- `ambiguous__pass1_only` -> `pass1_timeout`
- `ambiguous__pass1_and_pass2` -> `reply_only_fallback` sau `pass1_reformat timeout`
- `reply_after_delay__pass1_only` -> `pass1_timeout`
- `reply_after_delay__pass1_and_pass2` -> `pass1_timeout`

Notes quan trong nhat da xuat hien trong session:

- `thermal_guard_wait_ms=10000 at battery_temp_c=42.7 before pass1_reformat`
- `thermal_guard_wait_ms=10000 at battery_temp_c=42.7 before pass1`
- `thermal_guard_wait_ms=30000 at battery_temp_c=43.6 before pass1`

Y nghia:

- thermal guard dang hoat dong dung
- progress checkpoint dang hoat dong dung
- nhung wait them khong giup throughput du de qua duoc `pass1_timeout`

### Baseline probe truoc do can so sanh

Neu can so sanh branch hom nay voi branch hom qua, mo:

- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_first4_cooldown_probe_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_first4_stability_probe_v4.json`

Tom tat:

- `cooldown_probe_v1`:
  - `parse_pass_rate = 0.25`
  - khong crash
- `guard_stage_v1`:
  - `parse_pass_rate = 0.0`
  - khong crash
  - nhung thong luong xau hon

Ket luan so sanh:

- thermal guard stage-level co loi ve safety
- nhung branch nay khong tot hon ve benchmark quality

## Trang thai gate va toan du an hien tai

Source of truth:

- `runs/training/sft_v1_schema_forced/promotion_gate.json`
- `runs/training/sft_v1_schema_forced/training_run_summary.md`
- `docs/22_SESSION_HANDOFF_2026-04-21.md`

Trang thai hien tai:

- `status = internal_test_ready`
- `benchmark_status = pending`

Y nghia:

- checkpoint da du de internal test sau runtime canonicalizer
- chua du de len `beta_internal_ready`
- blocker hien tai khong nam o training scaffold, export GGUF, hay checkpoint packaging
- blocker hien tai nam o Android runtime throughput/stability

## Device state khi ket thuc ngay hom nay

Da don lai thiet bi:

- app benchmark da `force-stop`
- `benchmark_autorun.flag` da bi xoa
- full pack `10-case` da duoc push lai vao:
  - `/sdcard/Android/data/com.datingassistant.benchmark/files/benchmark/android_benchmark_requests.jsonl`

Y nghia:

- lan sau co the bat dau tu trang thai sach
- khong con subset `4-case` nao bi bo quen tren may

## File nen mo dau tien o phien sau

Theo thu tu:

1. `docs/23_SESSION_HANDOFF_2026-04-24.md`
2. `docs/22_SESSION_HANDOFF_2026-04-21.md`
3. `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_guard_stage_v1.json`
4. `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_guard_stage_v1.txt`
5. `android_runtime/app/src/main/java/com/datingassistant/benchmark/core/BenchmarkEngine.kt`
6. `android_runtime/third_party/llama.cpp/examples/llama.android/lib/src/main/cpp/ai_chat.cpp`

## Viec dang mo nhat hien tai

Viec dang mo nhat hien tai khong con la thermal wait nua.

Ket luan ro rang sau ngay hom nay:

- khong nen tang them `thermal guard wait`
- khong nen mo rong ladder tiep tren branch nay
- can giam tai ngay trong `pass1`

Noi cach khac:

- blocker la `pass1 throughput collapse`
- chu khong con la "khong biet run dang ket o dau"
- cung khong con la "app native crash ngay"

## Buoc tiep theo hop ly nhat

Khong tiep tuc branch thermal guard nay.

Buoc tiep theo hop ly nhat la tao mot branch moi theo huong `reduce pass1 load`, uu tien theo thu tu:

1. cat `predictLength` cho `pass1`
2. rut gon `pass1` prompt tren Android runtime
3. neu can, tao `fast-path Android pass1 contract` gon hon training prompt desktop/Colab

Muc tieu cua branch tiep theo:

- giu `N_THREADS_MAX = 3`
- khong tang them guard wait
- lap lai ladder:
  - Probe A `4-case`
  - neu pass acceptance moi len `6-case`
  - sau do moi den `10-case`

Acceptance de branch tiep theo moi duoc di tiep:

- khong co `SIGABRT` / `SIGSEGV`
- it nhat `2/4` case khong roi vao `pass1_timeout`
- progress checkpoint van day du

## Quy tac resume de khong di lech

1. Khong chay full `10-case` ngay tren branch hien tai.
2. Khong tang them `thermal_guard_wait_ms` nua tren branch nay.
3. Khong dua benchmark branch nay vao promotion gate.
4. Khong mo `sft_v2` hoac `preference_v1` truoc khi Android Phase 6 on dinh hon.
5. Chi chay tiep ladder neu branch moi cho thay `pass1` nhe hon that.

## Cau lenh resume nhanh

Neu muon bat dau lai tu Android runtime branch sau khi sua code:

```powershell
cd C:\Users\Admin\Downloads\dating_assistant_model_plan_md\dating-assistant-model\android_runtime
.\gradlew.bat testDebugUnitTest assembleDebug
```

Neu muon xem lai artifact hom nay:

```powershell
cd C:\Users\Admin\Downloads\dating_assistant_model_plan_md\dating-assistant-model
Get-Content runs\training\sft_v1_schema_forced\benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_guard_stage_v1.json
Get-Content runs\training\sft_v1_schema_forced\benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_guard_stage_v1.txt
```

## Update 2026-04-27 - reduce pass1 load

Ngay 2026-04-27 da tiep tuc dung huong da chot trong handoff nay: khong tang thermal wait nua, ma giam tai `pass1`.

Thay doi runtime da thuc hien:

- cat `PASS1_PREDICT_LENGTH` xuong `224`
- them Android fast prompt `configs/prompts/pass_1_android_fast_v1.txt`
- bat `compactPass1Input = true` cho GGUF pass1 prompt formatter
- tat `pass1ReformatEnabled` cho GGUF benchmark engine de khong dot them `45s` reformat sau khi parse fail
- giu native baseline `N_THREADS_MAX = 3`, `BATCH_SIZE = 512`

Da xac nhan build/test:

- `.\gradlew.bat testDebugUnitTest assembleDebug` pass

Probe A moi nhat:

- device: `OnePlus 9R`
- artifact suffix: `probe4_pass1_fast_v4`
- completed `4/4`
- `parse_pass_rate = 0.0`
- `reply_only_fallback_rate = 1.0`
- `controlled_error_rate = 0.0`
- `pass1_timeout_cases = 0`
- `avg_first_token_latency_ms = 20348.25`
- `avg_end_to_end_latency_ms = 85565.5`
- logcat khong co `SIGABRT/SIGSEGV/FATAL EXCEPTION`

Probe A dat acceptance stability, nen da len Probe B:

- device: `OnePlus 9R`
- artifact suffix: `probe6_pass1_fast_v4`
- completed `6/6`
- `parse_pass_rate = 0.0`
- `reply_only_fallback_rate = 1.0`
- `controlled_error_rate = 0.0`
- `pass1_timeout_cases = 0`
- `avg_first_token_latency_ms = 19233.33`
- `avg_end_to_end_latency_ms = 87255.67`
- logcat khong co `SIGABRT/SIGSEGV/FATAL EXCEPTION`

Ket luan moi:

- branch `reduce pass1 load` da giai duoc blocker `pass1_timeout` trong Probe A/B
- branch nay chua giai duoc `parse_pass_rate` vi output fast prompt dang mismatch voi strict parser
- loi parse lap lai nhieu nhat la thieu `scores` va `total_score` trong `options`
- cac loi phu gom enum/analysis invalid, rationale trong, va mot so JSON malformed gan option thu 2/3

Artifact 2026-04-27 nen mo dau tien:

- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_fast_v4.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_fast_v4.txt`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe6_pass1_fast_v4.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe6_pass1_fast_v4.txt`

Quy tac tiep theo:

- khong chay full `10-case` ngay
- khong dua artifact `pass1_fast_v4` vao promotion gate vi parse van `0.0`
- sua mismatch pass1 schema nhe nhat truoc, uu tien them lai minimal `scores/total_score` vao fast prompt hoac canonicalize `{reply,rationale}` neu muon giu prompt ngan
- sau khi sua, build/test lai va chay Probe A `4-case` tren `OnePlus 9R`

Device cleanup da lam sau probe:

- app benchmark da `force-stop`
- `benchmark_autorun.flag` da bi xoa
- full benchmark pack da duoc push lai vao `/sdcard/Android/data/com.datingassistant.benchmark/files/benchmark/android_benchmark_requests.jsonl`

## Update 2026-04-27 - pass1_schema_v1

Sau `pass1_fast_v4`, da implement tiep `pass1_schema_v1` de sua mismatch schema nhung van giu runtime nhe.

Thay doi:

- sua `configs/prompts/pass_1_android_fast_v1.txt` de khoa analysis enum co dinh va yeu cau rationale khong rong
- them near-miss alias parser cho cac enum da thay trong artifact `pass1_fast_v4`
- near-miss projection fill rationale mac dinh khi `reply` co noi dung nhung `rationale` rong

Da xac nhan:

- `.\gradlew.bat testDebugUnitTest assembleDebug` pass

Probe A `probe4_pass1_schema_v1` tren `OnePlus 9R`:

- completed `4/4`
- aggregate `parse_pass_rate = 0.0`
- pass1 success `1/4`
- `reply_only_fallback_rate = 0.5`
- `controlled_error_rate = 0.5`
- `pass1_timeout_cases = 0`
- `avg_first_token_latency_ms = 72279.25`
- `avg_end_to_end_latency_ms = 131025.5`
- logcat khong co `SIGABRT/SIGSEGV/FATAL EXCEPTION`

Ket luan:

- Probe A khong dat acceptance, nen khong chay Probe B
- timeout/crash van on, nhung prompt schema v1 lam output dai/cham hon
- loi moi lap lai: model dong root sau `analysis`, roi sinh array options rieng ben ngoai object
- mot case pass1 strict duoc, nhung sau do `pass2_timeout`

Artifact moi:

- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_schema_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_schema_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_schema_v1.txt`

Buoc tiep theo:

- khong chay full `10-case`
- khong chay Probe B tu artifact nay
- lam `pass1_schema_v2`: prompt ngan hon, ep mot root object duy nhat co `"options"`; neu can, them soft projection cuu pattern `{analysis}{newline}[options]` khi repair an toan

Device cleanup da lam sau `pass1_schema_v1`:

- app benchmark da `force-stop`
- `benchmark_autorun.flag` da bi xoa
- full benchmark pack da duoc push lai len device

## Update 2026-04-27 - pass1_schema_v2

Da implement `pass1_schema_v2` theo huong xu ly pattern model tach `analysis` va options array:

- prompt Android fast doi sang ASCII-only va rut gon `signal_summary` thanh `unclear_signal_keep_light`
- them parser projection `detached_options_projection`
- them unit test cho detached options pass/fail
- `.\gradlew.bat testDebugUnitTest assembleDebug` pass

Probe A `probe4_pass1_schema_v2` tren `OnePlus 9R`:

- completed `4/4`
- aggregate `parse_pass_rate = 0.0`
- pass1 success `0/4`
- `reply_only_fallback_rate = 1.0`
- `controlled_error_rate = 0.0`
- `pass1_timeout_cases = 0`
- `avg_first_token_latency_ms = 18890.75`
- `avg_end_to_end_latency_ms = 61254.75`
- logcat khong co `SIGABRT/SIGSEGV/FATAL EXCEPTION`

Ket luan:

- Probe A khong dat acceptance, nen khong chay Probe B
- `schema_v2` nhanh hon `schema_v1`, nhung parse te hon
- loi moi: model thuong bo schema root va chi sinh `{"reply":"...","rationale":"..."}`
- detached projection dung trong unit test nhung khong duoc dung tren device vi raw output khong con la `{analysis}\n[options]`

Artifact moi:

- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_schema_v2.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_schema_v2.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_schema_v2.txt`

Device cleanup da lam sau `pass1_schema_v2`:

- app benchmark da `force-stop`
- `benchmark_autorun.flag` da bi xoa
- full benchmark pack da duoc push lai len device

Buoc tiep theo:

- lam `pass1_schema_v3`, khong chay Probe B hay full `10-case`
- prompt v3 khong nen noi "fill only reply/rationale" vi da lam model rut gon thanh single reply object
- ep full root object co `analysis + options`, van compact
- can nhac tang nhe `PASS1_PREDICT_LENGTH` len `256` neu prompt v3 van bi cut option 3

## Update 2026-04-27 - pass1_schema_v3

Da implement `pass1_schema_v3`:

- prompt Android fast doi sang dang "copy this full object shape"
- bo wording "fill only reply/rationale"
- tang `PASS1_PREDICT_LENGTH` tu `224` len `256`
- giu parser projection/alias hien co, khong them rescue cho single `{reply,rationale}`
- `.\gradlew.bat testDebugUnitTest assembleDebug` pass

Probe A `probe4_pass1_schema_v3` tren `OnePlus 9R`:

- completed `4/4`
- aggregate `parse_pass_rate = 0.5`
- pass1 success `4/4`
- `reply_only_fallback_rate = 0.0`
- `controlled_error_rate = 0.5`
- `pass1_timeout_cases = 0`
- `avg_first_token_latency_ms = 106648.0`
- `avg_end_to_end_latency_ms = 138340.75`
- logcat khong co `SIGABRT/SIGSEGV/FATAL EXCEPTION`

Probe A dat dieu kien pass1 nen da chay Probe B `probe6_pass1_schema_v3`:

- completed `6/6`
- aggregate `parse_pass_rate = 0.1667`
- pass1 success `3/6`
- `reply_only_fallback_rate = 0.3333`
- `controlled_error_rate = 0.5`
- `pass1_timeout_cases = 0`
- `avg_first_token_latency_ms = 89093.17`
- `avg_end_to_end_latency_ms = 161796.5`
- logcat khong co `SIGABRT/SIGSEGV/FATAL EXCEPTION`

Ket luan:

- `schema_v3` la branch dau tien lam pass1 Probe A dat `4/4`
- Probe B van chua du on dinh de chay full pack
- loi con lai la malformed/truncated JSON va repetition, ro nhat o `dry_low_effort`
- pass2 van timeout o `pass1_and_pass2`, lam aggregate parse pass thap hon pass1 success

Artifact moi:

- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_schema_v3.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_schema_v3.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_schema_v3.txt`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe6_pass1_schema_v3.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe6_pass1_schema_v3.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe6_pass1_schema_v3.txt`

Device cleanup da lam sau `pass1_schema_v3`:

- app benchmark da `force-stop`
- `benchmark_autorun.flag` da bi xoa
- full benchmark pack da duoc push lai len device
- pin cuoi run khoang `44.3C`, nen de nguoi truoc probe tiep theo

Buoc tiep theo:

- khong chay full `10-case`
- lam `pass1_schema_v4`: giu full root object, nhung rut ngan reply/rationale de giam repetition va malformed JSON
- acceptance moi de len Probe B nen la pass1 success `>= 3/4`, no timeout, no crash

## Update 2026-04-27 - pass1_schema_v4

Da implement `pass1_schema_v4`:

- giu full root object `analysis + options`
- prompt pass1 ngan hon, rationale co dinh `"fits tone"`
- them regression test de khong quay lai wording `fill only reply/rationale` hoac `why reply`
- giu `PASS1_PREDICT_LENGTH = 256`
- `.\gradlew.bat testDebugUnitTest assembleDebug` pass

Probe A `probe4_pass1_schema_v4` tren `OnePlus 9R`:

- completed `4/4`
- aggregate `parse_pass_rate = 0.5`
- pass1 success `4/4`
- `reply_only_fallback_rate = 0.0`
- `controlled_error_rate = 0.5`
- `pass1_timeout_cases = 0`
- `avg_first_token_latency_ms = 95327.5`
- `avg_end_to_end_latency_ms = 121796.75`
- logcat khong co `SIGABRT/SIGSEGV/FATAL EXCEPTION`

Probe A dat acceptance nen da chay Probe B `probe6_pass1_schema_v4`:

- completed `6/6`
- aggregate `parse_pass_rate = 0.5`
- pass1 success `4/6`
- `reply_only_fallback_rate = 0.1667`
- `controlled_error_rate = 0.3333`
- `pass1_timeout_cases = 0`
- `avg_first_token_latency_ms = 52554.67`
- `avg_end_to_end_latency_ms = 150244.17`
- logcat khong co `SIGABRT/SIGSEGV/FATAL EXCEPTION`

Khong chay full `10-case`.

So voi `schema_v3`:

- pass1 success Probe B tang `3/6 -> 4/6`
- aggregate parse pass tang `0.1667 -> 0.5`
- first-token trung binh giam `89093 ms -> 52555 ms`

Loi con lai:

- pass1 fail khi may nong `44C+`, chu yeu malformed/repetition trong `reply_after_delay__pass1_and_pass2` va `dry_low_effort__pass1_and_pass2`
- pass2 timeout van lam cac case `pass1_and_pass2` fail du pass1 strict

Artifact moi:

- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_schema_v4.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_schema_v4.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_schema_v4.txt`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe6_pass1_schema_v4.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe6_pass1_schema_v4.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe6_pass1_schema_v4.txt`

Device cleanup da lam sau `pass1_schema_v4`:

- app benchmark da `force-stop`
- `benchmark_autorun.flag` da bi xoa
- full benchmark pack da duoc push lai len device
- pin cuoi run khoang `44.0C`, nen de nguoi truoc probe tiep

Buoc tiep theo khuyen nghi:

- khong chay full `10-case` ngay
- uu tien tach branch giam tai `pass2_timeout`
- neu tiep tuc pass1 thi chi lam `schema_v5` nho: rao chan reply ngan hon hoac safe repair rat hep cho malformed JSON an toan

## One-line status

Tinh den cuoi ngay 2026-04-27: `pass1_schema_v4` da dat Probe A `4/4` va Probe B `4/6` pass1 success, khong pass1 timeout/crash; chua chay full pack vi pass2 timeout va hot-run malformed JSON van con.
