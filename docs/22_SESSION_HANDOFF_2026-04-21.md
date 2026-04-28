# Session Handoff - 2026-04-21

## Muc dich cua file nay

File nay la ban ghi handoff de dung lai phien lam viec hien tai va tiep tuc o phien sau ma khong phai phan tich lai tu dau.

Muc tieu cua ca session hom nay la:

- chuyen bo tai lieu `00-21` thanh mot repo thuc thi duoc
- chay va danh gia nhieu vong `SFT v1` tren Google Colab Pro
- khoa runtime flow de checkpoint co the dung cho internal testing
- dat mot promotion gate ro rang de biet khi nao checkpoint duoc di tiep

## Ket qua tong quan

Den cuoi session:

- repo da duoc dung thanh mot khung thuc thi hoan chinh
- da co seed dataset, scripts build/eval, Colab notebook, runtime processor, promotion gate, Android benchmark scaffold
- checkpoint dang theo doi la `sft_v1_schema_forced`
- trang thai chinh thuc hien tai cua checkpoint la `internal_test_ready`
- Android benchmark gate van `pending` vi chua co so do that tren thiet bi

## Nhung gi da lam xong

### 1. Chuyen bo tai lieu thanh repo thuc thi

Da tao repo `dating-assistant-model` voi cac nhom thanh phan:

- `docs/` cho spec va handoff
- `configs/` cho schema, prompts, training, Android runtime
- `data/` cho reviewed, SFT, preference
- `scripts/` cho data, eval, training, inference, Android helpers
- `notebooks/` cho Google Colab Pro
- `tests/` cho regression tests

Da bo sung them bo tai lieu giai thich va plan:

- `11_FILE_BY_FILE_WALKTHROUGH.md`
- `12_LOCKED_DECISIONS_REGISTER.md`
- `13_GAP_ANALYSIS_AND_NORMALIZATION.md`
- `14_MASTER_IMPLEMENTATION_BRIEF.md`
- `15-19` cho execution plans
- `20_GOOGLE_COLAB_PRO_TRAINING_SETUP.md`
- `21_FULL_PROJECT_EXPLANATION.md`

### 2. Tao du lieu va pipeline co the chay duoc

Da tao seed reviewed dataset va builder scripts cho:

- `data/reviewed/`
- `data/sft/`
- `data/preference/`

Da build duoc:

- `SFT` dataset
- `preference` dataset
- baseline request pack

### 3. Dung baseline va eval scaffold

Da tao:

- model runner abstraction
- mock baseline runner
- scoring pipeline
- summary renderer
- error analysis stub

Muc dich la de khi co backend inference that thi co the cam vao ngay, khong phai viet lai pipeline danh gia.

### 4. Chuyen training sang Google Colab Pro

Da tao:

- Colab bundle generator
- Colab SFT notebook
- import flow de lay report tu Colab ve local repo
- markdown training summary renderer

Training hien tai duoc thuc hien tren:

- `Qwen/Qwen2.5-3B-Instruct`
- LoRA / Unsloth flow tren Colab Pro

### 5. Chay nhieu vong SFT va sua lien tuc

Da chay cac bien the:

- `sft_v1`
- `sft_v1_contract_only`
- `sft_v1_schema_forced`

Checkpoint co y nghia nhat hien tai la:

- `runs/training/sft_v1_schema_forced/`

### 6. Khoa runtime flow de model co the dung duoc trong san pham

Da them:

- canonicalizer de backfill va recompute `total_score`
- runtime processor voi parse flow day du
- runtime validation mode tach biet voi strict mode
- runtime eval cho training outputs

Parse flow hien tai:

1. `strict`
2. `soft_repair`
3. `canonicalize_final_output`
4. `reformat_once`
5. `reply_only_fallback`
6. `controlled_error`

### 7. Them training gate va Android benchmark gate

Da tao:

- `sample_output_eval`
- `runtime_eval`
- `promotion_gate`
- Android benchmark template
- benchmark evaluator

Hien tai run `sft_v1_schema_forced` da co:

- `promotion_gate.json`
- `runtime_eval_summary.json`
- `training_run_summary.md`
- `android_benchmark_results.json`

## Cac loi da gap va da fix

### Loi 1. `total_score` trong docs/template khong khop cong thuc trong rubric

Van de:

- co vi du score trong docs va template khong dung voi cong thuc trong spec

Tac hai:

- model hoc nham target
- validator va nguoi doc se nham ve score logic

Da fix:

- chuan hoa lai cong thuc va cac vi du
- sua docs, data template va helper scripts

### Loi 2. `trainer.evaluate()` tren Colab bi loi `on_train_begin must be called before on_evaluate`

Van de:

- `NotebookProgressCallback` cua `transformers` gay loi khi evaluate sau training trong notebook

Tac hai:

- run bi dung o buoc eval du training da xong

Da fix:

- loai callback notebook truoc khi goi `trainer.evaluate()`

Ly do:

- callback nay phu hop cho progress bar notebook, nhung khong on dinh o flow train roi evaluate rieng

### Loi 3. Notebook decode ca prompt + output nen nhin nhu model dang echo prompt

Van de:

- notebook cu decode toan bo sequence thay vi chi decode token moi sinh

Tac hai:

- danh gia sai hanh vi cua model
- khong biet model that su echo prompt hay chi la cach notebook hien thi

Da fix:

- notebook chi decode phan generated tokens
- them cac co `echoes_prompt`, `valid_json`, `valid_final_contract`

### Loi 4. Lich train ban dau qua yeu, gan nhu model chua hoc gi

Van de:

- voi dataset nho, config cu cho ra rat it optimizer steps
- warmup, accumulation va epoch khong phu hop

Tac hai:

- run dau tien co loss khong qua xau nhung output hanh vi rat te

Da fix:

