from abc import ABC, abstractmethod
from typing import Any, Dict, List


class BaseDiagnosticAdapter(ABC):
    """Lớp trừu tượng chuẩn hóa giao tiếp giữa AutoDiag với Simulator, ELM327 hoặc HIL ESP32."""

    mode_name: str = "BASE"

    @abstractmethod
    async def connect(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    async def disconnect(self) -> None:
        raise NotImplementedError

    @abstractmethod
    async def read_dtcs(self) -> List[str]:
        """Đọc danh sách mã lỗi DTC đang lưu trong ECU."""
        raise NotImplementedError

    @abstractmethod
    async def clear_dtcs(self) -> bool:
        """Xóa mã lỗi DTC và tắt đèn MIL (Check Engine)."""
        raise NotImplementedError

    @abstractmethod
    async def read_freeze_frame(self) -> Dict[str, Any]:
        """Trích xuất khung dữ liệu đóng băng tại thời điểm phát sinh lỗi."""
        raise NotImplementedError

    @abstractmethod
    async def read_live_telemetry(self) -> Dict[str, Any]:
        """Đọc gói thông số cảm biến thời gian thực."""
        raise NotImplementedError

    @abstractmethod
    async def execute_actuator(self, actuator_name: str, command: str) -> Dict[str, Any]:
        """Gửi lệnh điều khiển cơ cấu chấp hành xuống ECU."""
        raise NotImplementedError