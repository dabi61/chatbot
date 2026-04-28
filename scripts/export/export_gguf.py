from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.files import REPO_ROOT, read_json, timestamp_run_name, write_json  # noqa: E402


DEFAULT_QUANTIZATIONS = ["Q4_K_M", "Q5_K_M", "Q8_0"]
COLAB_MYDRIVE_PREFIX = "/content/drive/MyDrive/"
COLAB_SHAREDDRIVES_PREFIX = "/content/drive/Shareddrives/"
CHECKPOINT_PREFIX = "checkpoint-"


def _normalize_quantization_name(value: str) -> str:
    return value.strip().upper()


def _path_to_str(path: Path | None) -> str | None:
    return str(path) if path is not None else None


def _ps_quote(value: str | Path) -> str:
    text = str(value)
    return "'" + text.replace("'", "''") + "'"


def _format_powershell_command(argv: list[str]) -> str:
    if not argv:
        return ""
    if len(argv) == 1:
        return _ps_quote(argv[0])
    return "& " + " ".join(_ps_quote(part) for part in argv)


def _load_run_manifest(run_dir: Path) -> dict[str, Any]:
    manifest_path = run_dir / "manifest.json"
    if not manifest_path.exists():
        return {}
    payload = read_json(manifest_path)
    return payload if isinstance(payload, dict) else {}


def _load_artifact_manifest(run_dir: Path) -> dict[str, Any]:
    manifest_path = run_dir / "artifact_manifest.json"
    if not manifest_path.exists():
        return {}
    payload = read_json(manifest_path)
    return payload if isinstance(payload, dict) else {}


def _load_adapter_config(directory: Path | None) -> dict[str, Any]:
    if directory is None:
        return {}
    adapter_config_path = directory / "adapter_config.json"
    if not adapter_config_path.exists():
        return {}
    payload = read_json(adapter_config_path)
    return payload if isinstance(payload, dict) else {}


def _map_colab_checkpoint_path(path_str: str, local_colab_root: Path | None) -> Path | None:
    normalized = path_str.replace("\\", "/")
    if normalized.startswith(COLAB_MYDRIVE_PREFIX):
        if local_colab_root is None:
            return None
        relative = PurePosixPath(normalized[len(COLAB_MYDRIVE_PREFIX):])
        return local_colab_root.joinpath(*relative.parts)
    if normalized.startswith(COLAB_SHAREDDRIVES_PREFIX):
        if local_colab_root is None:
            return None
        relative = PurePosixPath(normalized[len(COLAB_SHAREDDRIVES_PREFIX):])
        return local_colab_root.joinpath(*relative.parts)
    return Path(path_str)


def _discover_quantize_binary(explicit_path: Path | None = None) -> Path | None:
    candidates: list[Path] = []
    if explicit_path is not None:
        candidates.append(explicit_path)

    which_candidates = [
        shutil.which("llama-quantize"),
        shutil.which("llama-quantize.exe"),
    ]
    for candidate in which_candidates:
        if candidate:
            candidates.append(Path(candidate))

    repo_candidates = [
        REPO_ROOT / "android_runtime" / "third_party" / "llama.cpp" / "build" / "bin" / "llama-quantize",
        REPO_ROOT / "android_runtime" / "third_party" / "llama.cpp" / "build" / "bin" / "llama-quantize.exe",
        REPO_ROOT / "android_runtime" / "third_party" / "llama.cpp" / "build-host" / "bin" / "llama-quantize",
        REPO_ROOT / "android_runtime" / "third_party" / "llama.cpp" / "build-host" / "bin" / "llama-quantize.exe",
        REPO_ROOT / "android_runtime" / "third_party" / "llama.cpp" / "build-host" / "bin" / "Release" / "llama-quantize.exe",
        REPO_ROOT / "android_runtime" / "third_party" / "llama.cpp" / "build-host" / "bin" / "Release" / "llama-quantize",
    ]
    candidates.extend(repo_candidates)

    seen: set[str] = set()
    for candidate in candidates:
        candidate_key = str(candidate)
        if candidate_key in seen:
            continue
        seen.add(candidate_key)
        if candidate.exists():
            return candidate
    return None