- giam `gradient_accumulation_steps`
- dua `warmup_steps` ve `0`
- tang `num_train_epochs`

Ly do:

- dataset seed rat nho, nen can nhieu update thuc te hon thay vi schedule "dep" ve ly thuyet

### Loi 5. Model bi schema drift do hoc nhieu dang output khac nhau

Van de:

- `SFT` ban dau tron `full_task`, `analysis_only`, `generation_only`, `ranking_only`

Tac hai:

- model hoc mot schema lai
- sinh ra field la, drift khoi final contract

Da fix:

- tao bien the `sft_v1_contract_only`

Ket luan sau khi thu:

- viec cat ve `contract_only` co tac dung, nhung chua du de ep model vao exact final schema

### Loi 6. Model van sinh JSON hop le nhung sai exact final contract

Van de:

- sau `contract_only`, model van ra cac field nhu `reason`, `score`, `response`, hoac thieu `analysis`

Tac hai:

- output dung y tuong nhung khong dung contract cua san pham

Da fix:

- tao bien the `sft_v1_schema_forced`
- bo prompt/schema forcing ro hon

Ket qua:

- run `schema_forced` la run tot nhat cho toi thoi diem hien tai

### Loi 7. Nghi ngo truncation, da tang `max_new_tokens`

Van de:

- mot sample bi cat giua JSON

Tac hai:

- parse fail

Da fix:

- dua `generation.max_new_tokens` len `384`
- notebook doc gia tri nay tu config thay vi hard-code

Ket luan sau khi thu:

- tang token budget co giai quyet mot phan, nhung nut that chinh sau cung khong phai do truncation

### Loi 8. Model thuong bo sot `total_score`

Van de:

- raw output nhieu luc co `scores` nhung thieu `total_score`

Tac hai:

- strict validation fail
- raw checkpoint khong duoc promote theo gate strict

Da fix theo huong engineering:

- them `canonicalize_final_output()`
- tu dong backfill `total_score`
- recompute `total_score` neu model in sai

Ly do:

- `total_score` la field co the suy ra xac dinh tu `scores`
- khong can tiep tuc dot them vong train chi de ep model in dung mot field co the tinh lai

### Loi 9. Validator local va runtime validator khong cung mot chuan

Van de:

- local validator chat hon runtime flow
- notebook/runtime co the pass, nhung local script lai fail

Tac hai:

- danh gia khong nhat quan

Da fix:

- them `--mode runtime|schema|strict` vao validator
- default moi la `runtime`
- giu `strict` cho audit

### Loi 10. Baseline/internal eval truoc do cham theo raw output thay vi runtime behavior that

Van de:

- output thieu `total_score` co the bi fail du runtime co the canonicalize ngon lanh

Tac hai:

- gate danh gia khong phan anh dung san pham

Da fix:

- scoring pipeline gio canonicalize truoc khi cham
- giu them strict metrics de audit

### Loi 11. Can co gate ro rang de biet checkpoint dang o muc nao

Van de:

- khong co ket luan chinh thuc sau moi run

Tac hai:

- kho quyet dinh co nen train tiep, internal test hay sang preference

Da fix:

- them `promotion_gate`
- phan loai:
  - `needs_more_training`
  - `internal_test_ready`
  - `preference_gate_candidate`
  - `beta_internal_ready`

### Loi 12. Android benchmark phan scaffold chua co data that

Van de:

- chua co log benchmark that
- may local hien khong co `adb`

Tac hai:

- khong the dien metric that
- khong the nang gate len `beta_internal_ready`

Da fix mot phan:

- tao benchmark template va evaluator
- dien metadata that cua run hien tai
- dien ten 2 may muc tieu:
  - `Xiaomi Redmi Note 9S`
  - `Samsung Galaxy S21+`

Chua fix duoc phan so lieu:

- vi chua co on-device measurements

## Trang thai hien tai cua project

Checkpoint dang theo doi:

- `runs/training/sft_v1_schema_forced/`

Trang thai promotion gate hien tai:

- `status = internal_test_ready`
- `benchmark_status = pending`

Y nghia:

- checkpoint du tot de internal test neu dat sau runtime canonicalizer
- checkpoint chua du sach de coi la raw production checkpoint
- checkpoint chua the nang len gate tiep theo vi thieu Android benchmark that

Runtime eval hien tai:

- `ok_count = 3/3`
- `reply_only_fallback_count = 0`
- `controlled_error_count = 0`
- `canonicalized_count = 3/3`

Y nghia:

- ca `3/3` sample outputs cua training run deu di qua runtime processor thanh cong
- nhung `3/3` van can canonicalization

Sample/raw contract status hien tai:

- `reported_valid_final_contract_count = 1/3`
- `runtime_valid_count = 3/3`
- `strict_valid_count = 0/3`

## Cac file quan trong can mo dau tien o phien sau

### File tong hop trang thai run

- `runs/training/sft_v1_schema_forced/training_run_summary.md`
- `runs/training/sft_v1_schema_forced/promotion_gate.json`
- `runs/training/sft_v1_schema_forced/runtime_eval_summary.json`

### File benchmark Android

- `runs/training/sft_v1_schema_forced/android_benchmark_results.json`
- `runs/training/sft_v1_schema_forced/android_benchmark_fill_guide.md`

### File runtime/training config quan trong

- `configs/training/sft_v1_schema_forced.yaml`
- `configs/android/runtime_defaults.json`
- `scripts/_lib/runtime_processor.py`
- `scripts/training/evaluate_promotion_gate.py`

## Viec dang lam do

Viec dang mo nhat hien tai la:

- hoan tat Android benchmark gate cho 2 may:
  - `Xiaomi Redmi Note 9S`
  - `Samsung Galaxy S21+`

Ly do day la viec dung thu tu nhat:

