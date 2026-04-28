# Quick Handoff - 2026-04-27

1. Du an dang o `Phase 6/8: Android stability + benchmark validation`, checkpoint chinh la `runs/training/sft_v1_schema_forced/`.
2. Promotion gate van la `internal_test_ready`; `benchmark_status = pending`, chua du dieu kien len `beta_internal_ready`.
3. Native/runtime baseline van giu:
   - `N_THREADS_MAX = 3`
   - `BATCH_SIZE = 512`
   - `PASS1_PREDICT_LENGTH = 256`
   - `pass1ReformatEnabled = false`
   - thermal guard va stage timeout giu nguyen
4. Hom nay da implement `pass1_schema_v4`:
   - giu full root object `analysis + options`
   - prompt pass1 ngan hon, rationale co dinh `"fits tone"`
   - prompt regression test dam bao khong quay lai wording `fill only reply/rationale` hoac `why reply`
5. Da chay `.\gradlew.bat testDebugUnitTest assembleDebug`: pass.
6. Probe A `4-case` tren `OnePlus 9R`, artifact suffix `probe4_pass1_schema_v4`:
   - completed `4/4`
   - aggregate `parse_pass_rate = 0.5`
   - pass1 success `4/4`
   - `reply_only_fallback_rate = 0.0`
   - `controlled_error_rate = 0.5`
   - `pass1_timeout_cases = 0`
   - `avg_first_token_latency_ms = 95327.5`
   - `avg_end_to_end_latency_ms = 121796.75`
   - logcat khong co `SIGABRT/SIGSEGV/FATAL EXCEPTION`
7. Probe A dat acceptance, nen da chay Probe B `6-case`, artifact suffix `probe6_pass1_schema_v4`.
8. Probe B `6-case` tren `OnePlus 9R`:
   - completed `6/6`
   - aggregate `parse_pass_rate = 0.5`
   - pass1 success `4/6`
   - `reply_only_fallback_rate = 0.1667`
   - `controlled_error_rate = 0.3333`
   - `pass1_timeout_cases = 0`
   - `avg_first_token_latency_ms = 52554.67`
   - `avg_end_to_end_latency_ms = 150244.17`
   - logcat khong co `SIGABRT/SIGSEGV/FATAL EXCEPTION`
9. Khong chay full `10-case`.
10. So voi `schema_v3`, `schema_v4` tot hon o Probe B:
    - pass1 success tang tu `3/6` len `4/6`
    - aggregate parse pass tang tu `0.1667` len `0.5`
    - first-token trung binh giam tu `89093 ms` xuong `52555 ms`
11. Diagnosis hien tai:
    - pass1 da on o Probe A va kha hon o Probe B, nhung van fail khi may nong `44C+`
    - fail con lai la malformed/repetition trong `reply_after_delay__pass1_and_pass2` va `dry_low_effort__pass1_and_pass2`
    - pass2 van timeout trong case `pass1_and_pass2`, lam aggregate parse pass thap hon pass1 success
12. Device cleanup da lam:
    - app benchmark da `force-stop`
    - `benchmark_autorun.flag` da bi xoa
    - full benchmark pack da duoc push lai len device
    - pin cuoi run khoang `44.0C`, nen de nguoi truoc probe tiep
13. Buoc tiep theo khong phai full pack. Can lam `pass1_schema_v5` hoac tach rieng `pass2_timeout`:
    - neu tiep tuc pass1: giu prompt v4, them rao chan ngan hon cho `reply` nhu `max 8 words`, hoac them parser-safe repair cho loi du 3 option nhung extra brace/quote nho neu an toan
    - neu xu ly pass2: giam pass2 load/timeout branch rieng vi pass2 timeout dang lam `pass1_and_pass2` fail du pass1 strict
    - khuyen nghi tiep theo: lam pass2 load reduction rieng sau khi de may nguoi, vi pass1 Probe B da dat `4/6` va khong timeout
14. Da implement `pass2_fast_v1`:
    - them `configs/prompts/pass_2_android_fast_v1.txt`, ASCII-only va compact
    - `DefaultPromptFormatter` co `compactPass2Input`, chi dua `analysis.intent`, `analysis.signal_summary`, va `options[{reply,rationale}]` vao pass2 user prompt
    - GGUF runtime dung `PASS2_PROMPT_ASSET = "pass_2_android_fast_v1.txt"`
    - giam `PASS2_PREDICT_LENGTH` tu `224` xuong `128`
    - giu nguyen pass1 schema v4, native baseline, thermal guard, stage timeout, parser pass2
15. Da chay `.\gradlew.bat testDebugUnitTest assembleDebug`: pass sau thay doi pass2.
16. Probe A `4-case` tren `OnePlus 9R`, artifact suffix `probe4_pass2_fast_v1`:
    - bat dau khi pin khoang `39.5C`
    - tien trinh dat toi `3/4`, dang o case `reply_after_delay__pass1_and_pass2`
    - sau do app bi native crash va process restart, PID doi tu `4233` sang `7770`
    - session JSON bi autorun intent restart ghi de thanh session moi `0/4`, nen progress JSON/logcat la artifact chinh de doc run nay
    - logcat co `SIGABRT`, `SuspendAll timeout`, native backtrace vao `libggml-cpu.so` (`ggml_vec_dot_q6_K_q8_K`, `ggml_compute_forward_mul_mat`)
    - crash xay ra luc dang generate pass1 prompt cho `reply_after_delay`, chua du bang chung de ket luan pass2 fast path co/khong giam timeout
    - Probe A fail acceptance vi co native crash; khong chay Probe B va khong chay full `10-case`
17. Cleanup sau Probe A da lam:
    - app benchmark da `force-stop`
    - `benchmark_autorun.flag` da bi xoa
    - full benchmark pack da duoc push lai len device
    - pin sau cleanup khoang `42.0C`
