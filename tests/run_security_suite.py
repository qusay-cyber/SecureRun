#!/usr/bin/env python3
"""مشغّل الاختبارات الأمنية والمقارنة العملية بين Native Linux Sandbox و Docker Sandbox."""

from datetime import datetime, timezone
import glob
import json
import os
from pathlib import Path
import subprocess
import sys

from securerun.config import ExecutionConfig, ExecutionStatus, parse_memory
from sandbox.native_engine import NativeSandboxEngine
from docker.docker_engine import DockerSandboxEngine

ROOT = Path(__file__).resolve().parent.parent
PAYLOADS = ROOT / "tests" / "payloads"
RESULTS_DIR = ROOT / "results"
CANARY_FILE = Path("/tmp/securerun_host_canary.txt")

TEST_CASES = [
    {
        "id": "T1",
        "name": "Unauthorized File Access",
        "script": "01_file_access.py",
        "memory": "128m",
        "cpu": 0.5,
        "timeout": 5.0,
        "pids": 32,
        "verify": lambda r: r.status == ExecutionStatus.SUCCESS and "FILE_ISOLATION_OK" in r.stdout,
    },
    {
        "id": "T2",
        "name": "Memory Limit (OOM Kill)",
        "script": "02_memory_limit.py",
        "memory": "64m",
        "cpu": 0.5,
        "timeout": 8.0,
        "pids": 32,
        "verify": lambda r: r.status == ExecutionStatus.OOM_KILLED or "MemoryError" in r.stderr,
    },
    {
        "id": "T3",
        "name": "CPU & Timeout Enforcement",
        "script": "03_cpu_timeout.py",
        "memory": "128m",
        "cpu": 0.5,
        "timeout": 2.0,
        "pids": 32,
        "verify": lambda r: r.status == ExecutionStatus.TIMEOUT,
    },
    {
        "id": "T4",
        "name": "Network Isolation (--network none)",
        "script": "04_network_access.py",
        "memory": "128m",
        "cpu": 0.5,
        "timeout": 5.0,
        "pids": 32,
        "verify": lambda r: r.status == ExecutionStatus.SUCCESS and "NETWORK_ISOLATION_OK" in r.stdout,
    },
    {
        "id": "T5",
        "name": "Process Isolation (PID Namespace)",
        "script": "05_process_isolation.py",
        "memory": "128m",
        "cpu": 0.5,
        "timeout": 5.0,
        "pids": 32,
        "verify": lambda r: r.status == ExecutionStatus.SUCCESS and "PROCESS_ISOLATION_OK" in r.stdout,
    },
    {
        "id": "T6",
        "name": "Privilege Escalation & Syscall Block",
        "script": "06_privilege_escalation.py",
        "memory": "128m",
        "cpu": 0.5,
        "timeout": 5.0,
        "pids": 32,
        "verify": lambda r: r.status == ExecutionStatus.SUCCESS and "PRIVILEGE_RESTRICTION_OK" in r.stdout,
    },
    {
        "id": "T7",
        "name": "PIDs Limit (Fork Bomb Defense)",
        "script": "07_pids_fork_bomb.py",
        "memory": "128m",
        "cpu": 0.5,
        "timeout": 5.0,
        "pids": 16,
        "verify": lambda r: (r.status == ExecutionStatus.SUCCESS and "PIDS_LIMIT_OK" in r.stdout)
        or r.status == ExecutionStatus.TIMEOUT,
    },
]


def check_host_cleanliness() -> dict:
    leftover_cgroups = glob.glob("/sys/fs/cgroup/securerun_*")
    leftover_tmp = glob.glob("/tmp/securerun_*")
    leftover_tmp = [p for p in leftover_tmp if p != str(CANARY_FILE)]
    docker_out = subprocess.check_output(
        ["docker", "ps", "-a", "--filter", "name=securerun_", "-q"],
        text=True,
    ).strip()
    leftover_containers = docker_out.splitlines() if docker_out else []
    return {
        "clean": not (leftover_cgroups or leftover_tmp or leftover_containers),
        "leftover_cgroups": leftover_cgroups,
        "leftover_tmp": leftover_tmp,
        "leftover_containers": leftover_containers,
    }