- checkpoint da du de internal test theo runtime flow
- diem chan hien tai khong con nam o training scaffold
- diem chan hien tai nam o benchmark that tren thiet bi

## Viec se lam tiep theo

### Pha 1. Hoan tat Android benchmark that

Can co:

- quantization that tren moi may
- parse pass rate
- reply_only_fallback rate
- controlled error rate
- first load / first token / end-to-end latency
- peak RAM
- temperature delta
- battery delta

Sau khi dien xong, chay:

```powershell
python scripts/android/evaluate_benchmark_results.py --results runs\training\sft_v1_schema_forced\android_benchmark_results.json
python scripts/training/evaluate_promotion_gate.py --run-dir runs\training\sft_v1_schema_forced
python scripts/training/render_training_summary.py --run-dir runs\training\sft_v1_schema_forced
```

Muc tieu:

- neu benchmark pass va checkpoint van `internal_test_ready`, gate co the nang len `beta_internal_ready`

### Pha 2. Internal testing tren runtime that

Neu benchmark on-device dat:

- dung checkpoint sau runtime canonicalizer
- collect logs ve parse failures, fallback usage, va truong hop output kem tu nhien

Muc tieu:

- xac dinh xem loi thuc te con lai la:
  - chi la thieu data
  - hay can train them
  - hay can siet prompt/runtime them

### Pha 3. Chi train tiep neu co ly do that

Chi nen train tiep neu internal testing cho thay:

- content quality chua dat
- taxonomy drift gay ra loi that su nghiem trong
- runtime canonicalization chua du de bao ve app

Huong train tiep khi can:

- mo rong reviewed dataset
- chay `sft_v2`
- chi mo `preference_v1` khi checkpoint da on dinh o muc runtime/product

## Quy tac de tiep tuc dung huong

1. Khong duoc dien benchmark so lieu "uoc luong" vao file benchmark gate.
2. Khong duoc promote checkpoint raw neu van phai dua vao strict cleanliness.
3. Co the internal test checkpoint hien tai, nhung phai dat sau runtime canonicalizer.
4. Chi train them khi benchmark/internal logs cho thay can thiet.
5. Khong mo `preference training` qua som.

## Resume plan cho phien sau

### Neu da co so benchmark Android that

Lam theo thu tu:

1. Dien `android_benchmark_results.json`
2. Chay `evaluate_benchmark_results.py`
3. Chay `evaluate_promotion_gate.py`
4. Chay `render_training_summary.py`
5. Doc `training_run_summary.md`
6. Quyết dinh checkpoint da len `beta_internal_ready` hay chua

### Neu chua co so benchmark Android that

Lam theo thu tu:

1. Khong train tiep ngay
2. Thu benchmark that tren `Xiaomi Redmi Note 9S`
3. Thu benchmark that tren `Samsung Galaxy S21+`
4. Dien file benchmark
5. Chay lai benchmark gate

## Ket luan ngan

Tinh den cuoi session nay:

- phan kho nhat cua training/runtime scaffold da xong
- checkpoint tot nhat hien tai la `sft_v1_schema_forced`
- checkpoint nay da du de internal test qua runtime flow
- nut chan lon nhat con lai la Android benchmark that, khong phai repo scaffold nua

## Update tiep tuc 2026-04-22

Da co them tien trien runtime Android that:

- app da chay duoc `gguf_llama.cpp` voi model `.gguf` that tren `OnePlus 9R`
- da tao smoke session that tai:
  - `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_gemma_smoke.json`
- smoke session xac nhan:
  - `runner_type = gguf_llama.cpp`
  - `valid_for_promotion_gate = false`
  - benchmark chay bang model GGUF chung, khong phai checkpoint promote cua project

Nhung bug/runtime fixes da duoc them:

- sua bug native `stop_generation_position` bi cong du user prompt length
- them timeout/isolation theo tung case trong `BenchmarkEngine` de tranh treo ca session
- benchmark pack loader da nuot duoc UTF-8 BOM JSONL tren Windows
- them file trigger `benchmark_autorun.flag` vi intent extra `--ez autorun true` khong on dinh tren may OnePlus nay

Nhung gi smoke session cho thay:

- app/runtime wiring da thong end-to-end tren may that
- model `gemma-3n-E2B-it-Q3_K_M.gguf` khong dat schema contract cua project
- smoke case roi vao `reply_only_fallback`, dung voi ky vong khi chua co project GGUF that

Nut chan hien tai van giu nguyen:

- repo van chua co checkpoint/adapters that cua `sft_v1_schema_forced`
- vi vay chua export duoc project `.gguf`
- vi vay chua co benchmark that co gia tri promotion gate
- them nua, `OnePlus 9R` khong nam trong 2 target devices gate hien tai (`Xiaomi Redmi Note 9S`, `Samsung Galaxy S21+`)

## Update tiep tuc 2026-04-23

Da thay placeholder exporter bang flow plan/export GGUF that o:

- `scripts/export/export_gguf.py`

Flow moi lam duoc cac viec:

- doc `manifest.json` + `artifact_manifest.json` cua run training
- resolve `base_model`
- nhan `checkpoint_dir` tu Colab artifact manifest
- map duong dan `/content/drive/...` sang local synced dir qua `--local-colab-root`
- detect layout checkpoint:
  - `adapter`
  - `full_hf_model`
  - `missing`
  - `unknown`
- tao `export_manifest.json` + `export_commands.ps1`
- neu du artifact local thi co the merge adapter, convert F16 GGUF, va quantize

Da them test moi:

- `tests/test_export_gguf.py`

Ket qua verify hien tai:

- `python -m unittest discover -s tests` -> pass `50/50`

Da chay dry-run cho run hien tai:

- lenh:

```powershell
python scripts/export/export_gguf.py --run-dir runs\training\sft_v1_schema_forced --output-dir exports\gguf\sft_v1_schema_forced_plan --promotion-gate-candidate
```

- artifacts:
  - `exports/gguf/sft_v1_schema_forced_plan/export_manifest.json`
  - `exports/gguf/sft_v1_schema_forced_plan/export_commands.ps1`

Dry-run nay xac nhan ro nut chan thuc te:

- `checkpoint_dir_requested = /content/drive/MyDrive/dating-assistant-model/checkpoints/sft_v1_schema_forced`
- `checkpoint_dir_resolved = null`
- `checkpoint_layout = missing`
- `quantize_binary = null`

Nghia la de co `.gguf` project that, phai co it nhat 2 dieu kien:

1. co local synced copy cua checkpoint Colab va map bang `--local-colab-root`
2. co `llama-quantize` binary host-side neu muon tao cac ban `Q4_K_M`, `Q5_K_M`, `Q8_0`

Resume plan chinh xac hon tu diem nay:

1. tim hoac sync local checkpoint tu Colab/Drive
2. neu la adapter, chay exporter voi `--local-colab-root` de merge + convert F16
3. build hoac cung cap `llama-quantize`
4. tao project GGUF
5. push len Android runtime va benchmark that

## Update tiep tuc 2026-04-23 (checkpoint local da co)

Da nhan duoc local adapter checkpoint tai:

- `C:\Users\Admin\Downloads\sft_v1_schema_forced-20260423T013330Z-3-001\sft_v1_schema_forced`

Checkpoint nay la PEFT adapter that, khong con la placeholder:

- co `adapter_config.json`
- co `adapter_model.safetensors`
- co cac `checkpoint-*` trung gian

Da cai stack export local tren Windows:

- `torch`
- `transformers`
- `peft`
- `sentencepiece`
- `safetensors`
- `accelerate`

Da sua exporter de:

- doc `adapter_config.json`
- fallback sang `adapter_base_model` neu `manifest` thieu `base_model`
- tranh `device_map=auto` khi merge tren CPU de PEFT khong vo vi meta/offload tensors

Da export duoc project GGUF that tu checkpoint local:

- F16 plan/export dir:
  - `D:\dating_assistant_exports\sft_v1_schema_forced_release`
- artifact chinh:
  - `D:\dating_assistant_exports\sft_v1_schema_forced_release\sft_v1_schema_forced-f16.gguf`
  - `D:\dating_assistant_exports\sft_v1_schema_forced_release\sft_v1_schema_forced-Q8_0.gguf`
  - `D:\dating_assistant_exports\sft_v1_schema_forced_release\benchmark_model_manifest.json`

Ghi chu ky thuat:

- `convert_hf_to_gguf.py` co the xuat truc tiep `Q8_0`
- khong can `llama-quantize` cho `Q8_0`
- vi vay da co duong chay Android smoke that du chua co `Q4_K_M`

Da push `sft_v1_schema_forced-Q8_0.gguf` len `OnePlus 9R` va chay smoke benchmark that.

Smoke session moi:

- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q8_smoke.json`

Ket qua smoke session:

- `runner_type = gguf_llama.cpp`
- `valid_for_promotion_gate = true`
- `run_name = sft_v1_schema_forced`
- `first_load_time_ms = 3431`
- `avg_first_token_latency_ms = 138785`
- `avg_end_to_end_latency_ms = 138785`
- `peak_ram_mb = 3010`
- `temperature_delta_c = 0.4`
- `controlled_error_rate = 1.0`
- case `ambiguous__pass1_only` bi `pass1_timeout`

Y nghia:

- project GGUF that da chay duoc end-to-end tren Android runtime that
- wiring manifest + runner + benchmark pack da khop
- nhung `Q8_0` tren `OnePlus 9R` van qua cham cho benchmark that co ich
- pack day du 10 case tren may nay se rat lau, vi case smoke 1 request da ton ~139 giay va timeout o pass1

Trang thai moi cua blocker:

- blocker "khong co project GGUF that" da duoc go
- blocker lon tiep theo la quantization / performance, khong con la export nua
- can co ban nhe hon (`Q4_K_M` hoac tuong duong) de benchmark that thuc dung tren Android

## Update tiep tuc 2026-04-23 (Q4_K_M da chay full pack)

Da lay duoc `llama-quantize` host-side tu release Windows CPU chinh thuc cua `ggml-org/llama.cpp`:

- release: `b8892`
- binary: `D:\tools\llama-b8892-win-cpu-x64\llama-quantize.exe`

Da quantize tu:

- input: `D:\dating_assistant_exports\sft_v1_schema_forced_release\sft_v1_schema_forced-f16.gguf`

ra:

- `D:\dating_assistant_exports\sft_v1_schema_forced_release\sft_v1_schema_forced-Q4_K_M.gguf`
- `D:\dating_assistant_exports\sft_v1_schema_forced_release\sft_v1_schema_forced-Q8_0.gguf`

Kich thuoc quan trong:

- `F16` ~ `6.18 GB`
- `Q8_0` ~ `3.29 GB`
- `Q4_K_M` ~ `1.93 GB`

Da dong bo lai release manifest/export manifest:

- `D:\dating_assistant_exports\sft_v1_schema_forced_release\benchmark_model_manifest.json`
- `D:\dating_assistant_exports\sft_v1_schema_forced_release\export_manifest.json`

### So sanh smoke that tren OnePlus 9R

Smoke `Q8_0`:

- file:
  - `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q8_smoke.json`
- ket qua:
  - `first_load_time_ms = 3431`
  - `avg_first_token_latency_ms = 138785`
  - `avg_end_to_end_latency_ms = 138785`
  - `controlled_error_rate = 1.0`
  - `pass1_timeout`

Smoke `Q4_K_M`:

- file:
  - `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_smoke.json`
- ket qua:
  - `first_load_time_ms = 2255`
  - `avg_first_token_latency_ms = 21042`
  - `avg_end_to_end_latency_ms = 66149`
  - `reply_only_fallback_rate = 1.0`
  - khong con `timeout`, nhung parse van fail

### Full pack 10 case tren OnePlus 9R voi `Q4_K_M`

Da chay xong full pack that va keo session ve:

- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_full.json`