18. Buoc tiep theo nen la native stability mini-branch, khong tiep tuc pass2 ladder ngay:
    - sua script/flow autorun probe chi dung file flag, khong dung `--ez autorun true`, de crash restart khong ghi de session cu
    - can nhac baseline an toan hon cho OnePlus 9R: `N_THREADS_MAX = 2` hoac giam batch, nhung chi test mot bien moi moi lan
    - chay lai Probe A 4-case sau khi may nguoi duoi `40C`
    - chi quay lai pass2_fast_v1 Probe B khi Probe A khong crash
19. Da implement native stability mini-branch `threads2_pass2_fast_v1`:
    - doi `N_THREADS_MAX = 2` trong native `ai_chat.cpp`
    - giu `N_THREADS_MIN = 2`, `BATCH_SIZE = 512`, context size, sampler, prompt, parser, predict length
    - giu `pass1_schema_v4` va `pass2_fast_v1`
    - flow probe doi sang file-flag only, khong dung `--ez autorun true`
20. Da chay `.\gradlew.bat testDebugUnitTest assembleDebug`: pass; native CMake debug APK da rebuild.
21. Probe A `4-case` tren `OnePlus 9R`, artifact suffix `probe4_threads2_pass2_fast_v1`:
    - bat dau khi pin khoang `35.0C`
    - completed `4/4`
    - aggregate `parse_pass_rate = 0.75`
    - pass1 success `3/4`
    - `pass1_timeout_cases = 0`
    - `pass2_timeout_cases = 0`
    - pass2 non-timeout `2/2`
    - `reply_only_fallback_rate = 0.0`
    - `controlled_error_rate = 0.25`
    - `avg_first_token_latency_ms = 26511.5`
    - `avg_end_to_end_latency_ms = 126384.25`
    - battery temp tang `35.2C -> 42.6C`
    - logcat khong co `SIGABRT/SIGSEGV/FATAL EXCEPTION`
    - Probe A dat acceptance nen da chay Probe B
    - luu y: logcat khong bat duoc dong `Using 2 threads`, nhung APK da rebuild sau khi doi native constant
22. Probe B `6-case` tren `OnePlus 9R`, artifact suffix `probe6_threads2_pass2_fast_v1`:
    - bat dau sau cooldown, pin khoang `39.8C`
    - completed `2/6`, sau do stall lau o `reply_after_delay__pass1_only`
    - app/process van song, khong crash, nhung progress khong tang qua nhieu poll
    - stopped controlled bang `force-stop` de tranh dot may
    - session in-progress luc dung: `completed_cases = 2`, `current_case_id = reply_after_delay__pass1_only`
    - completed-only metrics: `parse_pass_rate = 0.5`, pass1 success `1/2`, `pass1_timeout_cases = 0`, `pass2_timeout_cases = 0`
    - logcat khong co `SIGABRT/SIGSEGV/FATAL EXCEPTION`
23. Ket luan moi:
    - `N_THREADS_MAX = 2` giai quyet crash trong Probe A va lam pass2 fast path hoat dong tot hon o 4-case
    - nhung 2 threads co nguy co throughput stall trong Probe B khi den case 3
    - khong chay full `10-case`; chua du dieu kien quay lai promotion gate
    - buoc tiep theo nen la stability/perf compromise: giu file-flag-only artifact flow, thu mot bien duy nhat nhu `BATCH_SIZE = 256` voi `N_THREADS_MAX = 2`, hoac them watchdog native-hang/long-stage cutoff de dung session sach hon
24. Da implement mini-branch `threads2_batch256_pass2_fast_v1`:
    - doi `BATCH_SIZE = 256` trong native `ai_chat.cpp`
    - giu `N_THREADS_MAX = 2`, `PASS1_PREDICT_LENGTH = 256`, `PASS2_PREDICT_LENGTH = 128`
    - khong sua prompt, parser, model, retry policy, promotion gate
    - `.\gradlew.bat testDebugUnitTest assembleDebug` pass; native CMake debug APK da rebuild
25. Probe A `4-case` tren `OnePlus 9R`, artifact suffix `probe4_threads2_batch256_pass2_fast_v1`:
    - bat dau khi pin khoang `37.1C`
    - completed `3/4`, sau do stall lau o `reply_after_delay__pass1_and_pass2`
    - case 3 `reply_after_delay__pass1_only` da qua duoc, khac voi branch batch512 bi stall o case 3 trong Probe B
    - stopped controlled sau nhieu poll khong tien trien
    - completed-only metrics: `parse_pass_rate = 1.0`, pass1 success `3/3`, `pass1_timeout_cases = 0`, `pass2_timeout_cases = 0`
    - logcat khong co `SIGABRT/SIGSEGV/FATAL EXCEPTION`
    - Probe A khong dat acceptance vi khong completed `4/4`, nen khong chay Probe B
26. Ket luan moi sau batch256:
    - `BATCH_SIZE = 256` khong tao crash, nhung khong giai quyet stall du dieu kien Probe A
    - stall da chuyen tu case 3 sang case 4, nen van la long-stage/native generation stall chua co fail-sach
    - buoc tiep theo khuyen nghi: them watchdog/long-stage cutoff o tang app/probe de stage nao qua nguong se fail co artifact thay vi treo; chua nen tune tiep native bien moi
27. Da implement watchdog/long-stage cutoff branch `watchdog_threads2_batch256_pass2_fast_v1`:
    - them `StageTimeoutInterruptor` vao runtime interface
    - `BenchmarkEngine` goi interrupt khi stage timeout, song song voi `withTimeout`
    - GGUF runtime truyen interrupt xuong `InferenceEngine.requestCancelGeneration()`
    - `InferenceEngineImpl` them `requestCancelGeneration()` va native `requestCancelGenerationNative()`
    - native `ai_chat.cpp` them atomic cancel flag, check giua decode batches va token generation
    - giu `N_THREADS_MAX = 2`, `BATCH_SIZE = 256`, `PASS1_PREDICT_LENGTH = 256`, `PASS2_PREDICT_LENGTH = 128`
    - them unit test `run_interruptsStage_whenStageTimeouts`
    - `.\gradlew.bat testDebugUnitTest assembleDebug` pass
