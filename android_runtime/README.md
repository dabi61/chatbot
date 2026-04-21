# Android Runtime Placeholder

This folder documents the current runtime placeholder flow used before a real Android app is wired in.

Current local processor:
- `scripts/inference/process_runtime_output.py`

Current parse flow source of truth:
- `configs/android/runtime_defaults.json`

Behavior:
1. strict JSON parse
2. soft repair by extracting the first JSON object
3. canonicalize final output
4. optional one-time reformat hook if reformatted output is provided
5. `reply_only_fallback` if a reply can still be extracted
6. controlled error otherwise

Output envelope fields:
- `status`
- `stage_used`
- `payload`
- `changes`
- `errors`
- `trace`
- `reformat_attempted`
- `reformat_used`
- `extracted_json_text`

Example:

```powershell
python scripts/inference/process_runtime_output.py --input path\to\raw_output.txt --out path\to\runtime_result.json
```