Tong ket aggregate:

- `runner_type = gguf_llama.cpp`
- `valid_for_promotion_gate = true`
- `first_load_time_ms = 1075`
- `parse_pass_rate = 0.0`
- `reply_only_fallback_rate = 1.0`
- `controlled_error_rate = 0.0`
- `avg_first_token_latency_ms = 19391.1`
- `avg_end_to_end_latency_ms = 55671.0`
- `peak_ram_mb = 2295`
- `battery_delta_percent = 3.0`
- `temperature_delta_c = 3.8`

Y nghia cua full pack nay:

- `Q4_K_M` da du nhanh de chay full 10 case tren `OnePlus 9R`
- nhung model van khong dat schema contract tren runtime Android
- toan bo 10 case roi vao `reply_only_fallback`
- nen blocker chinh bay gio la `output quality / schema adherence`, khong con la export hay toc do co ban nua

Trang thai thuc te sau update nay:

1. project GGUF that da co
2. `Q4_K_M` da du de benchmark that tren may Android that
3. benchmark gate chinh thuc van chua the promote vi:
   - thiet bi khong phai `Xiaomi Redmi Note 9S` / `Samsung Galaxy S21+`
   - `parse_pass_rate = 0.0`
4. huong tiep theo khong con la "lam sao export GGUF", ma la:
   - cai thien prompt/schema adherence
   - hoac fine-tune them de Android runtime parse duoc output that

## Update tiep tuc 2026-04-23 (debug snapshot inline trong benchmark session)

Da them instrumentation de moi `case` trong Android benchmark session luu debug snapshot inline thay vi chi co `reply_preview` va `notes`.

Schema moi trong `BenchmarkCaseResult`:

- `debug.pass1.system_prompt`
- `debug.pass1.user_prompt`
- `debug.pass1.raw_text`
- `debug.pass1.first_token_latency_ms`
- `debug.pass1.parse_stage_used`
- `debug.pass1.parse_errors`
- `debug.pass2.*` cho nhung case co pass 2
- `debug.pass2.reformatted_text` khi `RetryHandler` tra ve payload da reformat

Tac dung:

- co the xem prompt that va raw generation cho tung case ngay trong `benchmark_session_latest.json`
- phan biet duoc parse fail do schema thieu field, output bi cat, hay sai chat template/runtime contract
- session cu van doc duoc binh thuong vi field `debug` moi co default rong

Test da them:

- pass1_only success luu day du `debug.pass1`
- pass1 parse fail luu `raw_text` va `parse_errors`
- pass2 parse fail luu ca `debug.pass1`, `debug.pass2`, va `reformatted_text`
- regression test decode session cu `benchmark_session_oneplus9r_sft_v1_schema_forced_q4_full.json`

Xac minh:

- `.\gradlew.bat testDebugUnitTest` pass

Bam tiep theo sau update nay:

1. chay lai 1-case smoke tren Android
2. keo `benchmark_session_latest.json` ve may
3. doc `debug.pass1` / `debug.pass2` de quyet dinh sua prompt hay parser truoc

## Update tiep tuc 2026-04-23 (UTF-8 loader fix da xac nhan)

Da sua `BenchmarkPackLoader` de doc benchmark JSONL bang `UTF-8` co dinh thay vi charset mac dinh cua thiet bi.

Xac minh:

- them unit test giu nguyen text tieng Viet co dau trong `BenchmarkPackLoaderTest`
- `.\gradlew.bat testDebugUnitTest` pass
- chay lai smoke 1 case tren `OnePlus 9R` voi app moi
- session moi:
  - `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_debug_smoke_utf8fix.json`

Ket qua sau fix:

- `debug.pass1.user_prompt` da dung UTF-8, khong con mojibake
- `debug.pass1.raw_text` cung la UTF-8 dung
- benchmark van `parse_pass = false`
- raw output that cua model van chi tra:
  - `options[].reply`
  - `options[].rationale`
- model van thieu toan bo `analysis` trong `pass1`

Y nghia:

- blocker encoding o benchmark pack loader da duoc go
- parse fail hien tai khong con den tu corruption cua input JSONL
- blocker tiep theo la runtime prompt / output contract cua model tren Android, khong phai file encoding nua

## Update tiep tuc 2026-04-23 (prompt/retry experiments tren Android runtime)

Da thu them 3 huong lien tiep de keo `pass1` ve dung contract ngay tren `OnePlus 9R`:

1. siet `pass1` bang full-contract prompt gan voi training prompt
2. align `pass1` voi exact training prompt + giu `conversation_goal` trong user prompt
3. them `ModelRetryHandler` co ngu canh de reformat output sau khi parse fail

Code/runtime da them:

- `RetryHandler` co context prompt thay vi chi nhan raw text
- `BenchmarkEngine` thu `pass1_reformat` va `pass2_reformat` sau khi parse fail
- `RealRuntime` co `ModelRetryHandler` dung `reformat_json_v1.txt`
- formatter giu `conversation_goal` trong prompt JSON

Xac minh ky thuat:

- `.\gradlew.bat testDebugUnitTest` pass sau khi them retry flow

Ket qua benchmark smoke that:

### 1. Full-contract prompt

- artifact:
  - `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_debug_smoke_promptfix.json`
- ket qua:
  - `pass1_timeout`