28. Probe A `4-case` tren `OnePlus 9R`, artifact suffix `probe4_watchdog_threads2_batch256_pass2_fast_v1`:
    - bat dau khi pin khoang `34.6C`
    - completed `4/4`
    - aggregate `parse_pass_rate = 0.75`
    - pass1 success `3/4`
    - `pass1_timeout_cases = 0`
    - `pass2_timeout_cases = 0`
    - `controlled_error_rate = 0.0`
    - logcat khong co `SIGABRT/SIGSEGV/FATAL EXCEPTION`
    - Probe A dat acceptance nen da chay Probe B
29. Probe B `6-case` tren `OnePlus 9R`, artifact suffix `probe6_watchdog_threads2_batch256_pass2_fast_v1`:
    - bat dau sau cooldown, pin khoang `39.7C`
    - completed `6/6`
    - aggregate `parse_pass_rate = 0.5`
    - pass1 success `3/6`
    - `pass1_timeout_cases = 0`
    - `pass2_timeout_cases = 0`
    - `reply_only_fallback_rate = 0.3333`
    - `controlled_error_rate = 0.1667`
    - `avg_first_token_latency_ms = 25133.5`
    - `avg_end_to_end_latency_ms = 130527.17`
    - `temperature_delta_c = 3.8`
    - logcat khong co `SIGABRT/SIGSEGV/FATAL EXCEPTION`
    - probe khong stall; case 6 ket thuc binh thuong
30. Ket luan moi sau watchdog:
    - blocker native crash/stall tren `OnePlus 9R` da cai thien ro: Probe B `6/6` hoan tat, khong timeout/crash
    - watchdog chua can trigger tren Probe B vi stage da ket thuc binh thuong, nhung unit test xac nhan interrupt path
    - blocker tiep theo quay lai pass1 parse quality khi may am len: `reply_after_delay__pass1_and_pass2`, `dry_low_effort__pass1_only`, `dry_low_effort__pass1_and_pass2` fail do malformed/repetition trong `options[*].reply`
    - khong chay full `10-case` ngay trong buoc nay vi parse pass Probe B chi `0.5` va pin cuoi probe khoang `42.7C`
    - buoc tiep theo nen la `pass1_schema_v5` nho: giam repetition/malformed khi may nong, hoac parser-safe repair rat hep cho malformed quoted reply neu co the chung minh an toan
31. Da implement `pass1_schema_v5` nho:
    - chi sua `configs/prompts/pass_1_android_fast_v1.txt`
    - reply trong skeleton doi sang default ASCII Vietnamese khong dau: `Ke them di nha`, `Nghe cung on do`, `De bua nao tinh tiep`
    - them rang buoc: reply khong dau, toi da `6` tu, khong lap tu trong cung reply, neu khong chac thi copy 3 default replies
    - khong sua parser, native, model, retry policy, promotion gate
    - cap nhat regression test prompt de khoa `without accents`, `max 6 words`, `Do not repeat any word`
    - `.\gradlew.bat testDebugUnitTest assembleDebug` pass
32. Probe A `4-case` tren `OnePlus 9R`, artifact suffix `probe4_pass1_schema_v5`:
    - bat dau khi pin khoang `39.3C`
    - app tao session va load model xong (`first_load_time_ms = 2453`) nhung crash native truoc khi co progress/case result
    - session: `completed_cases = 0/4`, `current_case_id = ambiguous__pass1_only`, `cases = []`, `in_progress = true`
    - khong co `benchmark_progress_latest.json` vi crash truoc checkpoint progress
    - logcat co `Fatal signal 6 (SIGABRT)` trong `DefaultDispatch`
    - native stack top: `libggml-cpu.so` `ggml_vec_dot_q6_K_q8_K+136`, sau do `ggml_compute_forward_mul_mat`
    - da force-stop, xoa `benchmark_autorun.flag`, va push lai full `android_benchmark_requests.jsonl`
    - pin sau cleanup khoang `37.3C`
33. Ket luan moi sau `pass1_schema_v5`:
    - prompt v5 da build/test pass nhung chua duoc validate tren device vi native crash som
    - day khong phai loi parse pass1; crash xay ra truoc khi co raw output dau tien
    - khong chay Probe B/full `10-case`
    - buoc tiep theo nen quay lai native stability: tao mini-branch rieng giam rui ro `ggml_vec_dot_q6_K_q8_K`, vi crash da quay lai ngay ca voi `N_THREADS_MAX=2` va `BATCH_SIZE=256`
    - ung vien an toan tiep theo: giam native song song hon nua neu kha thi `N_THREADS_MAX=1`/tat OpenMP cho probe, hoac build variant khong dung optimized dot path; chi chon mot bien cho moi probe
34. Da implement native stability branch `openmp_off_pass1_schema_v5`:
    - them `-DGGML_OPENMP=OFF` vao Android CMake arguments
    - giu `N_THREADS_MIN/MAX = 2`, `BATCH_SIZE = 256`, `PASS1_PREDICT_LENGTH = 256`, `PASS2_PREDICT_LENGTH = 128`
    - giu `pass1_schema_v5`, `pass2_fast_v1`, thermal guard, stage timeout, watchdog/cancel path
    - `.\gradlew.bat clean testDebugUnitTest assembleDebug` pass
    - APK debug khong con packaged `lib/arm64-v8a/libomp.so`
    - CMake cache moi ghi `GGML_OPENMP:BOOL=OFF`
35. Probe A `4-case` tren `OnePlus 9R`, artifact suffix `probe4_openmp_off_pass1_schema_v5`:
    - bat dau khi pin khoang `32.6C`
    - completed `4/4`
    - aggregate `parse_pass_rate = 1.0`
    - pass1 success `4/4`
    - `pass1_timeout_cases = 0`
    - `pass2_timeout_cases = 0`
    - `reply_only_fallback_rate = 0.0`
    - `controlled_error_rate = 0.0`
    - `avg_first_token_latency_ms = 18896.0`
    - `avg_end_to_end_latency_ms = 107553.0`
    - battery temp tang `32.6C -> 41.2C`
    - logcat khong co `SIGABRT/SIGSEGV/FATAL EXCEPTION/libomp.so/ggml_vec_dot/SuspendAll timeout`
    - `benchmark_progress_latest.json` khong duoc tao tren device; session JSON van day du completed cases