def _discover_converter_script(explicit_path: Path | None = None) -> Path:
    candidate = explicit_path or (
        REPO_ROOT / "android_runtime" / "third_party" / "llama.cpp" / "convert_hf_to_gguf.py"
    )
    if not candidate.exists():
        raise FileNotFoundError(f"Could not find llama.cpp converter script: {candidate}")
    return candidate


def _is_adapter_dir(directory: Path) -> bool:
    if not directory.exists() or not directory.is_dir():
        return False
    if not (directory / "adapter_config.json").exists():
        return False
    return any(
        (directory / name).exists()
        for name in ("adapter_model.safetensors", "adapter_model.bin")
    )


def _is_full_hf_model_dir(directory: Path) -> bool:
    if not directory.exists() or not directory.is_dir():
        return False
    if not (directory / "config.json").exists():
        return False
    weight_markers = (
        "model.safetensors",
        "model.safetensors.index.json",
        "pytorch_model.bin",
        "pytorch_model.bin.index.json",
    )
    return any((directory / name).exists() for name in weight_markers)


def _checkpoint_sort_key(path: Path) -> tuple[int, float]:
    try:
        suffix = int(path.name[len(CHECKPOINT_PREFIX):])
    except ValueError:
        suffix = -1
    return (suffix, path.stat().st_mtime)


def _select_checkpoint_candidate(directory: Path | None) -> Path | None:
    if directory is None or not directory.exists() or not directory.is_dir():
        return directory
    if _is_adapter_dir(directory) or _is_full_hf_model_dir(directory):
        return directory
    candidates = [
        child
        for child in directory.iterdir()
        if child.is_dir() and child.name.startswith(CHECKPOINT_PREFIX)
    ]
    if not candidates:
        return directory
    return sorted(candidates, key=_checkpoint_sort_key)[-1]


def _detect_checkpoint_layout(directory: Path | None) -> str:
    if directory is None or not directory.exists():
        return "missing"
    if _is_adapter_dir(directory):
        return "adapter"
    if _is_full_hf_model_dir(directory):
        return "full_hf_model"
    return "unknown"


def _merge_adapter_checkpoint(
    adapter_dir: Path,
    merged_dir: Path,
    base_model: str,
    overwrite: bool,
) -> None:
    if _is_full_hf_model_dir(merged_dir) and not overwrite:
        return

    try:
        from peft import PeftModel
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as error:
        raise RuntimeError(
            "Executing adapter merge requires transformers and peft to be installed."
        ) from error

    merged_dir.mkdir(parents=True, exist_ok=True)

    load_kwargs: dict[str, Any] = {
        "trust_remote_code": True,
    }
    if torch.cuda.is_available():
        load_kwargs["device_map"] = "auto"
        load_kwargs["low_cpu_mem_usage"] = True
        load_kwargs["torch_dtype"] = "auto"
    else:
        # Avoid meta/offload placement on CPU; PEFT adapter loading breaks when
        # the base model is partially materialized as meta tensors.
        load_kwargs["low_cpu_mem_usage"] = False
        load_kwargs["device_map"] = None

    base_model_instance = AutoModelForCausalLM.from_pretrained(
        base_model,
        **load_kwargs,
    )
    adapter_model = PeftModel.from_pretrained(
        base_model_instance,
        str(adapter_dir),
        is_trainable=False,
    )
    merged_model = adapter_model.merge_and_unload()
    merged_model.save_pretrained(
        str(merged_dir),
        safe_serialization=True,
        max_shard_size="5GB",
    )

    tokenizer_source = adapter_dir if (adapter_dir / "tokenizer_config.json").exists() else base_model
    tokenizer = AutoTokenizer.from_pretrained(
        str(tokenizer_source),
        trust_remote_code=True,
    )
    tokenizer.save_pretrained(str(merged_dir))


def _run_subprocess(argv: list[str], cwd: Path | None = None) -> None:
    subprocess.run(argv, cwd=str(cwd) if cwd else None, check=True)