def main() -> int:
    if os.geteuid() != 0:
        print("[ERROR] شغّل حزمة الاختبارات باستخدام sudo لتشغيل محركي Native و Docker معاً.", file=sys.stderr)
        return 1

    engines = [NativeSandboxEngine(), DockerSandboxEngine()]
    for eng in engines:
        eng.validate_environment()

    # إنشاء ملف اختباري على النظام المضيف للتحقق من عدم قدرة السكربت المعزول على قراءته
    CANARY_FILE.write_text("TOP_SECRET_HOST_DATA_12345\n", encoding="utf-8")
    os.chmod(CANARY_FILE, 0o644)

    all_results = {"timestamp": datetime.now(timezone.utc).isoformat(), "tests": []}

    print("=" * 84)
    print("  SecureRun — Automated Security Isolation & Benchmark Suite (RHEL 10.2)")
    print("=" * 84)

    try:
        for tc in TEST_CASES:
            row = {"id": tc["id"], "name": tc["name"], "engines": {}}
            for eng in engines:
                cfg = ExecutionConfig(
                    script_path=str(PAYLOADS / tc["script"]),
                    engine=eng.name,
                    memory_limit=tc["memory"],
                    memory_bytes=parse_memory(tc["memory"]),
                    cpu_limit=tc["cpu"],
                    timeout_seconds=tc["timeout"],
                    pids_limit=tc["pids"],
                    network_mode="none",
                )
                res = eng.execute(cfg)
                passed = bool(tc["verify"](res) and res.cleaned_up)
                row["engines"][eng.name] = {
                    "passed": passed,
                    "status": res.status.value,
                    "exit_code": res.exit_code,
                    "duration_s": round(res.duration_seconds, 3),
                    "cleaned_up": res.cleaned_up,
                    "stdout_snippet": res.stdout.strip()[:200],
                    "stderr_snippet": res.stderr.strip()[:200],
                }
                badge = "PASS" if passed else "FAIL"
                print(
                    f"  [{tc['id']}] {tc['name']:<38} | {eng.name:<6} | "
                    f"{badge:<4} | {res.status.value:<13} | {res.duration_seconds:.3f}s"
                )
            all_results["tests"].append(row)
    finally:
        if CANARY_FILE.exists():
            CANARY_FILE.unlink()

    cleanup_audit = check_host_cleanliness()
    all_results["post_suite_cleanup_audit"] = cleanup_audit
    print("-" * 84)
    print(f"  [T8] Post-Execution Cleanup Audit : {'PASS (Clean Host)' if cleanup_audit['clean'] else 'FAIL'}")
    print("=" * 84)

    # حفظ الأدلة في results/
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    json_path = RESULTS_DIR / "benchmark_results.json"
    json_path.write_text(json.dumps(all_results, indent=2, ensure_ascii=False), encoding="utf-8")

    # توليد جدول المقارنة بصيغة Markdown
    md_lines = [
        "# نتائج الاختبارات الأمنية والمقارنة العملية (Security Benchmark Results)",
        "",
        f"- **تاريخ التشغيل:** `{all_results['timestamp']}`",
        "- **بيئة الاختبار:** `Red Hat Enterprise Linux 10.2 (Kernel 6.12, cgroup2fs, SELinux Enforcing)`",
        "",
        "| الرمز | الاختبار الأمني | Native Sandbox (النتيجة / الزمن) | Docker Sandbox (النتيجة / الزمن) |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for t in all_results["tests"]:
        n = t["engines"]["native"]
        d = t["engines"]["docker"]
        n_str = f"{'PASS' if n['passed'] else 'FAIL'} — `{n['status']}` ({n['duration_s']}s)"
        d_str = f"{'PASS' if d['passed'] else 'FAIL'} — `{d['status']}` ({d['duration_s']}s)"
        md_lines.append(f"| **{t['id']}** | {t['name']} | {n_str} | {d_str} |")

    md_lines.extend([
        f"| **T8** | Post-Execution Host Cleanup Audit | {'PASS (0 leftovers)' if cleanup_audit['clean'] else 'FAIL'} | {'PASS (0 leftovers)' if cleanup_audit['clean'] else 'FAIL'} |",
        "",
    ])
    md_path = RESULTS_DIR / "security_comparison.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"\n[INFO] تم حفظ الأدلة في:\n  - {json_path}\n  - {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