36. Probe B `6-case` tren `OnePlus 9R`, artifact suffix `probe6_openmp_off_pass1_schema_v5`:
    - bat dau sau cooldown khi pin khoang `39.7C`
    - completed `6/6`
    - aggregate `parse_pass_rate = 1.0`
    - pass1 success `6/6`
    - `pass1_timeout_cases = 0`
    - `pass2_timeout_cases = 0`
    - `reply_only_fallback_rate = 0.0`
    - `controlled_error_rate = 0.0`
    - `avg_first_token_latency_ms = 20930.5`
    - `avg_end_to_end_latency_ms = 137136.33`
    - battery temp tang `39.7C -> 43.9C`
    - logcat khong co `SIGABRT/SIGSEGV/FATAL EXCEPTION/libomp.so/ggml_vec_dot/SuspendAll timeout`
    - `benchmark_progress_latest.json` khong duoc tao tren device; session JSON van day du completed cases
37. Ket luan moi sau `openmp_off_pass1_schema_v5`:
    - tat OpenMP da xu ly crash/stall tren `OnePlus 9R` o ladder `4-case` va `6-case`
    - `pass1_schema_v5` da duoc validate tot hon: strict parse pass `6/6`, khong repetition/truncation trong Probe B
    - pass2 fast path van on: compact projection pass, `pass2_timeout_cases = 0`
    - khong chay full `10-case` trong buoc nay theo plan; buoc tiep theo nen la plan rieng cho full `10-case` tren OnePlus 9R voi `openmp_off_pass1_schema_v5`
    - truoc full run nen quyet dinh co can sua/chan doan `benchmark_progress_latest.json` missing hay chap nhan session JSON la progress artifact chinh
38. Da implement `Progress Artifact V1 + Full 10-Case OnePlus`:
    - them app-side `benchmark_progress_latest.json`
    - moi checkpoint session tu `BenchmarkEngine`/`SessionStore` append progress snapshot rieng
    - progress snapshot gom `checkpoint_index`, `in_progress`, `completed_cases`, `total_cases`, `current_case_id`, `current_runtime_mode`, `cases_count`, `updated`, `finished_at_epoch_ms`
    - khong doi schema chinh cua `BenchmarkSession`; progress file chi la artifact phu de observe/recovery
    - them test mapper progress snapshot va progress store append order
39. Da them host-side runner `scripts/android/run_android_benchmark.ps1`:
    - dung file-flag-only flow, khong dung `--ez autorun true`
    - truoc run xoa `benchmark_autorun.flag`, `benchmark_session_latest.json`, `benchmark_progress_latest.json`
    - poll session thanh host progress history JSON
    - pull session JSON, host progress JSON, device progress JSON, logcat, request pack
    - sau run force-stop app, xoa flag, push lai full benchmark pack
    - da sua bug PID null khi `adb shell pidof` khong tra output
    - da them nhan dien `adb_unavailable` de lan retry sau khong goi nham mat ADB la app/process dead
    - script parse-check pass bang `[scriptblock]::Create(...)`
40. Local verification sau Progress Artifact V1:
    - `.\gradlew.bat testDebugUnitTest assembleDebug` pass
    - sau fix duplicate final progress checkpoint, build/test/assemble pass lai
    - APK debug van khong co `lib/arm64-v8a/libomp.so`
41. Probe A dau tien `4-case`, suffix `probe4_openmp_off_progress_v1`:
    - run completed `4/4` nhung fail acceptance ve quality
    - aggregate `parse_pass_rate = 0.25`
    - pass1 success `1/4`
    - `pass2_timeout_cases = 0`
    - co `pass1_runtime_error` va `pass1_timeout` trong case sau
    - logcat khong co `SIGABRT/SIGSEGV/FATAL EXCEPTION`
    - host progress JSON va device progress JSON deu duoc tao
    - sau do da fix duplicate final progress checkpoint va chay lai smoke, khong lay run nay lam baseline tot
42. Probe A retry `4-case`, suffix `probe4_openmp_off_progress_v1_retry1`:
    - bat dau khi pin khoang `39.3C`
    - completed `4/4`
    - aggregate `parse_pass_rate = 1.0`
    - pass1 success `4/4`
    - `pass1_timeout_cases = 0`
    - `pass2_timeout_cases = 0`
    - `reply_only_fallback_rate = 0.0`
    - `controlled_error_rate = 0.0`
    - logcat khong co `SIGABRT/SIGSEGV/FATAL EXCEPTION`
    - host progress JSON co `44` poll entries
    - device progress JSON co `6` checkpoint entries, khong con duplicate final checkpoint
    - Probe A retry dat acceptance nen da thu full `10-case`
43. Full `10-case`, suffix `full10_openmp_off_pass1_schema_v5_progress_v1`:
    - bat dau khi pin khoang `39.3C`
    - run di duoc `7/10`, dang o case `light_flirt__pass1_and_pass2`
    - completed cases:
      `ambiguous__pass1_only`, `ambiguous__pass1_and_pass2`, `reply_after_delay__pass1_only`, `reply_after_delay__pass1_and_pass2`, `dry_low_effort__pass1_only`, `dry_low_effort__pass1_and_pass2`, `light_flirt__pass1_only`
    - aggregate tren 7 case completed: `parse_pass_rate = 1.0`
    - pass1 success `7/7`
    - `pass1_timeout_cases = 0`
    - `pass2_timeout_cases = 0`
    - `reply_only_fallback_rate = 0.0`
    - `controlled_error_rate = 0.0`
    - `avg_first_token_latency_ms = 30139.43`
    - `avg_end_to_end_latency_ms = 184642.86`
    - battery delta `13%`, temp tang `39.3C -> 44.6C`
    - host polling den poll `115`, sau do ADB/device unavailable (`adb: no devices/emulators found`)
    - sau reconnect da pull duoc session partial, device progress, logcat, va cleanup device
