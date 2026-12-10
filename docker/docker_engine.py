"""محرك Docker Sandbox المقوّى لأداة SecureRun مع دعم SELinux على RHEL 10."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import uuid

from securerun.base import SandboxEngine
from securerun.config import ExecutionConfig, ExecutionResult, ExecutionStatus

DEFAULT_IMAGE = "securerun-python:latest"


class DockerSandboxEngine(SandboxEngine):
    name = "docker"

    def __init__(self, image: str = DEFAULT_IMAGE):
        self.image = image

    def validate_environment(self) -> None:
        if not shutil.which("docker"):
            raise RuntimeError("أداة 'docker' غير مثبتة على النظام.")

        check = subprocess.run(
            ["docker", "info"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            timeout=5,
        )
        if check.returncode != 0:
            raise RuntimeError(
                f"خدمة Docker لا تعمل أو لا تملك صلاحية الوصول لها: {check.stderr.strip()}"
            )

        img_check = subprocess.run(
            ["docker", "image", "inspect", self.image],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
        )
        if img_check.returncode != 0:
            raise RuntimeError(
                f"الصورة '{self.image}' غير موجودة. ابنِها أولاً عبر: "
                f"docker build -t {self.image} -f docker/Dockerfile docker/"
            )

    def _inspect_oom_killed(self, container_name: str) -> bool:
        try:
            out = subprocess.check_output(
                ["docker", "inspect", "--format", "{{json .State}}", container_name],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=3,
            )
            state = json.loads(out.strip())
            return bool(state.get("OOMKilled", False))
        except Exception:
            return False

    def _force_remove_container(self, container_name: str) -> bool:
        subprocess.run(
            ["docker", "rm", "-f", container_name],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
        )
        verify = subprocess.run(
            ["docker", "ps", "-a", "--filter", f"name=^{container_name}$", "-q"],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=3,
        )
        return verify.stdout.strip() == ""

    def execute(self, config: ExecutionConfig) -> ExecutionResult:
        run_id = uuid.uuid4().hex[:10]
        container_name = f"securerun_{run_id}"
        work_dir = Path(tempfile.mkdtemp(prefix=f"securerun_docker_{run_id}_"))

        notes = [
            f"Image: {self.image} (Hardened non-root Python 3.12)",
            f"Network: --network {config.network_mode}",
            "Filesystem: --read-only + 16MB noexec /tmp + :ro,Z (SELinux Enforcing compatible)",
            f"Resources: --memory={config.memory_limit} (no swap), --cpus={config.cpu_limit}, --pids-limit={config.pids_limit}",
            "Privileges: --user 65534:65534 + --cap-drop=ALL + no-new-privileges:true",
        ]

        status = ExecutionStatus.RUNTIME_ERROR
        exit_code = -1
        stdout = ""
        stderr = ""
        start = time.monotonic()

        try:
            # نسخ السكربت لمجلد مؤقت معزول بصلاحية قراءة فقط لحماية ملفات المضيف من إعادة تسمية SELinux
            os.chmod(work_dir, 0o755)
            dest_script = work_dir / "script.py"
            shutil.copyfile(config.script_path, dest_script)
            os.chmod(dest_script, 0o444)

            cmd = [
                "docker", "run",
                "--name", container_name,
                "--network", config.network_mode,
                "--read-only",
                "--tmpfs", "/tmp:rw,noexec,nosuid,size=16m",
                "--cap-drop=ALL",
                "--security-opt", "no-new-privileges:true",
                "--user", "65534:65534",
                "--memory", config.memory_limit,
                "--memory-swap", config.memory_limit,
                "--cpus", str(config.cpu_limit),
                "--pids-limit", str(config.pids_limit),
                "-v", f"{work_dir}:/workspace:ro,Z",
                "-w", "/workspace",
                self.image,
                "/workspace/script.py",
            ]

            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )

            try:
                stdout, stderr = proc.communicate(timeout=config.timeout_seconds)
                exit_code = proc.returncode
                if self._inspect_oom_killed(container_name) or exit_code == 137:
                    status = ExecutionStatus.OOM_KILLED
                    notes.append("Docker OOM Killer أنهى الحاوية لتجاوزها حد الذاكرة.")
                elif exit_code in (-31, 159):
                    status = ExecutionStatus.BLOCKED
                    notes.append("تم إيقاف العملية عبر Seccomp (SIGSYS) لمحاولة استدعاء نظام محظور.")
                elif exit_code == 0:
                    status = ExecutionStatus.SUCCESS
                else:
                    status = ExecutionStatus.RUNTIME_ERROR
            except subprocess.TimeoutExpired:
                subprocess.run(
                    ["docker", "kill", container_name],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5,
                )
                proc.kill()
                stdout, stderr = proc.communicate()
                exit_code = -9
                status = ExecutionStatus.TIMEOUT
                notes.append(f"تم إيقاف الحاوية قسرياً لتجاوز المدة القصوى ({config.timeout_seconds}s).")

        finally:
            duration = time.monotonic() - start
            container_cleaned = self._force_remove_container(container_name)
            shutil.rmtree(work_dir, ignore_errors=True)
            fs_cleaned = not work_dir.exists()
            cleaned_up = container_cleaned and fs_cleaned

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