def build_export_plan(
    *,
    checkpoint_dir: Path | None,
    run_dir: Path | None,
    output_dir: Path,
    quantizations: list[str],
    converter_script: Path,
    quantize_binary: Path | None,
    base_model_override: str | None,
    local_colab_root: Path | None,
    python_exe: str,
    merged_hf_dir: Path | None,
    preferred_android_quantization: str | None,
    promotion_gate_candidate: bool,
) -> dict[str, Any]:
    run_manifest = _load_run_manifest(run_dir) if run_dir else {}
    artifact_manifest = _load_artifact_manifest(run_dir) if run_dir else {}

    run_name = (
        run_manifest.get("run_name")
        or artifact_manifest.get("run_name")
        or (run_dir.name if run_dir else None)
        or timestamp_run_name("export", "gguf")
    )
    manifest_base_model = run_manifest.get("base_model")

    checkpoint_requested = str(checkpoint_dir) if checkpoint_dir else artifact_manifest.get("checkpoint_dir")
    resolved_checkpoint_dir = _map_colab_checkpoint_path(checkpoint_requested, local_colab_root) if checkpoint_requested else None
    selected_checkpoint_dir = _select_checkpoint_candidate(resolved_checkpoint_dir)
    checkpoint_layout = _detect_checkpoint_layout(selected_checkpoint_dir)
    adapter_config = _load_adapter_config(selected_checkpoint_dir) if checkpoint_layout == "adapter" else {}
    adapter_base_model = adapter_config.get("base_model_name_or_path")
    base_model = base_model_override or manifest_base_model or adapter_base_model

    output_dir.mkdir(parents=True, exist_ok=True)
    merged_hf_dir = merged_hf_dir or (output_dir / "merged_hf")
    f16_output = output_dir / f"{run_name}-f16.gguf"

    requested_quantizations = [_normalize_quantization_name(value) for value in quantizations]
    quantized_outputs: list[dict[str, Any]] = []
    for quantization in requested_quantizations:
        quantized_outputs.append(
            {
                "quantization": quantization,
                "gguf_path": str(output_dir / f"{run_name}-{quantization}.gguf"),
            }
        )

    preferred_quantization = (
        _normalize_quantization_name(preferred_android_quantization)
        if preferred_android_quantization
        else (requested_quantizations[0] if requested_quantizations else "F16")
    )
    android_manifest_path = output_dir / "benchmark_model_manifest.json"
    android_model_path = (
        output_dir / f"{run_name}-{preferred_quantization}.gguf"
        if preferred_quantization != "F16"
        else f16_output
    )
    android_manifest_payload = {
        "runName": run_name,
        "baseModel": base_model,
        "quantization": preferred_quantization,
        "promotionGateCandidate": promotion_gate_candidate,
    }

    warnings: list[str] = []
    if checkpoint_requested and resolved_checkpoint_dir is None:
        warnings.append(
            "checkpoint_dir points to a Colab Drive path. Pass --local-colab-root to map it to a local synced directory."
        )
    if checkpoint_requested is None:
        warnings.append("No checkpoint_dir was provided and artifact_manifest.json did not declare one.")
    if checkpoint_layout == "missing":
        warnings.append("Resolved checkpoint directory does not exist locally.")
    elif checkpoint_layout == "unknown":
        warnings.append("Checkpoint directory exists but does not look like a PEFT adapter dir or full HF model dir.")
    if checkpoint_layout == "adapter" and not base_model:
        warnings.append("Adapter export needs a base model. Pass --base-model or ensure manifest.json contains base_model.")
    if manifest_base_model and adapter_base_model and manifest_base_model != adapter_base_model:
        warnings.append(
            "manifest.json base_model differs from adapter_config.json base_model_name_or_path. "
            "The exporter will use manifest.json unless --base-model overrides it."
        )
    if quantized_outputs and quantize_binary is None:
        warnings.append(
            "No llama-quantize binary was found locally. The exporter can still plan F16 conversion, but K-quant outputs will remain planned only."
        )

    convert_command = [
        python_exe,
        str(converter_script),
        str(merged_hf_dir if checkpoint_layout == "adapter" else selected_checkpoint_dir or ""),
        "--outfile",
        str(f16_output),
        "--outtype",
        "f16",
    ]
    quantize_commands = []
    for item in quantized_outputs:
        quantization = item["quantization"]
        quantized_output = item["gguf_path"]
        quantize_commands.append(
            {
                "quantization": quantization,
                "argv": (
                    [str(quantize_binary), str(f16_output), quantized_output, quantization]
                    if quantize_binary is not None
                    else []
                ),
            }
        )

    plan = {
        "run_name": run_name,
        "run_dir": _path_to_str(run_dir),
        "base_model": base_model,
        "manifest_base_model": manifest_base_model,
        "adapter_base_model": adapter_base_model,
        "checkpoint_dir_requested": checkpoint_requested,
        "checkpoint_dir_resolved": _path_to_str(resolved_checkpoint_dir),
        "checkpoint_dir_selected": _path_to_str(selected_checkpoint_dir),
        "checkpoint_layout": checkpoint_layout,
        "local_colab_root": _path_to_str(local_colab_root),
        "converter_script": str(converter_script),
        "quantize_binary": _path_to_str(quantize_binary),
        "python_exe": python_exe,
        "output_dir": str(output_dir),
        "merged_hf_dir": str(merged_hf_dir),
        "f16_output": str(f16_output),
        "quantized_outputs": quantized_outputs,
        "android_manifest_path": str(android_manifest_path),
        "android_manifest_payload": android_manifest_payload,
        "android_model_target_path": str(android_model_path),
        "promotion_gate_candidate": promotion_gate_candidate,
        "warnings": warnings,
        "commands": {
            "convert_to_f16": convert_command,
            "quantize": quantize_commands,
        },
        "execution": {
            "needs_merge": checkpoint_layout == "adapter",
            "can_execute_now": checkpoint_layout in {"adapter", "full_hf_model"} and (
                checkpoint_layout != "adapter" or bool(base_model)
            ),
        },
    }
    return plan