44. Ket luan full `10-case` partial:
    - khong duoc tinh la full benchmark pass vi chi completed `7/10`
    - khong duoc dung cho promotion gate
    - logcat post-reconnect khong co `Fatal signal`, `SIGABRT`, `SIGSEGV`, `FATAL EXCEPTION`, `libomp.so`, `ggml_vec_dot`, `SuspendAll timeout`
    - bang chung hien tai nghieng ve loi ket noi ADB/device unavailable hoac device transport reset, khong phai native crash app
    - do full partial dang tot ve parse/timeout tren 7 case, buoc tiep theo nen tap trung vao run-control/connectivity truoc khi sua prompt/parser/native tiep
45. Buoc tiep theo de retry full an toan:
    - dung script da patch `adb_unavailable` va retry full tu may nguoi duoi `39-40C`
    - can nhac tang timeout poll nhung giu hard stop nhiet `>=45.5C`
    - neu ADB lai mat ket noi, uu tien them reconnect/retry pull logic va co the chay qua USB hub/cap khac truoc khi ket luan app loi
    - neu full retry completed `10/10` thi moi lap plan target-device ladder cho `Xiaomi Redmi Note 9S` va `Samsung Galaxy S21+`
    - neu full retry fail do parse quality, doc `debug.pass1/pass2.raw_text`; neu fail do native crash, quay lai native stability
46. Da implement host runner `run_control_v2`:
    - `scripts/android/run_android_benchmark.ps1` them reconnect-aware polling
    - khi `adb get-state` khac `device`, runner ghi poll voi `adb_state` va cho reconnect thay vi dung ngay
    - them default `AdbReconnectGracePolls=8`, `AdbReconnectPollSeconds=10`
    - pull session/progress/logcat co retry `6` lan, cach `5s`
    - cleanup co retry: `force-stop`, xoa `benchmark_autorun.flag`, push lai full pack
    - them run summary artifact `benchmark_run_summary_<device>_<run>_<quant>_<suffix>.json`
    - run summary gom `stop_reason`, completed/total cases, parse pass, pass1/pass2 timeout count, crash patterns, adb unavailable count, max temp, artifact paths
47. Local validation `run_control_v2`:
    - PowerShell parse-check pass bang `[scriptblock]::Create(...)`
    - APK hien tai van `HAS_LIBOMP=False`
    - khong rebuild Android vi chi sua host-side runner
48. Full retry `10-case`, suffix `full10_openmp_off_pass1_schema_v5_run_control_v2`:
    - bat dau khi pin khoang `36.2C`
    - stopped voi `stop_reason = process_dead`
    - completed `0/10`, current case `ambiguous__pass1_only`
    - session da tao va load model xong (`first_load_time_ms = 2514`) nhung chua co case result
    - max temp chi `38.1C`, khong phai thermal stop
    - `adb_unavailable_events = 0`, nen day khong phai loi mat ADB nhu run truoc
    - run summary crash patterns: `Fatal signal`, `SIGABRT`, `ggml_vec_dot`, `SuspendAll timeout`
49. Logcat crash cua `full10_openmp_off_pass1_schema_v5_run_control_v2`:
    - `SuspendAll timeout` luc `DefaultDispatcher-worker-1` dang runnable
    - `Fatal signal 6 (SIGABRT)` trong process benchmark
    - native backtrace vao `libggml-cpu.so` tai `ggml_vec_dot_q4_K_q8_K+324`
    - khac voi crash cu co `q6_K`; nhung van cung nhom native dot-product path
50. Cleanup sau full retry:
    - app khong con PID
    - `benchmark_autorun.flag` da bi xoa
    - full `android_benchmark_requests.jsonl` da duoc push lai len device
    - pin sau cleanup khoang `37.7C`
51. Ket luan moi sau `run_control_v2`:
    - `run_control_v2` dat muc tieu artifact/observability: co session, host progress, device progress, logcat, run summary
    - blocker hien tai khong con la ADB disconnect; full retry bi native crash som truoc case dau
    - khong duoc tinh full benchmark pass va khong dung promotion gate
    - khong chay Xiaomi/Samsung va khong retry full tiep voi cung config
    - buoc tiep theo nen la native stability branch rieng cho dot-product crash: chi doi mot bien, vi du `threads1_openmp_off` hoac build disable optimized ARM dot path, sau do quay lai Probe A 4-case truoc khi full
52. Da chay long-run ladder native stability theo thu tu `threads1 -> armv8-a -> batch128 -> pass1_only_survival`:
    - muc tieu la tim cau hinh chay duoc nhieu request lien tiep de parse on-device khong crash
    - khong sua prompt/parser/model/promotion gate
    - van giu `GGML_OPENMP=OFF`, `PASS1_PREDICT_LENGTH=256`, `PASS2_PREDICT_LENGTH=128`, `pass1_schema_v5`, `pass2_fast_v1`
53. Branch A `threads1_openmp_off`:
    - sua `N_THREADS_MIN=1`, `N_THREADS_MAX=1`, giu `BATCH_SIZE=256`
    - `.\gradlew.bat clean testDebugUnitTest assembleDebug` pass
    - APK `HAS_LIBOMP=False`
    - Probe A suffix `probe4_threads1_openmp_off`
    - result: stopped `process_dead`, completed `3/4`, current `reply_after_delay__pass1_and_pass2`
    - aggregate completed-only: `parse_pass_rate = 0.3333`
    - `pass1_timeout_cases = 2`, `pass2_timeout_cases = 0`
    - crash patterns: `Fatal signal`, `SIGABRT`, `ggml_vec_dot`, `SuspendAll timeout`
    - logcat: `ggml_vec_dot_q4_K_q8_K+244`
    - conclusion: threads1 khong xu ly duoc native dot-product crash
54. Branch B `armv8a_threads1_openmp_off`:
    - them CMake arg `-DGGML_CPU_ARM_ARCH=armv8-a`
    - giu `threads=1`, `BATCH_SIZE=256`, OpenMP off
    - build/test/assemble pass
    - CMake cache xac nhan `GGML_CPU_ARM_ARCH:STRING=armv8-a`, `GGML_OPENMP:BOOL=OFF`
    - APK `HAS_LIBOMP=False`
    - Probe A suffix `probe4_armv8a_threads1_openmp_off`
    - result: completed `4/4`, no crash pattern
    - nhung fail acceptance: `parse_pass_rate = 0.0`, `pass1_timeout_cases = 4/4`
    - conclusion: disabling ARM optimized path giam crash nhung qua cham, pass1 timeout toan bo
