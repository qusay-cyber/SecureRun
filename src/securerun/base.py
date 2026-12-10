"""الواجهة المجردة (Abstract Base Class) لمحركات العزل في SecureRun."""

from abc import ABC, abstractmethod
from .config import ExecutionConfig, ExecutionResult


class SandboxEngine(ABC):
    name: str = "base"

    @abstractmethod
    def validate_environment(self) -> None:
        """التحقق من توفر متطلبات المحرك على النظام قبل التنفيذ."""
        raise NotImplementedError

    @abstractmethod
    def execute(self, config: ExecutionConfig) -> ExecutionResult:
        """تنفيذ السكربت داخل البيئة المعزولة وإرجاع تقرير التنفيذ."""
        raise NotImplementedError
