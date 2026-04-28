# Android Runtime App

This directory now contains a real Android app project for runtime wiring and benchmark-harness work.

Current scope:
- installs on a real Android device
- reads the benchmark pack from the app's external files directory
- auto-selects between a `mock` runner and a real `gguf_llama.cpp` runner
- records timing, memory, battery, and temperature snapshots
- exports a benchmark session JSON back to the app's external files directory

Current runner behavior:
- if no `.gguf` file exists in the app models directory, the app uses the `mock` runner
- if a `.gguf` file exists, the app loads it through `llama.cpp` and runs real on-device inference
- benchmark sessions created by the `mock` runner are **not valid** for the promotion gate
- benchmark sessions created by the `gguf_llama.cpp` runner are real benchmark artifacts
- a `gguf_llama.cpp` session is only promotion-gate eligible when a matching `benchmark_model_manifest.json` marks the model as the promoted run artifact

The app is intentionally structured around the runtime modules from the spec:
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

## Build

This repo does not vendor the full `llama.cpp` checkout. Before building a fresh clone, restore it under:

```text
android_runtime/third_party/llama.cpp
```

Use llama.cpp commit `750579f`, then apply:

```powershell
git -C third_party\llama.cpp apply ..\..\patches\llama_cpp_android_runtime.patch
```

From this directory:

```powershell
.\gradlew.bat assembleDebug
```

## Install

```powershell
adb install -r app\build\outputs\apk\debug\app-debug.apk
```

## Push Benchmark Pack

The app reads its benchmark pack from:

```text
/sdcard/Android/data/com.datingassistant.benchmark/files/benchmark/android_benchmark_requests.jsonl
```

Example:

```powershell
adb shell "mkdir -p /sdcard/Android/data/com.datingassistant.benchmark/files/benchmark"
adb push ..\runs\training\sft_v1_schema_forced\android_benchmark_requests.jsonl /sdcard/Android/data/com.datingassistant.benchmark/files/benchmark/android_benchmark_requests.jsonl
```

## Push GGUF Model

The app auto-discovers the first `.gguf` file placed in:

```text
/sdcard/Android/data/com.datingassistant.benchmark/files/models/
```

Example:

```powershell
adb shell "mkdir -p /sdcard/Android/data/com.datingassistant.benchmark/files/models"
adb push path\to\your_model.gguf /sdcard/Android/data/com.datingassistant.benchmark/files/models/model.gguf
```

## Autorun From ADB

Preferred trigger on real devices:

```powershell
adb push .\benchmark_autorun.flag /sdcard/Android/data/com.datingassistant.benchmark/files/benchmark/benchmark_autorun.flag
adb shell am start -n com.datingassistant.benchmark/.MainActivity
```

The app consumes `benchmark_autorun.flag` once on launch and starts a benchmark session automatically. This is more reliable on some OEM builds than relying on an intent extra alone.

Legacy intent trigger:

```powershell
adb shell am start -n com.datingassistant.benchmark/.MainActivity --ez autorun true
```

The latest session JSON is written to:

```text
/sdcard/Android/data/com.datingassistant.benchmark/files/benchmark/benchmark_session_latest.json
```

Each case in `benchmark_session_latest.json` now also includes inline debug snapshots:

- `debug.pass1.system_prompt`
- `debug.pass1.user_prompt`
- `debug.pass1.raw_text`
- `debug.pass1.parse_stage_used`
- `debug.pass1.parse_errors`
- `debug.pass2.*` with the same fields when pass 2 runs
- `debug.pass2.reformatted_text` when the retry handler produces a reformatted payload

Example pull command:

```powershell
adb pull /sdcard/Android/data/com.datingassistant.benchmark/files/benchmark/benchmark_session_latest.json ..\runs\training\sft_v1_schema_forced\benchmark_session_latest_debug.json
```

`benchmark_session_latest.json` is now checkpointed during long runs:

- immediately after model load, before the first case starts
- after every completed benchmark case

The session keeps the final schema, but while a run is still active it also sets:

- `in_progress`
- `completed_cases`
- `total_cases`
- `current_case_index`
- `current_case_id`
- `current_case_category`
- `current_runtime_mode`
- `progress_updated_at_epoch_ms`

This makes it possible to pull the same file mid-run and see which case is currently active without waiting for the full pack to finish.

Long runs now also apply a conservative inter-case cooldown based on battery temperature. When a cooldown is inserted, the finished case will append a note like:

- `inter_case_cooldown_ms=15000 before reply_after_delay__pass1_only at battery_temp_c=42.7`

This is meant to make thermal throttling visible directly in the pulled session JSON.

The runtime now also applies a pre-stage thermal guard before `pass1`, `pass2`, and each reformat stage:

- `< 42.0C`: no guard wait
- `42.0C-43.4C`: wait `10000 ms`
- `43.5C-44.4C`: wait `30000 ms`
- `>= 44.5C`: wait `60000 ms`, re-check up to `3` times, then abort with `stage_used = thermal_guard_abort`

Thermal guard waits are written into the same case as notes/debug entries such as:

- `thermal_guard_wait_ms=10000 at battery_temp_c=42.7 before pass1`
- `thermal_guard_abort after 3 waits before pass1 at battery_temp_c=45.1`

Stage timeouts are now split by stage instead of using a single blanket timeout:

- `pass1`: `150000 ms`
- `pass2`: `90000 ms`
- `*_reformat`: `45000 ms`

`parse_stage_used` may now report `near_miss_projection` for `pass1` when the runtime repairs Android-specific near-miss shapes such as:

- top-level `pass_1_output` used as `options`
- nested `pass_1_output[0].reply_options`
- partial `analysis` objects that need defaulted `signal_summary` / `confidence`
- known enum alias normalization such as `warm_and_receptive -> light_and_receptive`

`parse_stage_used` may also report `compact_projection` for `pass2` when the model returns compact score bundles:

- `scores[0..2].relevance`
- `scores[0..2].personal_fit`
- `scores[0..2].naturalness`
- `scores[0..2].tone_fit`
- `best_option_index`

The runtime then projects those compact scores back onto the existing `pass1` replies/rationales and recomputes `total_score` locally.

## Notes

- The app keeps the `mock` path so the benchmark harness still works before a model export exists.
- Prompt templates are loaded from the repo's `configs/prompts/`.
- The benchmark pack loader reads JSONL as UTF-8 and tolerates UTF-8 BOM-prefixed files, which avoids Windows/PowerShell export issues.
- The current native integration uses the `llama.cpp` Android example bridge, patched for:
  - minSdk 26 compatibility
  - conversation reset between benchmark cases
  - correct generation stop budget tracking for user prompts
  - Windows-friendly native build defaults