def write_export_artifacts(plan: dict[str, Any], output_dir: Path) -> tuple[Path, Path]:
    manifest_path = output_dir / "export_manifest.json"
    commands_path = output_dir / "export_commands.ps1"

    write_json(manifest_path, plan)

    lines = [
        f"# GGUF export plan for {plan['run_name']}",
        "",
        f"# checkpoint_layout: {plan['checkpoint_layout']}",
    ]
    for warning in plan.get("warnings", []):
        lines.append(f"# WARNING: {warning}")
    lines.append("")

    convert_command = plan["commands"]["convert_to_f16"]
    lines.append("# Convert merged/full HF checkpoint to F16 GGUF")
    lines.append(_format_powershell_command(convert_command))
    lines.append("")

    quantize_commands = plan["commands"]["quantize"]
    if quantize_commands:
        lines.append("# Quantize the F16 GGUF output")
        for item in quantize_commands:
            argv = item["argv"]
            if argv:
                lines.append(_format_powershell_command(argv))
            else:
                lines.append(f"# Missing llama-quantize binary for {item['quantization']}")
        lines.append("")

    lines.append("# Android manifest payload")
    lines.append(
        "$androidManifest = @'\n"
        + json.dumps(plan["android_manifest_payload"], ensure_ascii=False, indent=2)
        + "\n'@"
    )
    lines.append(f"$androidManifest | Set-Content -Encoding utf8 {_ps_quote(plan['android_manifest_path'])}")
    lines.append("")

    commands_path.write_text("\n".join(lines), encoding="utf-8")
    return manifest_path, commands_path


