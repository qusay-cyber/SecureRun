"""إدارة مجموعات التحكم Cgroups v2 لتقييد الذاكرة والمعالج وعدد العمليات."""

from pathlib import Path
import time


class CgroupV2Manager:
    ROOT = Path("/sys/fs/cgroup")

    def __init__(self, run_id: str):
        self.path = self.ROOT / f"securerun_{run_id}"
        self.created = False

    def setup(self, memory_bytes: int, cpu_limit: float, pids_limit: int) -> None:
        # تفعيل وحدات التحكم في الجذر إن لم تكن مفعلة
        subtree = self.ROOT / "cgroup.subtree_control"
        try:
            subtree.write_text("+memory +cpu +pids\n", encoding="utf-8")
        except OSError:
            pass

        self.path.mkdir(parents=True, exist_ok=True)
        self.created = True

        # 1. حد الذاكرة ومنع استخدام Swap لتجاوز الحد
        (self.path / "memory.max").write_text(f"{memory_bytes}\n", encoding="utf-8")
        swap_file = self.path / "memory.swap.max"
        if swap_file.exists():
            try:
                swap_file.write_text("0\n", encoding="utf-8")
            except OSError:
                pass

        # 2. حد المعالج (cpu.max بصيغة: quota period بالمايكروثانية)
        period_us = 100_000
        quota_us = max(1_000, int(cpu_limit * period_us))
        (self.path / "cpu.max").write_text(f"{quota_us} {period_us}\n", encoding="utf-8")

        # 3. الحد الأقصى لعدد العمليات والخيوط (حماية ضد Fork Bomb)
        (self.path / "pids.max").write_text(f"{pids_limit}\n", encoding="utf-8")

    def attach_pid(self, pid: int) -> None:
        (self.path / "cgroup.procs").write_text(f"{pid}\n", encoding="utf-8")

    def was_oom_killed(self) -> bool:
        events_file = self.path / "memory.events"
        if not events_file.exists():
            return False
        try:
            for line in events_file.read_text(encoding="utf-8").splitlines():
                key, _, val = line.partition(" ")
                if key in ("oom_kill", "oom_group_kill") and int(val.strip()) > 0:
                    return True
        except Exception:
            return False
        return False

    def kill_all(self) -> None:
        kill_file = self.path / "cgroup.kill"
        if kill_file.exists():
            try:
                kill_file.write_text("1\n", encoding="utf-8")
            except OSError:
                pass

    def cleanup(self) -> bool:
        if not self.created or not self.path.exists():
            return True
        self.kill_all()
        for _ in range(10):
            try:
                self.path.rmdir()
                return True
            except OSError:
                time.sleep(0.05)
        return not self.path.exists()
