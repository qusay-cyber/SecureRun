"""واجهة سطر الأوامر (CLI) لأداة SecureRun."""

import argparse
from pathlib import Path
import platform
import shutil
import subprocess
import sys

from . import __version__
from .config import ExecutionConfig, parse_memory, parse_timeout
from .reporter import print_report, save_report_json


def _cmd_output(cmd: list[str]) -> str:
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True, timeout=3)
        return out.strip()
    except Exception:
        return "unavailable"


def handle_info() -> int:
    print("=" * 60)
    print(f"  SecureRun v{__version__} — Host Environment Diagnostics")
    print("=" * 60)
    print(f"  OS Kernel      : {platform.release()}")
    print(f"  Python         : {platform.python_version()}")
    print(f"  Cgroups FS     : {_cmd_output(['stat', '-fc', '%T', '/sys/fs/cgroup'])}")
    print(f"  SELinux Mode   : {_cmd_output(['getenforce'])}")
    print(f"  unshare Path   : {shutil.which('unshare') or 'NOT FOUND'}")
    print(f"  chroot Path    : {shutil.which('chroot') or 'NOT FOUND'}")
    print(f"  Docker Version : {_cmd_output(['docker', '--version'])}")
    print("=" * 60)
    return 0


def get_engine(engine_name: str):
    if engine_name == "native":
        try:
            from sandbox.native_engine import NativeSandboxEngine
            return NativeSandboxEngine()
        except ImportError:
            raise RuntimeError("محرك Native Sandbox قيد التطوير (المرحلة القادمة).")
    if engine_name == "docker":
        try:
            from docker.docker_engine import DockerSandboxEngine
            return DockerSandboxEngine()
        except ImportError:
            raise RuntimeError("محرك Docker Sandbox قيد التطوير (المرحلة القادمة).")
    raise ValueError(f"محرك غير معروف: {engine_name}")


def handle_run(args: argparse.Namespace) -> int:
    raw_script = Path(args.script)
    if raw_script.is_symlink():
        print(f"[ERROR] مرفوض أمنياً: لا يُسمح بتمرير روابط رمزية (Symlinks): {raw_script}", file=sys.stderr)
        return 2
    script = raw_script.resolve()
    if not script.is_file() or script.suffix != ".py":
        print(f"[ERROR] الملف غير موجود أو ليس ملف Python صالحاً (.py): {script}", file=sys.stderr)
        return 2

    try:
        memory_bytes = parse_memory(args.memory)
        timeout_seconds = parse_timeout(args.timeout)
        if args.cpu <= 0:
            raise ValueError("يجب أن تكون حصة المعالج (--cpu) أكبر من صفر.")
        if args.pids < 1:
            raise ValueError("يجب أن يكون الحد الأقصى للعمليات (--pids) 1 على الأقل.")
    except ValueError as exc:
        print(f"[ERROR] خطأ في المعاملات: {exc}", file=sys.stderr)
        return 2

    config = ExecutionConfig(
        script_path=str(script),
        engine=args.engine,
        memory_limit=args.memory,
        memory_bytes=memory_bytes,
        cpu_limit=args.cpu,
        timeout_seconds=timeout_seconds,
        pids_limit=args.pids,
        network_mode=args.network,
        report_path=args.report,
    )

    try:
        engine = get_engine(config.engine)
        engine.validate_environment()
        result = engine.execute(config)
    except Exception as exc:
        print(f"[ERROR] تعذر تنفيذ المحرك ({config.engine}): {exc}", file=sys.stderr)
        return 1

    print_report(result)
    if config.report_path:
        saved = save_report_json(result, config.report_path)
        print(f"[INFO] تم حفظ التقرير الأمني في: {saved}")
    return 0 if result.exit_code == 0 else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="securerun",
        description="SecureRun — Linux Secure Execution Engine (Native Sandbox & Docker)",
    )
    parser.add_argument("--version", action="version", version=f"securerun {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("info", help="فحص جاهزية بيئة Linux وميزات العزل الأمني")

    run_parser = subparsers.add_parser("run", help="تنفيذ ملف Python داخل بيئة معزولة أمنياً")
    run_parser.add_argument("script", help="مسار ملف Python المراد تنفيذه")
    run_parser.add_argument(
        "--engine", choices=["native", "docker"], default="docker",
        help="محرك العزل المستخدم (افتراضياً: docker)",
    )
    run_parser.add_argument("--memory", default="128m", help="الحد الأقصى للذاكرة (مثل 128m)")
    run_parser.add_argument("--cpu", type=float, default=0.5, help="حصة المعالج (مثل 0.5)")
    run_parser.add_argument("--timeout", default="5s", help="المدة القصوى للتنفيذ (مثل 5s)")
    run_parser.add_argument("--pids", type=int, default=32, help="الحد الأقصى للعمليات (افتراضياً: 32)")
    run_parser.add_argument(
        "--network", choices=["none", "host"], default="none",
        help="سياسة الشبكة (افتراضياً: none)",
    )
    run_parser.add_argument("--report", default=None, help="مسار حفظ تقرير JSON اختيارياً")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "info":
        return handle_info()
    if args.command == "run":
        return handle_run(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