- y nghia:
  - ep model sinh full contract ngay tu pass1 la qua nang tren runtime Android hien tai

### 2. Train-aligned prompt

- artifact:
  - `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_debug_smoke_trainalign.json`
- ket qua:
  - van `pass1_timeout`
- y nghia:
  - prompt train goc cung khong cuu duoc first-token latency tren may nay

### 3. Fast pass1 + model-backed retry

- artifact gan dat nhat:
  - `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_debug_smoke_retry_fastpass1_v2.json`
- ket qua:
  - raw `pass1` ra nhanh lai
  - `reformatted_text` gan dung contract
  - nhung van thieu `analysis.signal_summary`, `analysis.confidence`
  - van sinh enum sai nhu `warm_and_receptive`

- artifact moi nhat:
  - `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_debug_smoke_retry_fastpass1_v3.json`
- ket qua:
  - raw output drift sang shape la:
    - top-level input echo
    - `pass_1_output`
    - `reply_options`
  - `pass1_reformat` bi timeout

Ket luan moi:

- encoding bug da xong
- prompt-only tuning da den nguong giam dan
- retry bang model co tinh kha thi, nhung chua on dinh va chua dat contract
- blocker tiep theo khong con la "prompt viet chua dung cau", ma la:
  - can them runtime canonicalization / parser projection cho cac shape sai gan-dung
  - hoac train lai checkpoint co awareness cho 2-pass Android runtime

## Update tiep tuc 2026-04-23 (pass1 near-miss projection da pass smoke tren OnePlus 9R)

Da them `near_miss pass1 projection` trong Android runtime parser de canonicalize cac shape gan-dung ma model dang sinh ra tren thiet bi:

- top-level `pass_1_output` duoc lift thanh `options`
- `pass_1_output[0].reply_options` duoc lift thanh `options`
- `analysis` string duoc dung lam `signal_summary`
- `analysis` object thieu field duoc backfill bang default bao thu
- alias enum `warm_and_receptive -> light_and_receptive`

Code/runtime da cap nhat:

- `BenchmarkRuntimeProcessor.kt` co them `near_miss_projection` cho `parsePass1`
- test parser bo sung cac shape v2 / v3 va cac negative cases trong `BenchmarkRuntimeProcessorTest.kt`

Xac minh ky thuat:

- `.\gradlew.bat testDebugUnitTest` pass
- build `assembleDebug` pass

Xac minh tren may that:

- da cai lai APK debug len `OnePlus 9R`
- da push smoke pack 1 case UTF-8 sach len app benchmark dir
- da autorun benchmark voi `model.gguf` hien co tren may
- artifact moi:
  - `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_debug_smoke_nearmiss_projection.json`

Ket qua smoke moi:

- `parse_pass_rate = 1.0`
- `reply_only_fallback_rate = 0.0`
- `stage_used = pass1_near_miss_projection`
- `debug.pass1.parse_stage_used = near_miss_projection`

Y nghia:

- blocker `pass1 parse_pass_rate = 0.0` tren Android da duoc go o smoke case `ambiguous__pass1_only`
- buoc tiep theo hop ly la chay lai full `10-case` tren `OnePlus 9R` de xem projection nay co giup duoc ca pack hay chi cuu shape smoke

## Update tiep tuc 2026-04-23 (full 10-case OnePlus 9R sau near-miss projection)

Da chay lai full benchmark pack `10-case` tren `OnePlus 9R` voi APK da co `pass1 near_miss_projection`.

Artifact moi:

- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_full_nearmiss_projection.json`

Tong ket aggregate:

- `parse_pass_rate = 0.2`
- `reply_only_fallback_rate = 0.4`
- `controlled_error_rate = 0.4`
- `avg_first_token_latency_ms = 113069.9`
- `avg_end_to_end_latency_ms = 214188.0`

Phan bo stage:

- `pass1_near_miss_projection`: 2 case
- `reply_only_fallback`: 4 case
- `pass2_timeout`: 4 case

Chi tiet quan trong:

- `pass1_only` da pass duoc 2/5 case:
  - `reply_after_delay__pass1_only`
  - `dry_low_effort__pass1_only`
- 3 case `pass1_only` con lai van fail parse va roi vao `reply_only_fallback`:
  - `ambiguous__pass1_only`
  - `light_flirt__pass1_only`
  - `overthinking__pass1_only`
- 4 case `pass1_and_pass2` da parse qua `pass1` bang `near_miss_projection`, nhung deu ket thuc o `pass2_timeout`:
  - `reply_after_delay__pass1_and_pass2`
  - `dry_low_effort__pass1_and_pass2`
  - `light_flirt__pass1_and_pass2`
  - `overthinking__pass1_and_pass2`

Y nghia:

- `near_miss_projection` da giai quyet duoc mot phan blocker `pass1 = 0.0`, nhung chua du de cuu ca pack
- blocker hien tai da chuyen ro rang sang 2 nhom:
  - mot so `pass1_only` van sinh malformed JSON qua xa de projection hien tai sua duoc
  - toan bo `pass1_and_pass2` dang mac `pass2_timeout` tren `OnePlus 9R`

Buoc tiep theo hop ly:

- uu tien giam chi phi `pass2` tren Android runtime truoc, vi day la blocker lon nhat cua nhom `pass1_and_pass2`
- sau do moi quay lai mo rong `pass1` projection cho 3 case `pass1_only` con fail

## Update tiep tuc 2026-04-23 (pass2 compact projection da pass smoke tren OnePlus 9R)

Da giam chi phi `pass2` theo 3 huong:

- bo duplicate `pass1_output` trong `formatPass2`
- rut gon `pass_2_v1.txt`
- doi `pass2` sang compact scoring contract:
  - model chi tra `scores[0..2]` + `best_option_index`
  - runtime project score bundles nay tro lai `Pass2Output` day du bang cach giu nguyen `reply/rationale` tu `pass1`
  - `total_score` duoc tinh lai local

Code/runtime da cap nhat:

- `MockRuntime.kt` rut gon `formatPass2`
- `RealRuntime.kt` dung compact `pass2` prompt va `PASS2_PREDICT_LENGTH` nho hon
- `BenchmarkRuntimeProcessor.kt` co them `compact_projection` cho `parsePass2`
- `BenchmarkEngine.kt` parse `pass2` voi context `pass1Output`
- them test parser compact pass2 trong `BenchmarkRuntimeProcessorTest.kt`
- them test formatter trong `PromptFormatterTest.kt`

Xac minh ky thuat:

- `.\gradlew.bat testDebugUnitTest` pass
- `.\gradlew.bat assembleDebug` pass

Xac minh tren may that:

- smoke artifact moi:
  - `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_smoke_pass2_compact_reply_after_delay.json`
- ket qua:
  - `parse_pass_rate = 1.0`
  - `reply_only_fallback_rate = 0.0`
  - `stage_used = pass1_near_miss_projection+pass2_compact_projection`
  - `pass2_stage = compact_projection`
  - `end_to_end_latency_ms = 131448`

Y nghia:

- blocker `pass2_timeout` da duoc go tren smoke case `reply_after_delay__pass1_and_pass2`
- compact `pass2` contract la huong dung hon so voi bat model lap lai full `reply/rationale/scores/total_score`

Trang thai full pack:

- da trigger lai full `10-case` tren `OnePlus 9R` sau compact pass2
- nhung app khong ghi session trung gian, va sau >40 phut van chua xuat `benchmark_session_latest.json`
- process van an CPU cao, nen run da duoc `force-stop` de tranh dot pin vo ich
- vi vay hien chua co artifact full-pack moi cho compact `pass2`

Buoc tiep theo hop ly:

- chay lai full `10-case` tren `OnePlus 9R`, nhung can them checkpoint/session flushing theo tung case hoac telemetry tien do de biet run dang ket o case nao
- neu muon co ket qua nhanh hon truoc, co the chia pack thanh tung nhom nho de do tac dong cua compact `pass2` truoc khi quay lai full pack

## Update tiep tuc 2026-04-23 (checkpoint flush da verify tren may that)

Da them progress checkpoint vao `BenchmarkSession` va verify tren `OnePlus 9R` rang app ghi lai
`benchmark_session_latest.json` trong luc run, khong con doi den cuoi pack moi co artifact.

Schema moi trong session:

- `in_progress`
- `completed_cases`
- `total_cases`
- `current_case_index`
- `current_case_id`
- `current_case_category`
- `current_runtime_mode`
- `progress_updated_at_epoch_ms`

Xac nhan tren device:

- sau model load: `in_progress = true`, `completed_cases = 0`, `current_case_id = ambiguous__pass1_only`
- sau case 1: `completed_cases = 1`, `current_case_id = ambiguous__pass1_and_pass2`
- sau case 2: `completed_cases = 2`, `current_case_id = reply_after_delay__pass1_only`
- snapshot pull moi nhat da len `completed_cases = 3`, `current_case_id = reply_after_delay__pass1_and_pass2`

Artifact local:

- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_checkpoint_progress_probe.json`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_full_compact_checkpoint_partial_3cases.json`

3 case dau trong snapshot `partial_3cases`:

- `ambiguous__pass1_only` -> `reply_only_fallback`, `end_to_end_latency_ms = 239167`
- `ambiguous__pass1_and_pass2` -> `pass1_near_miss_projection+pass2_compact_projection`, `end_to_end_latency_ms = 183810`
- `reply_after_delay__pass1_only` -> `pass1_near_miss_projection`, `end_to_end_latency_ms = 92997`

Y nghia:

- checkpoint flush theo tung case da hoat dong dung tren app Android that
- co the monitor long-running full pack bang cach `adb pull` session file giua chung
- blocker hien tai khong con la "khong biet run dang ket o dau", ma la tiep tuc quan sat/thu full pack cho den khi xong

## Update tiep tuc 2026-04-23 (native stability probe sau checkpoint flush)

Da tiep tuc probe native runtime tren `OnePlus 9R` de phan tach 2 van de:

1. checkpoint flush/session progress co hoat dong dung hay khong
2. full-pack run bi dung do logic benchmark hay do native runtime

Ket qua:

- checkpoint flush hoat dong dung
- full-pack run truoc do khong dung vi session logic, ma do native crash trong `libggml-cpu.so`
- stack trace crash nam o `ggml_vec_dot_q6_K_q8_K` / `ggml_compute_forward_mul_mat`

Artifact tham khao:

- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_full_compact_checkpoint_partial_3cases.json`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_first4_stability_probe.json`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_first4_stability_probe_v2.json`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_first4_stability_probe_v3.json`
- `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_first4_stability_probe_v4.json`
- `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_first4_stability_probe_v4.txt`

Thu nghiem native tuning trong `ai_chat.cpp`:

- `4` threads (ban dau):
  - throughput tot hon
  - nhung full pack da crash sau `3/10` case
- `2` threads:
  - khong con crash tren subset `4` case
  - nhung ca `4/4` deu bi `pass1_timeout` o moc `120s`
- `3` threads:
  - subset `4` case chay xong khong co `SIGABRT` trong logcat
  - `parse_pass_rate = 0.25`
  - case dau `ambiguous__pass1_only` pass voi `pass1_near_miss_projection`
  - 3 case sau van timeout o `pass1`

So do tu `v4`:

- `ambiguous__pass1_only`:
  - `parse_pass = true`
  - `first_token_latency_ms = 30533`
  - `end_to_end_latency_ms = 104276`
- aggregate:
  - `avg_first_token_latency_ms = 97702`
  - `avg_end_to_end_latency_ms = 116137.75`
  - `battery_delta_percent = 3.0`
  - `temperature_delta_c = 2.9`

Doc du lieu nay, blocker moi da ro hon:

- checkpoint flush da giai quyet duoc bai toan observability
- thread cap `3` da giai quyet duoc native crash trong subset probe
- nhung throughput van suy giam manh sau case dau, kha nang cao do thermal throttling hoac long-run CPU pressure

Buoc tiep theo hop ly nhat:

- thu them `inter-case cooldown` hoac telemetry/guard theo nhiet do truoc khi chay case tiep
- sau do rerun full `10-case` tren `OnePlus 9R`
- chi khi `OnePlus` on dinh moi quay lai 2 may gate `Xiaomi Redmi Note 9S` va `Samsung Galaxy S21+`

## Update tiep tuc 2026-04-23 (cooldown probe)

Da implement `inter-case cooldown` ngay trong `BenchmarkEngine`:

- duoc tinh theo `battery.temperature_c`
- duoc append vao `case.notes` voi format `inter_case_cooldown_ms=... before ... at battery_temp_c=...`
- muc hien tai:
  - `< 42.0C` -> `5000 ms`
  - `>= 42.0C` -> `15000 ms`
  - `>= 43.5C` -> `30000 ms`
  - `>= 45.0C` -> `60000 ms`

Da test tren `OnePlus 9R` voi subset `4` case:

- artifact:
  - `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_first4_cooldown_probe_v1.json`
  - `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_first4_cooldown_probe_v1.json`
  - `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_first4_cooldown_probe_v1.txt`
- khong thay `SIGABRT` / native crash trong logcat probe nay
- `parse_pass_rate = 0.25`
- `avg_first_token_latency_ms = 74786.75`
- `avg_end_to_end_latency_ms = 156391.25`
- `temperature_delta_c = 8.2`

Chi tiet 4 case:

- `ambiguous__pass1_only` -> `pass1_timeout`
- `ambiguous__pass1_and_pass2` -> `strict_failed` + `pass1_reformat timeout`
- `reply_after_delay__pass1_only` -> `pass1_near_miss_projection` (pass)
- `reply_after_delay__pass1_and_pass2` -> `pass1_timeout`

Y nghia:

- cooldown co gia tri ve observability va on dinh, vi probe nay khong bi native crash
- nhung cooldown don thuan chua du de go blocker throughput/thermal
- van chua co dau hieu benchmark full pack se pass on dinh tren `OnePlus 9R`

Buoc tiep theo hop ly hon cooldown co dinh:

- them `pre-stage thermal guard` truoc `pass1/pass2/reformat`
- hoac hạ tiep token budget / stage timeout strategy theo mode thay vi chi chen nghi giua case

## Update tiep tuc 2026-04-24 (pre-stage thermal guard + ladder probe)

Da implement branch overnight theo huong:

- `pre-stage thermal guard` truoc `pass1`, `pass2`, `pass1_reformat`, `pass2_reformat`
- stage-specific timeout:
  - `pass1 = 150000 ms`
  - `pass2 = 90000 ms`
  - `*_reformat = 45000 ms`
- giu nguyen native baseline:
  - `N_THREADS_MAX = 3`
  - `BATCH_SIZE = 512`

Thermal guard policy hien tai:

- `< 42.0C` -> chay ngay
- `42.0C-43.4C` -> wait `10000 ms`
- `43.5C-44.4C` -> wait `30000 ms`
- `>= 44.5C` -> wait `60000 ms`, toi da `3` lan, sau do `thermal_guard_abort`

Probe A da duoc chay dung ladder tren `OnePlus 9R`:

- artifact:
  - `runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_probe4_guard_stage_v1.json`
  - `runs/training/sft_v1_schema_forced/benchmark_progress_oneplus9r_sft_v1_schema_forced_q4_probe4_guard_stage_v1.json`
  - `runs/training/sft_v1_schema_forced/benchmark_logcat_oneplus9r_sft_v1_schema_forced_q4_probe4_guard_stage_v1.txt`
- ket qua:
  - `parse_pass_rate = 0.0`
  - `reply_only_fallback_rate = 0.25`
  - `controlled_error_rate = 0.75`
  - `avg_first_token_latency_ms = 133842.0`
  - `avg_end_to_end_latency_ms = 218176.0`
  - `temperature_delta_c = 8.3`

Chi tiet 4 case:

- `ambiguous__pass1_only` -> `pass1_timeout`
- `ambiguous__pass1_and_pass2` -> `reply_only_fallback` sau `pass1_reformat timeout`
- `reply_after_delay__pass1_only` -> `pass1_timeout`
- `reply_after_delay__pass1_and_pass2` -> `pass1_timeout`

Quan sat quan trong:

- logcat probe nay khong co `SIGABRT` / `SIGSEGV`
- nhung Probe A khong dat acceptance:
  - khong dat `>= 2/4` case thoat `pass1_timeout`
  - throughput xau hon baseline cooldown-only
- vi vay ladder da dung ngay o Probe A, khong chay tiep Probe B (`6` case) hoac Probe C (`10` case)

Ket luan hien tai:

- thermal guard stage-level co gia tri ve safety/observability
- nhung voi policy hien tai, no chua go duoc blocker chinh la `pass1 throughput collapse`
- overnight branch nay duoc xem la `diagnostic complete` va da dung dung theo stop condition, khong tiep tuc dot may

Buoc tiep theo hop ly nhat:

- khong tang them guard wait nua
- thay vao do can giam tai o chinh `pass1`:
  - cat prompt/predict budget cho `pass1`
  - hoac them fast-path contract rieng cho Android `pass1`
  - hoac giam context/prompt verbosity truoc khi tiep tuc ladder
