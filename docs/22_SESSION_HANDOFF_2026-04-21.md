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

