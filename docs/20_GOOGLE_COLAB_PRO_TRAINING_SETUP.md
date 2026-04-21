# 20 - Google Colab Pro Training Setup

This file locks the Google Colab Pro workflow as the default training environment for the current prototype stage.

## 1. Locked Decisions

- Default training environment: `Google Colab Pro`
- Preferred training stack: `Unsloth + LoRA/QLoRA`
- Local repo remains the source of truth for:
  - docs
  - prompts
  - schemas
  - datasets
  - training configs
- Colab is the execution environment only.

## 2. When To Use Colab

Use Colab for:
- SFT v1 and SFT v2 runs
- preference training after the gate is passed
- quick adapter evaluation
- reproducible training runs against versioned datasets

Do not use Colab for:
- editing reviewed samples by hand
- storing the only copy of configs or prompts
- keeping artifacts without syncing a summary back to the repo

## 3. Standard Workflow

```text
local repo -> rebuild datasets -> prepare Colab bundle -> upload or access bundle from Drive ->
run notebook on Colab -> write artifacts to Drive -> import run summary back into local repo
```

Meaning:
- local repo owns contracts and versions
- Colab runs the job
- Drive stores temporary training outputs
- local repo stores the final traceable run record

## 4. Assets Required In The Bundle

Minimum bundle contents:
- `configs/prompts/*.txt`
- `configs/training/*.yaml`
- `data/sft/*.jsonl`
- `data/preference/*.jsonl` when needed
- reference docs:
  - `docs/14_MASTER_IMPLEMENTATION_BRIEF.md`
  - `docs/17_MODEL_TRAINING_AND_EVAL_EXECUTION_PLAN.md`
  - `docs/20_GOOGLE_COLAB_PRO_TRAINING_SETUP.md`
- `notebooks/colab_sft_unsloth_bootstrap.ipynb`

Do not bundle:
- raw data that is not needed for the run
- the entire `runs/` directory
- large local caches

## 5. Recommended Drive Layout

```text
MyDrive/
`-- dating-assistant-model/
    |-- bundles/
    |-- datasets/
    |-- checkpoints/
    |-- exports/
    `-- reports/
```

Rules:
- `bundles/` stores portable zip files created locally
- `checkpoints/` stores adapters and tokenizer artifacts
- `reports/` stores run summaries, sample outputs, and trainer logs
- local repo should import the report artifacts after each useful run

## 6. SFT Workflow On Colab

### Step 1

Rebuild local datasets:
- `python scripts/data/build_sft_dataset.py`
- `python scripts/data/validate_generated_datasets.py`

### Step 2

Create the bundle:
- `python scripts/training/prepare_colab_bundle.py`

### Step 3

Open:
- `notebooks/colab_sft_unsloth_bootstrap.ipynb`

The notebook now performs:
- bundle extraction
- config loading
- dataset loading
- `messages[] -> text` formatting using the tokenizer chat template
- model + tokenizer + LoRA setup
- `SFTTrainer` execution
- evaluation
- sample generation
- adapter/tokenizer/report saving to Drive
- artifact manifest writing

### Step 4

In Colab:
- mount Google Drive
- point `BUNDLE_PATH` at the generated zip
- confirm `config_path`
- confirm `BASE_MODEL` and hyperparameters if needed

### Step 5

After training, keep at least:
- summary JSON
- sample outputs JSON
- trainer log history JSON
- artifact manifest JSON
- adapter directory path

### Step 6

Back on local:
- `python scripts/training/import_colab_run.py --summary ... --sample-outputs ... --trainer-log ...`
- `python scripts/training/render_training_summary.py --run-dir runs\training\<run_name>`

This imports the run into a canonical local folder and renders a readable summary.

## 7. Preference Training Workflow

Preference training follows the same flow, but only after:
- generation quality is already stable
- ranking is the current bottleneck
- preference dataset quality is acceptable

Extra inputs:
- `data/preference/*.jsonl`
- promoted SFT checkpoint path
- `configs/training/preference_v1.yaml`

## 8. Required Run Metadata

Each Colab run must remain traceable. Keep at minimum:
- `run_name`
- `dataset_version`
- `prompt_version`
- `config_path`
- `base_model`
- `execution_target = google_colab_pro`
- `checkpoint_dir`
- `train_metrics`
- `eval_metrics`
- `sample_output_count`

If these are missing, the run should not be treated as reproducible.

## 9. Common Failure Modes

- editing config directly inside the notebook and not syncing the change back
- using an unversioned dataset copy from Drive
- saving the checkpoint but not saving summary artifacts
- changing prompts without changing `prompt_version`
- ending the Colab session before writing artifacts to Drive
- calling a separate `trainer.evaluate()` after `trainer.train()` in a notebook without removing `NotebookProgressCallback` first; this can raise `on_train_begin must be called before on_evaluate`

## 10. Acceptance Criteria

The Colab setup is complete when:
- the repo has a working bundle script
- the repo has a runnable notebook
- training configs declare `execution_target = google_colab_pro`
- Colab writes traceable report artifacts
- the local repo can import those artifacts into `runs/training/`

## 11. Next Work

After this setup:
- run SFT v1 on the current seed dataset to validate the loop
- do not treat that run as final quality evidence
- expand the reviewed dataset before serious training decisions
