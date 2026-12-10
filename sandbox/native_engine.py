"""محرك Native Linux Sandbox الكامل لأداة SecureRun."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

from securerun.base import SandboxEngine
from securerun.config import ExecutionConfig, ExecutionResult, ExecutionStatus
from .cgroups import CgroupV2Manager


class NativeSandboxEngine(SandboxEngine):
    name = "native"

    def validate_environment(self) -> None:
        if os.geteuid() != 0:
            raise PermissionError(
                "محرك Native Sandbox يتطلب صلاحيات إدارية (شغّل الأمر باستخدام sudo) لإنشاء Namespaces و Cgroups v2."
            )
        if not shutil.which("unshare"):
            raise RuntimeError("أداة 'unshare' غير متوفرة على النظام.")
        if not Path("/sys/fs/cgroup/cgroup.controllers").exists():
            raise RuntimeError("نظام Cgroups v2 غير مفعل في /sys/fs/cgroup.")

    def execute(self, config: ExecutionConfig) -> ExecutionResult:
        run_id = uuid.uuid4().hex[:10]
        work_dir = Path(tempfile.mkdtemp(prefix=f"securerun_{run_id}_"))
        rootfs = work_dir / "rootfs"
        workspace = rootfs / "workspace"
        cgroup = CgroupV2Manager(run_id)
        runner_path = str(Path(__file__).resolve().parent / "runner.py")

        notes = [
            "Namespaces: PID, Mount, IPC, UTS" + (", Network (Isolated)" if config.network_mode == "none" else " (Host Network)"),
            "Filesystem: chroot + read-only /usr + 16MB noexec /tmp",
            f"Cgroups v2: memory={config.memory_limit}, cpu={config.cpu_limit}, pids={config.pids_limit}",
            "Privileges: Dropped to nobody (65534:65534) + PR_SET_NO_NEW_PRIVS + Seccomp BPF",
        ]

        status = ExecutionStatus.RUNTIME_ERROR
        exit_code = -1
        stdout = ""
        stderr = ""
        start = time.monotonic()

        try:
            # تجهيز مجلد العمل بصلاحيات عبور آمنة ونسخ السكربت للقراءة فقط
            os.chmod(work_dir, 0o755)
            workspace.mkdir(parents=True, exist_ok=True)
            os.chmod(rootfs, 0o755)
            os.chmod(workspace, 0o755)

            dest_script = workspace / "script.py"
            shutil.copyfile(config.script_path, dest_script)
            os.chmod(dest_script, 0o444)

            # تهيئة Cgroups v2
            cgroup.setup(
                memory_bytes=config.memory_bytes,
                cpu_limit=config.cpu_limit,
                pids_limit=config.pids_limit,
            )

            # بناء أمر العزل عبر unshare
            cmd = ["unshare", "--pid", "--fork", "--mount", "--ipc", "--uts"]
            if config.network_mode == "none":
                cmd.append("--net")
            cmd.extend([sys.executable, runner_path, str(rootfs), "/workspace/script.py"])

            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                preexec_fn=lambda: cgroup.attach_pid(os.getpid()),
            )

            try:
                stdout, stderr = proc.communicate(timeout=config.timeout_seconds)
                exit_code = proc.returncode
                if cgroup.was_oom_killed():
                    status = ExecutionStatus.OOM_KILLED
                    notes.append("Cgroups v2 OOM Killer أنهى العملية لتجاوزها حد الذاكرة.")
                elif exit_code in (-31, 159):
                    status = ExecutionStatus.BLOCKED
                    notes.append("تم إيقاف العملية عبر Seccomp (SIGSYS) لمحاولة استدعاء نظام محظور.")
                elif exit_code == 0:
                    status = ExecutionStatus.SUCCESS
                else:
                    status = ExecutionStatus.RUNTIME_ERROR
            except subprocess.TimeoutExpired:
                cgroup.kill_all()
                proc.kill()
                stdout, stderr = proc.communicate()
                exit_code = -9
                status = ExecutionStatus.TIMEOUT
                notes.append(f"تم إيقاف التنفيذ قسرياً لتجاوز المدة القصوى ({config.timeout_seconds}s).")

        finally:
            duration = time.monotonic() - start
            cg_cleaned = cgroup.cleanup()
            shutil.rmtree(work_dir, ignore_errors=True)
            fs_cleaned = not work_dir.exists()
            cleaned_up = cg_cleaned and fs_cleaned

        return ExecutionResult(
            script_path=config.script_path,
            engine=self.name,
            status=status,
            exit_code=exit_code,
            duration_seconds=duration,
            stdout=stdout,
            stderr=stderr,
            policy=config.to_policy_dict(),
            security_notes=notes,
            cleaned_up=cleaned_up,
        )