def execute_export(plan: dict[str, Any], overwrite: bool) -> dict[str, Any]:
    output_dir = Path(plan["output_dir"])
    output_dir.mkdir(parents=True, exist_ok=True)

    checkpoint_layout = plan["checkpoint_layout"]
    if checkpoint_layout not in {"adapter", "full_hf_model"}:
        raise FileNotFoundError(
            "Cannot execute GGUF export because no local checkpoint directory was resolved."
        )

    source_model_dir = Path(plan["checkpoint_dir_selected"])
    merged_hf_dir = Path(plan["merged_hf_dir"])
    f16_output = Path(plan["f16_output"])
    converter_script = Path(plan["converter_script"])
    python_exe = plan["python_exe"]

    if checkpoint_layout == "adapter":
        base_model = plan.get("base_model")
        if not base_model:
            raise ValueError("Adapter export needs a base_model.")
        _merge_adapter_checkpoint(
            adapter_dir=source_model_dir,
            merged_dir=merged_hf_dir,
            base_model=base_model,
            overwrite=overwrite,
        )
        source_model_dir = merged_hf_dir

    if overwrite or not f16_output.exists():
        convert_command = plan["commands"]["convert_to_f16"]
        convert_command[2] = str(source_model_dir)
        _run_subprocess(convert_command, cwd=converter_script.parent)

    completed_outputs = [str(f16_output)]

    quantize_binary = plan.get("quantize_binary")
    if plan["quantized_outputs"] and not quantize_binary:
        raise FileNotFoundError("Requested quantized outputs but no llama-quantize binary was found.")

    for item in plan["commands"]["quantize"]:
        argv = item["argv"]
        if not argv:
            continue
        output_path = Path(argv[2])
        if overwrite or not output_path.exists():
            _run_subprocess(argv)
        completed_outputs.append(str(output_path))

    android_manifest_path = Path(plan["android_manifest_path"])
    write_json(android_manifest_path, plan["android_manifest_payload"])
    completed_outputs.append(str(android_manifest_path))

    plan["execution"]["executed"] = True
    plan["execution"]["completed_outputs"] = completed_outputs
    return plan


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Plan or execute GGUF export for a local HF checkpoint or a Colab-saved adapter run."
    )
    parser.add_argument("--checkpoint-dir", type=Path, default=None)
    parser.add_argument("--run-dir", type=Path, default=None)
    parser.add_argument("--base-model", type=str, default=None)
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--quantizations", nargs="*", default=DEFAULT_QUANTIZATIONS)
    parser.add_argument("--converter-script", type=Path, default=None)
    parser.add_argument("--quantize-binary", type=Path, default=None)
    parser.add_argument("--python-exe", type=str, default=sys.executable)
    parser.add_argument("--local-colab-root", type=Path, default=None)
    parser.add_argument("--merged-hf-dir", type=Path, default=None)
    parser.add_argument("--preferred-android-quantization", type=str, default=None)
    parser.add_argument("--promotion-gate-candidate", action="store_true")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.run_dir is None and args.checkpoint_dir is None:
        raise SystemExit("Provide either --run-dir or --checkpoint-dir.")

    run_name_hint = args.run_dir.name if args.run_dir else "gguf_export"
    output_dir = args.output_dir or (
        REPO_ROOT / "exports" / "gguf" / f"{timestamp_run_name(run_name_hint, 'plan')}"
    )

    converter_script = _discover_converter_script(args.converter_script)
    quantize_binary = _discover_quantize_binary(args.quantize_binary)

    plan = build_export_plan(
        checkpoint_dir=args.checkpoint_dir,
        run_dir=args.run_dir,
        output_dir=output_dir,
        quantizations=args.quantizations,
        converter_script=converter_script,
        quantize_binary=quantize_binary,
        base_model_override=args.base_model,
        local_colab_root=args.local_colab_root,
        python_exe=args.python_exe,
        merged_hf_dir=args.merged_hf_dir,
        preferred_android_quantization=args.preferred_android_quantization,
        promotion_gate_candidate=args.promotion_gate_candidate,
    )

    if args.execute:
        plan = execute_export(plan, overwrite=args.overwrite)

    manifest_path, commands_path = write_export_artifacts(plan, output_dir)
    print(f"Wrote GGUF export manifest to {manifest_path}")
    print(f"Wrote GGUF export commands to {commands_path}")


if __name__ == "__main__":
    main()
