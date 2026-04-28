# Dating Assistant Model

This repo is the implementation bootstrap derived from the planning docs in `docs/`.

Current source-of-truth documents:
- `docs/14_MASTER_IMPLEMENTATION_BRIEF.md`
- `docs/15_REPO_BOOTSTRAP_AND_SCAFFOLDING_PLAN.md`
- `docs/16_DATA_PIPELINE_EXECUTION_PLAN.md`
- `docs/17_MODEL_TRAINING_AND_EVAL_EXECUTION_PLAN.md`
- `docs/18_ANDROID_RUNTIME_AND_INTEGRATION_PLAN.md`
- `docs/19_DELIVERY_ROADMAP_AND_WORK_BREAKDOWN.md`
- `docs/20_GOOGLE_COLAB_PRO_TRAINING_SETUP.md`

Recommended explanation-first companion:
- `docs/21_FULL_PROJECT_EXPLANATION.md`

## Current Status

This repo already contains:
- canonical folder structure
- JSON Schemas for inference and dataset contracts
- prompt files for the baseline and 2-pass runtime
- training configs for SFT and preference stages
- Google Colab Pro training setup and notebook
- reviewed seed data and generated SFT/preference datasets
- scripts for validation, dataset building, baseline execution, and Colab bundling
- tests for core contracts and utilities

This repo does not yet contain:
- real production-scale reviewed data
- promoted trained checkpoints
- a real Android application codebase
- a real model backend wired into the baseline command runner

## Main Structure

```text
docs/               planning documents and implementation briefs
configs/schemas/    JSON Schemas
configs/prompts/    prompt versions
configs/training/   training config versions
configs/android/    runtime defaults and benchmark cases
data/               raw -> anonymized -> reviewed -> sft/preference
scripts/            data, eval, inference, and training utilities
runs/               local artifacts by stage
exports/            portable bundles and model exports
android_runtime/    runtime integration placeholder
notebooks/          Colab notebooks
tests/              unit tests
```

## Useful Commands

Validate inference JSON:

```powershell
python scripts/inference/validate_json_output.py --kind input --file path\to\input.json
python scripts/inference/validate_json_output.py --kind pass1 --file path\to\pass1.json
python scripts/inference/validate_json_output.py --kind pass2 --file path\to\pass2.json
python scripts/inference/validate_json_output.py --kind final --file path\to\final.json
python scripts/inference/canonicalize_final_output.py --file path\to\final.json --out path\to\final_canonical.json --validate
python scripts/inference/validate_json_output.py --kind final --file path\to\final.json --mode strict
```

`validate_json_output.py` modes:
- `runtime`: default. Canonicalizes final output first, then validates by JSON Schema. This matches the runtime parse flow.
- `schema`: validates by JSON Schema only, with no canonicalization.
- `strict`: uses the repo's taxonomy-aware Python validators. Useful for data audits and tighter offline checks.

Merge pass outputs:

```powershell
python scripts/inference/merge_pass_outputs.py --pass1 path\to\pass1.json --pass2 path\to\pass2.json --out path\to\final.json
python scripts/inference/process_runtime_output.py --input path\to\raw_output.txt --out path\to\runtime_result.json
```

Build and validate datasets:

```powershell
python scripts/data/build_review_queue.py
python scripts/data/validate_reviewed_sample.py --file data\reviewed\reviewed_sample_template.json
python scripts/data/build_sft_dataset.py
python scripts/data/build_preference_dataset.py
python scripts/data/validate_generated_datasets.py
python scripts/data/summarize_seed_data.py
```

Baseline execution:

```powershell
python scripts/eval/run_baseline.py
python scripts/eval/execute_baseline_run.py --backend mock
python scripts/eval/execute_baseline_run.py --backend command --command python path\to\runner.py
python scripts/eval/generate_mock_predictions.py --requests runs\baseline\<run>\requests.jsonl --out runs\baseline\<run>\mock_predictions.jsonl
python scripts/eval/score_outputs.py --predictions path\to\predictions.jsonl
python scripts/eval/render_baseline_summary.py --summary-json path\to\summary.json --out path\to\baseline_eval_summary.md --mock
python scripts/eval/write_error_analysis_stub.py --out path\to\error_analysis_v1.md --mock
```

Google Colab Pro workflow:

```powershell
python scripts/training/prepare_colab_bundle.py
python scripts/training/prepare_colab_bundle.py --include-preference
python scripts/training/import_colab_run.py --summary path\to\run_summary.json --sample-outputs path\to\sample_outputs.json --trainer-log path\to\trainer_log_history.json
python scripts/training/render_training_summary.py --run-dir runs\training\<run_name>
```

Android benchmark workflow:

```powershell
python scripts/android/prepare_benchmark_artifacts.py --run-dir runs\training\<run_name>
python scripts/android/import_benchmark_measurements.py --results runs\training\<run_name>\android_benchmark_results.json --case-sheet runs\training\<run_name>\android_benchmark_case_measurements.csv --device-sheet runs\training\<run_name>\android_benchmark_device_measurements.csv
python scripts/android/evaluate_benchmark_results.py --results runs\training\<run_name>\android_benchmark_results.json
python scripts/training/evaluate_promotion_gate.py --run-dir runs\training\<run_name>
python scripts/training/render_training_summary.py --run-dir runs\training\<run_name>
```

Build the contract-only SFT dataset variant:

```powershell
python scripts/data/build_sft_dataset.py --variant contract_only --out-dir data\sft_contract_only
```

Build the schema-forced SFT dataset variant:

```powershell
python scripts/data/build_sft_dataset.py --variant contract_only --prompt-file configs\prompts\baseline_schema_forced_v1.txt --out-dir data\sft_schema_forced
```

Run tests:

```powershell
python -m unittest discover -s tests
```

## Current Blockers

To move from bootstrap to real training and deployment, the repo still needs:
- more reviewed samples in `data/reviewed/`
- prompt iteration after real baseline outputs
- model artifacts produced from Colab runs
- a real Android app/runtime codebase
