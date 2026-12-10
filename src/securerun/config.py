"""نماذج الإعدادات والنتائج ومحلل قيود الموارد لأداة SecureRun."""

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
import re
from typing import Optional


class ExecutionStatus(str, Enum):
    SUCCESS = "SUCCESS"
    TIMEOUT = "TIMEOUT"
    OOM_KILLED = "OOM_KILLED"
    RUNTIME_ERROR = "RUNTIME_ERROR"
    BLOCKED = "BLOCKED"


def parse_memory(mem_str: str) -> int:
    """تحويل قيمة الذاكرة مثل 128m أو 1g أو 512k إلى بايت."""
    match = re.fullmatch(r"\s*(\d+)\s*([kmgKMG]?)[bB]?\s*", mem_str)
    if not match:
        raise ValueError(f"صيغة ذاكرة غير صالحة: '{mem_str}' (مثال صحيح: 128m أو 512k)")
    value = int(match.group(1))
    unit = match.group(2).lower()
    multipliers = {"": 1, "k": 1024, "m": 1024**2, "g": 1024**3}
    result = value * multipliers[unit]
    if result < 4 * 1024 * 1024:
        raise ValueError("الحد الأدنى المسموح للذاكرة هو 4m لتشغيل مفسر Python.")
    return result


def parse_timeout(timeout_str: str) -> float:
    """تحويل مدة التنفيذ مثل 5s أو 500ms أو 1m إلى ثوانٍ."""
    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(ms|s|m)?\s*", timeout_str.lower())
    if not match:
        raise ValueError(f"صيغة وقت غير صالحة: '{timeout_str}' (مثال صحيح: 5s أو 500ms)")
    value = float(match.group(1))
    unit = match.group(2) or "s"
    if unit == "ms":
        seconds = value / 1000.0
    elif unit == "m":
        seconds = value * 60.0
    else:
        seconds = value
    if seconds <= 0:
        raise ValueError("يجب أن تكون مدة التنفيذ أكبر من صفر.")
    return seconds


@dataclass
class ExecutionConfig:
    script_path: str
    engine: str = "docker"
    memory_limit: str = "128m"
    memory_bytes: int = 128 * 1024 * 1024
    cpu_limit: float = 0.5
    timeout_seconds: float = 5.0
    pids_limit: int = 32
    network_mode: str = "none"
    report_path: Optional[str] = None

    def to_policy_dict(self) -> dict:
        return {
            "engine": self.engine,
            "memory_limit": self.memory_limit,
            "memory_bytes": self.memory_bytes,
            "cpu_limit": self.cpu_limit,
            "timeout_seconds": self.timeout_seconds,
            "pids_limit": self.pids_limit,
            "network_mode": self.network_mode,
            "non_root_enforced": True,
        }


@dataclass
class ExecutionResult:
    script_path: str
    engine: str
    status: ExecutionStatus
    exit_code: int
    duration_seconds: float
    stdout: str
    stderr: str
    policy: dict
    security_notes: list[str] = field(default_factory=list)
    cleaned_up: bool = True
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        data = asdict(self)
        data["status"] = self.status.value
        return data