55. Branch C `batch128_armv8a_threads1_openmp_off`:
    - giam `BATCH_SIZE=128`
    - giu `armv8-a`, `threads=1`, OpenMP off
    - build/test/assemble pass
    - Probe A suffix `probe4_batch128_armv8a_threads1_openmp_off`
    - result: stopped `process_dead`, completed `0/4`, current `ambiguous__pass1_only`
    - crash patterns: `Fatal signal`, `SIGABRT`, `ggml_vec_dot`, `SuspendAll timeout`
    - logcat xac nhan `init_context: Using 1 threads`
    - logcat crash: `ggml_vec_dot_q4_K_q8_K+236`
    - conclusion: batch128 khong cai thien; crash som hon trong mixed 4-case
56. Branch D `pass1_only_survival`:
    - them `-RuntimeModeFilter` vao `scripts/android/run_android_benchmark.ps1` de tao filtered request pack tu full pack
    - PowerShell parse-check pass
    - `probe1_pass1_only_survival_batch128_armv8a_threads1_openmp_off`: completed `1/1`, `parse_pass_rate = 1.0`, `stage_used = pass1_strict`, no crash
    - `probe4_pass1_only_survival_batch128_armv8a_threads1_openmp_off`: completed `4/4`, no crash, nhung `parse_pass_rate = 0.0`, `pass1_timeout_cases = 4/4`
    - conclusion: 1 request pass1-only co the pass, nhung multi pass1-only tren cau hinh an toan hien tai qua cham va timeout toan bo
57. Ket luan sau long-run ladder:
    - chua dat OnePlus Probe A acceptance voi bat ky branch moi nao
    - cau hinh cu `openmp_off_pass1_schema_v5` van la best historical 6-case result, nhung full retry da crash som
    - cau hinh native "safe" hon (`armv8-a`, `threads=1`) tranh crash trong 4-case nhung khong du toc do de pass parse
    - blocker thuc te khong con la parse schema; blocker la tradeoff native stability vs throughput cua llama.cpp CPU tren OnePlus 9R
    - khong chay Probe B/full, khong chay Xiaomi/Samsung, khong promotion gate
    - code hien tai dang o trang thai Branch C diagnostic: `N_THREADS_MIN/MAX=1`, `BATCH_SIZE=128`, `GGML_CPU_ARM_ARCH=armv8-a`, OpenMP off, runner co `RuntimeModeFilter`
58. Buoc tiep theo khuyen nghi:
    - dung tiep ladder native hien tai, vi cac bien an toan da thu khong dat acceptance
    - lap plan runtime/quant alternate: thu GGUF quant khac nhe hon hoac runtime path khac, hoac tach product path 1-request-only voi watchdog/cooldown rat chat
    - neu muc tieu truoc mat la demo 1 doan chat/luc, co the tao branch product-smoke 1-case voi acceptance rieng, nhung khong coi la Phase 6/gate pass
    - neu van muon benchmark full on-device, can doi bien lon hon: model/quant/runtime, khong chi thread/batch

## Artifacts

- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_schema_v4.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_schema_v4.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_schema_v4.txt`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe6_pass1_schema_v4.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe6_pass1_schema_v4.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe6_pass1_schema_v4.txt`
- `runs/training/sft_v1_schema_forced/android_benchmark_requests_probe4_pass2_fast_v1.jsonl`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_pass2_fast_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe4_pass2_fast_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_pass2_fast_v1.txt`
- `runs/training/sft_v1_schema_forced/android_benchmark_requests_probe4_threads2_pass2_fast_v1.jsonl`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_threads2_pass2_fast_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe4_threads2_pass2_fast_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_threads2_pass2_fast_v1.txt`
- `runs/training/sft_v1_schema_forced/android_benchmark_requests_probe6_threads2_pass2_fast_v1.jsonl`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe6_threads2_pass2_fast_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe6_threads2_pass2_fast_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe6_threads2_pass2_fast_v1.txt`
- `runs/training/sft_v1_schema_forced/android_benchmark_requests_probe4_threads2_batch256_pass2_fast_v1.jsonl`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_threads2_batch256_pass2_fast_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe4_threads2_batch256_pass2_fast_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_threads2_batch256_pass2_fast_v1.txt`
- `runs/training/sft_v1_schema_forced/android_benchmark_requests_probe4_watchdog_threads2_batch256_pass2_fast_v1.jsonl`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_watchdog_threads2_batch256_pass2_fast_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe4_watchdog_threads2_batch256_pass2_fast_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_watchdog_threads2_batch256_pass2_fast_v1.txt`
- `runs/training/sft_v1_schema_forced/android_benchmark_requests_probe6_watchdog_threads2_batch256_pass2_fast_v1.jsonl`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe6_watchdog_threads2_batch256_pass2_fast_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe6_watchdog_threads2_batch256_pass2_fast_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe6_watchdog_threads2_batch256_pass2_fast_v1.txt`
- `runs/training/sft_v1_schema_forced/android_benchmark_requests_probe4_pass1_schema_v5.jsonl`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_schema_v5.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_schema_v5.txt`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_schema_v5.json` was not created on device before crash
- `runs/training/sft_v1_schema_forced/android_benchmark_requests_probe4_openmp_off_pass1_schema_v5.jsonl`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_openmp_off_pass1_schema_v5.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_openmp_off_pass1_schema_v5.txt`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe4_openmp_off_pass1_schema_v5.json` was not created on device
- `runs/training/sft_v1_schema_forced/android_benchmark_requests_probe6_openmp_off_pass1_schema_v5.jsonl`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe6_openmp_off_pass1_schema_v5.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe6_openmp_off_pass1_schema_v5.txt`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe6_openmp_off_pass1_schema_v5.json` was not created on device
- `runs/training/sft_v1_schema_forced/android_benchmark_requests_probe4_openmp_off_progress_v1.jsonl`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_openmp_off_progress_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe4_openmp_off_progress_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_device_oneplus9r_sft_v1_schema_forced_q4_probe4_openmp_off_progress_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_openmp_off_progress_v1.txt`
- `runs/training/sft_v1_schema_forced/android_benchmark_requests_probe4_openmp_off_progress_v1_retry1.jsonl`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_openmp_off_progress_v1_retry1.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe4_openmp_off_progress_v1_retry1.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_device_oneplus9r_sft_v1_schema_forced_q4_probe4_openmp_off_progress_v1_retry1.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_openmp_off_progress_v1_retry1.txt`
- `runs/training/sft_v1_schema_forced/android_benchmark_requests_full10_openmp_off_pass1_schema_v5_progress_v1.jsonl`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_full10_openmp_off_pass1_schema_v5_progress_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_full10_openmp_off_pass1_schema_v5_progress_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_device_oneplus9r_sft_v1_schema_forced_q4_full10_openmp_off_pass1_schema_v5_progress_v1.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_full10_openmp_off_pass1_schema_v5_progress_v1.txt`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_full10_openmp_off_pass1_schema_v5_progress_v1_post_reconnect.txt`
- `runs/training/sft_v1_schema_forced/android_benchmark_requests_full10_openmp_off_pass1_schema_v5_run_control_v2.jsonl`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_full10_openmp_off_pass1_schema_v5_run_control_v2.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_full10_openmp_off_pass1_schema_v5_run_control_v2.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_device_oneplus9r_sft_v1_schema_forced_q4_full10_openmp_off_pass1_schema_v5_run_control_v2.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_full10_openmp_off_pass1_schema_v5_run_control_v2.txt`
- `runs/training/sft_v1_schema_forced/benchmark_run_summary_oneplus9r_sft_v1_schema_forced_q4_full10_openmp_off_pass1_schema_v5_run_control_v2.json`
- `runs/training/sft_v1_schema_forced/android_benchmark_requests_probe4_threads1_openmp_off.jsonl`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_threads1_openmp_off.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe4_threads1_openmp_off.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_device_oneplus9r_sft_v1_schema_forced_q4_probe4_threads1_openmp_off.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_threads1_openmp_off.txt`
- `runs/training/sft_v1_schema_forced/benchmark_run_summary_oneplus9r_sft_v1_schema_forced_q4_probe4_threads1_openmp_off.json`
- `runs/training/sft_v1_schema_forced/android_benchmark_requests_probe4_armv8a_threads1_openmp_off.jsonl`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_armv8a_threads1_openmp_off.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe4_armv8a_threads1_openmp_off.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_device_oneplus9r_sft_v1_schema_forced_q4_probe4_armv8a_threads1_openmp_off.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_armv8a_threads1_openmp_off.txt`
- `runs/training/sft_v1_schema_forced/benchmark_run_summary_oneplus9r_sft_v1_schema_forced_q4_probe4_armv8a_threads1_openmp_off.json`
- `runs/training/sft_v1_schema_forced/android_benchmark_requests_probe4_batch128_armv8a_threads1_openmp_off.jsonl`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_batch128_armv8a_threads1_openmp_off.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe4_batch128_armv8a_threads1_openmp_off.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_device_oneplus9r_sft_v1_schema_forced_q4_probe4_batch128_armv8a_threads1_openmp_off.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_batch128_armv8a_threads1_openmp_off.txt`
- `runs/training/sft_v1_schema_forced/benchmark_run_summary_oneplus9r_sft_v1_schema_forced_q4_probe4_batch128_armv8a_threads1_openmp_off.json`
- `runs/training/sft_v1_schema_forced/android_benchmark_requests_probe1_pass1_only_survival_batch128_armv8a_threads1_openmp_off.jsonl`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe1_pass1_only_survival_batch128_armv8a_threads1_openmp_off.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe1_pass1_only_survival_batch128_armv8a_threads1_openmp_off.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_device_oneplus9r_sft_v1_schema_forced_q4_probe1_pass1_only_survival_batch128_armv8a_threads1_openmp_off.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe1_pass1_only_survival_batch128_armv8a_threads1_openmp_off.txt`
- `runs/training/sft_v1_schema_forced/benchmark_run_summary_oneplus9r_sft_v1_schema_forced_q4_probe1_pass1_only_survival_batch128_armv8a_threads1_openmp_off.json`
- `runs/training/sft_v1_schema_forced/android_benchmark_requests_probe4_pass1_only_survival_batch128_armv8a_threads1_openmp_off.jsonl`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_only_survival_batch128_armv8a_threads1_openmp_off.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_only_survival_batch128_armv8a_threads1_openmp_off.json`
- `runs/training/sft_v1_schema_forced/benchmark_progress_device_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_only_survival_batch128_armv8a_threads1_openmp_off.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_only_survival_batch128_armv8a_threads1_openmp_off.txt`
- `runs/training/sft_v1_schema_forced/benchmark_run_summary_oneplus9r_sft_v1_schema_forced_q4_probe4_pass1_only_survival_batch128_armv8a_threads1_openmp_off.json`

## 2026-04-28 Q4_0 Runtime/Parse Update

59. Checkpoint goc van con tai:
    - `C:\Users\Admin\Downloads\sft_v1_schema_forced-20260423T013330Z-3-001\sft_v1_schema_forced`
    - layout la adapter, base override dung `Qwen/Qwen2.5-3B-Instruct`

60. Da tai llama.cpp Windows CPU tool:
    - `tools/llama.cpp/b8953/bin/llama-quantize.exe`
    - release asset: `llama-b8953-bin-win-cpu-x64.zip`

61. Da export/merge/quantize GGUF Q4_0 thanh cong tren o D:
    - output dir: `D:\dating_assistant_model_exports\sft_v1_schema_forced_q4_0`
    - model: `D:\dating_assistant_model_exports\sft_v1_schema_forced_q4_0\20260428_135006_export_gguf-Q4_0.gguf`
    - size: `1822849376` bytes (~1.82 GB)
    - manifest: `D:\dating_assistant_model_exports\sft_v1_schema_forced_q4_0\benchmark_model_manifest.json`
    - f16 intermediate: `D:\dating_assistant_model_exports\sft_v1_schema_forced_q4_0\20260428_135006_export_gguf-f16.gguf`

