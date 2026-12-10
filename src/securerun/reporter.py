"""مولّد تقارير التنفيذ الأمنية (طباعة الطرفية + حفظ JSON)."""

import json
from pathlib import Path
from .config import ExecutionResult

MAX_OUTPUT_CHARS = 4096


def truncate_output(text: str, limit: int = MAX_OUTPUT_CHARS) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n... [تم قص المخرجات عند {limit} حرفاً حمايةً للذاكرة]"


def print_report(result: ExecutionResult) -> None:
    sep = "=" * 64
    print(f"\n{sep}")
    print("  SecureRun — Security Execution Report")
    print(sep)
    print(f"  Script        : {result.script_path}")
    print(f"  Engine        : {result.engine}")
    print(f"  Status        : {result.status.value}")
    print(f"  Exit Code     : {result.exit_code}")
    print(f"  Duration      : {result.duration_seconds:.3f}s")
    print(f"  Cleanup Done  : {'YES' if result.cleaned_up else 'NO'}")
    print("-" * 64)
    print("  Applied Security Policy:")
    for key, val in result.policy.items():
        print(f"    - {key}: {val}")
    if result.security_notes:
        print("-" * 64)
        print("  Security & Isolation Notes:")
        for note in result.security_notes:
            print(f"    * {note}")
    print("-" * 64)
    print("  STDOUT:")
    print(truncate_output(result.stdout) if result.stdout.strip() else "    <empty>")
    print("-" * 64)
    print("  STDERR:")
    print(truncate_output(result.stderr) if result.stderr.strip() else "    <empty>")
    print(f"{sep}\n")


def save_report_json(result: ExecutionResult, output_path: str) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = result.to_dict()
    payload["stdout"] = truncate_output(payload["stdout"])
    payload["stderr"] = truncate_output(payload["stderr"])
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return path
