# Session Handoff 2026-04-28

## Current Project State

- Phase hien tai: Phase 6/8 - Android stability + benchmark validation.
- Checkpoint goc van con tai: `C:\Users\Admin\Downloads\sft_v1_schema_forced-20260423T013330Z-3-001\sft_v1_schema_forced`.
- OnePlus 9R target serial: `340e8426`.
- Hien tai ADB dang thay `R5CT30YE5YW`, khong phai OnePlus. Khong chay benchmark tiep cho den khi OnePlus ket noi lai.

## What Was Completed Today

1. Export GGUF Q4_0 thanh cong tu adapter checkpoint:
   - model: `D:\dating_assistant_model_exports\sft_v1_schema_forced_q4_0\20260428_135006_export_gguf-Q4_0.gguf`
   - size: `1822849376` bytes (~1.82 GB)
   - manifest: `D:\dating_assistant_model_exports\sft_v1_schema_forced_q4_0\benchmark_model_manifest.json`

2. Native/runtime baseline cho Q4_0:
   - `GGML_OPENMP=OFF`
   - `N_THREADS_MIN=2`
   - `N_THREADS_MAX=2`
   - `BATCH_SIZE=256`
   - bo `GGML_CPU_ARM_ARCH=armv8-a`
   - APK check: khong co `lib/arm64-v8a/libomp.so`

3. Parser/runtime pass1:
   - them `standalone_options_projection` cho 3 object `{reply,rationale}` rieng le
   - them `plain_lines_projection` cho 3 dong reply thuan
   - pass1 Android fast prompt doi sang 3 dong reply thuan, ASCII-only
   - `PASS1_PREDICT_LENGTH=64`
   - `PASS2_PREDICT_LENGTH=128` giu nguyen

4. Runner:
   - `scripts/android/run_android_benchmark.ps1` khong con crash khi `adb get-state` loi ngan
   - them `-DeviceSerial` de khoa dung thiet bi va tranh chay nham Samsung/Xiaomi
   - native llama.cpp la repo long ben trong, nen patch khoi phuc duoc luu tai `android_runtime/patches/llama_cpp_android_runtime.patch`

5. Verification:
   - `.\gradlew.bat testDebugUnitTest assembleDebug` pass
   - Q4_0 `smoke1_q4_0_plain_lines_v1`: completed 1/1, parse 1.0, no timeout/crash
   - Q4_0 `probe4_q4_0_plain_lines_v1`: completed 4/4, parse 1.0, `pass1_timeout=0`, `pass2_timeout=0`, no crash, max temp 43.1C

## Probe 6 Status

- `probe6_q4_0_plain_lines_v1` stopped at cached 5/6.
- Cached summary:
  - `stop_reason=process_dead`
  - `parse_pass_rate=0.8`
  - `pass1_timeout_cases=1`
  - `pass2_timeout_cases=0`
  - no crash patterns found
  - max temp 43.8C
- After run, ADB only showed `R5CT30YE5YW` with battery 24%, not OnePlus `340e8426`.
- Treat this as device/ADB interruption, not final parser/runtime failure.

## Exact Next Step

When OnePlus 9R `340e8426` is connected again:

```powershell
cd C:\Users\Admin\Downloads\dating_assistant_model_plan_md\dating-assistant-model

$adb = Join-Path $env:LOCALAPPDATA 'Android\Sdk\platform-tools\adb.exe'
& $adb -s 340e8426 install -r android_runtime\app\build\outputs\apk\debug\app-debug.apk

.\scripts\android\run_android_benchmark.ps1 `
  -DeviceSerial 340e8426 `
  -Suffix probe6_q4_0_plain_lines_v2 `
  -CaseCount 6 `
  -DeviceLabel oneplus9r `
  -RunName sft_v1_schema_forced `
  -QuantLabel q4_0 `
  -PollSeconds 10 `
  -MaxPolls 420 `
  -StalePollLimit 75 `
  -MaxTempDeciC 455
```

Only run full 10-case if Probe 6 passes:

- completed 6/6
- no `SIGABRT`, `SIGSEGV`, `FATAL EXCEPTION`
- `pass1_timeout=0`
- `pass2_timeout=0`
- `parse_pass_rate >= 0.8`

Do not run Xiaomi/Samsung or promotion gate yet.