62. Da quay runtime native ve baseline de test Q4_0:
    - `GGML_OPENMP=OFF`
    - `N_THREADS_MIN=2`, `N_THREADS_MAX=2`
    - `BATCH_SIZE=256`
    - da bo `GGML_CPU_ARM_ARCH=armv8-a`
    - APK check: khong co `lib/arm64-v8a/libomp.so`

63. Da them parser pass1 projection moi:
    - `standalone_options_projection`: cuu output gom dung 3 JSON object rieng le `{reply,rationale}`
    - `plain_lines_projection`: cuu output gom dung 3 dong reply thuan, khong JSON/markdown/numbering
    - ca hai stage chi ap dung cho pass1 va van validate dung 3 option khong rong

64. Da doi pass1 Android fast prompt sang line-only ASCII va giam predict length:
    - `configs/prompts/pass_1_android_fast_v1.txt` hien yeu cau dung 3 dong reply ngan, khong JSON
    - `PASS1_PREDICT_LENGTH=64`
    - `PASS2_PREDICT_LENGTH=128` giu nguyen

65. Da sua host runner:
    - `scripts/android/run_android_benchmark.ps1` khong crash khi `adb get-state` loi ngan
    - them tham so `-DeviceSerial` de khoa dung thiet bi, tranh benchmark nham may khi OnePlus roi ADB
    - parse check script pass
    - native llama.cpp dang la repo long ben trong nen khong commit truc tiep; patch khoi phuc nam tai `android_runtime/patches/llama_cpp_android_runtime.patch`

66. Local verification:
    - `.\gradlew.bat testDebugUnitTest assembleDebug` pass sau cac thay doi parser/prompt/runtime

67. Q4_0 device artifacts tren OnePlus 9R:
    - `smoke1_q4_0_standalone_projection_v1`: completed 1/1, parse 1.0, no timeout/crash, stage `standalone_options_projection`
    - `probe4_q4_0_reply_objects_v1`: completed 4/4, no timeout/crash, parse 0.25 vi model hay tra 3 dong plain text
    - `smoke1_q4_0_plain_lines_v1`: completed 1/1, parse 1.0, no timeout/crash, stage `plain_lines_projection`
    - `probe4_q4_0_plain_lines_v1`: completed 4/4, parse 1.0, `pass1_timeout=0`, `pass2_timeout=0`, no crash patterns, max temp `43.1C`

68. `probe6_q4_0_plain_lines_v1` ket qua partial:
    - stopped `process_dead`, cached session completed 5/6
    - cached parse rate 0.8, `pass1_timeout_cases=1`, `pass2_timeout_cases=0`
    - no crash patterns found trong pulled/cached artifacts
    - max temp `43.8C`
    - run bi anh huong boi device/ADB: sau run, `adb devices` chi thay `R5CT30YE5YW` (Samsung, pin 24%), khong con OnePlus `340e8426`
    - ket luan: khong chay tiep cho den khi OnePlus 9R `340e8426` xuat hien lai; runner moi phai dung `-DeviceSerial 340e8426`

69. Next exact step khi OnePlus 9R ket noi lai:
    - cai APK moi len OnePlus va dam bao Q4_0 model/manifest nam trong `/sdcard/Android/data/com.datingassistant.benchmark/files/models`
    - chay lai Probe 6 voi serial lock:
      `.\scripts\android\run_android_benchmark.ps1 -DeviceSerial 340e8426 -Suffix probe6_q4_0_plain_lines_v2 -CaseCount 6 -DeviceLabel oneplus9r -RunName sft_v1_schema_forced -QuantLabel q4_0 -PollSeconds 10 -MaxPolls 420 -StalePollLimit 75 -MaxTempDeciC 455`
    - chi mo full 10-case neu Probe 6 completed 6/6, no crash, `pass1_timeout=0`, `pass2_timeout=0`, parse >= 0.8
    - khong chay Xiaomi/Samsung, khong promotion gate trong buoc nay

## Resume Prompt

```text
Hay doc docs/24_QUICK_HANDOFF_2026-04-27.md. Trang thai moi nhat ngay 2026-04-28: checkpoint goc van con tai `C:\Users\Admin\Downloads\sft_v1_schema_forced-20260423T013330Z-3-001\sft_v1_schema_forced`. Da export Q4_0 GGUF thanh cong tai `D:\dating_assistant_model_exports\sft_v1_schema_forced_q4_0\20260428_135006_export_gguf-Q4_0.gguf` (~1.82GB) va push len OnePlus truoc do. Code hien tai: OpenMP off, threads=2, batch=256, bo `GGML_CPU_ARM_ARCH`, pass1 line-only prompt, `PASS1_PREDICT_LENGTH=64`, pass2 fast giu `128`, parser co `standalone_options_projection` va `plain_lines_projection`, runner co `-DeviceSerial`. Local `testDebugUnitTest assembleDebug` pass. Q4_0 `probe4_q4_0_plain_lines_v1` tren OnePlus completed 4/4, parse 1.0, pass1_timeout=0, pass2_timeout=0, no crash, max temp 43.1C. `probe6_q4_0_plain_lines_v1` chi partial 5/6 do device/ADB/process_dead; cached parse 0.8, pass1_timeout=1, no crash patterns, sau run ADB chi thay Samsung `R5CT30YE5YW` pin 24%, khong thay OnePlus `340e8426`. Viec tiep theo: khong chay nham Samsung; hay yeu cau/can OnePlus 9R `340e8426` ket noi lai, cai APK moi neu can, dam bao Q4_0 model/manifest trong app models dir, roi chay lai Probe 6 bang `-DeviceSerial 340e8426` voi suffix `probe6_q4_0_plain_lines_v2`. Chi full 10-case neu Probe 6 completed 6/6, no crash, pass1_timeout=0, pass2_timeout=0, parse >=0.8.
```
