import asyncio
import threading
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import serial
from app.adapters.base import BaseDiagnosticAdapter
from app.core.config import settings


class ELM327Adapter(BaseDiagnosticAdapter):
    """Adapter giao tiếp ELM327 chuẩn AT/Hex qua cổng COM (USB/Bluetooth) hoặc TCP Socket (Wi-Fi/Emulator)."""

    mode_name = "ELM327"

    def __init__(self, port: Optional[str] = None, baudrate: Optional[int] = None) -> None:
        self.port = port or settings.ELM327_PORT
        self.baudrate = baudrate or settings.ELM327_BAUDRATE
        self._ser: Optional[serial.Serial] = None
        self._lock = threading.Lock()

    def _open_sync(self) -> bool:
        if self._ser and self._ser.is_open:
            return True
        self._ser = serial.serial_for_url(
            self.port,
            baudrate=self.baudrate,
            timeout=2.0,
        )
        for init_cmd in ("ATZ", "ATE0", "ATL0", "ATSP0"):
            self._send_cmd_unlocked(init_cmd)
        return True

    def _send_cmd_unlocked(self, cmd: str) -> str:
        if not self._ser or not self._ser.is_open:
            self._open_sync()
        assert self._ser is not None
        try:
            self._ser.reset_input_buffer()
        except Exception:
            pass
        self._ser.write((cmd.strip() + "\r").encode("ascii"))
        raw = self._ser.read_until(b">").decode("ascii", errors="ignore")
        lines = [line.strip() for line in raw.replace(">", "").splitlines() if line.strip()]
        return " ".join(lines)

    def _send_cmd_sync(self, cmd: str) -> str:
        with self._lock:
            try:
                return self._send_cmd_unlocked(cmd)
            except (serial.SerialException, OSError):
                # Tự đóng và kết nối lại 1 lần nếu mất kết nối tạm thời
                if self._ser:
                    try:
                        self._ser.close()
                    except Exception:
                        pass
                    self._ser = None
                self._open_sync()
                return self._send_cmd_unlocked(cmd)

    async def connect(self) -> bool:
        def _connect() -> bool:
            with self._lock:
                return self._open_sync()

        return await asyncio.to_thread(_connect)

    async def disconnect(self) -> None:
        def _close() -> None:
            with self._lock:
                if self._ser and self._ser.is_open:
                    self._ser.close()
                self._ser = None

        await asyncio.to_thread(_close)

    @staticmethod
    def _extract_pid_bytes(hex_response: str, pid: str, count: int) -> Optional[List[int]]:
        """Trích xuất đúng số byte dữ liệu sau cặp header '41 <PID>'."""
        tokens = hex_response.upper().split()
        pid = pid.upper()
        for i in range(len(tokens) - 1):
            if tokens[i] == "41" and tokens[i + 1] == pid:
                data_tokens = tokens[i + 2 : i + 2 + count]
                if len(data_tokens) == count:
                    try:
                        return [int(t, 16) for t in data_tokens]
                    except ValueError:
                        return None
        return None

    @staticmethod
    def _decode_dtc_bytes(hex_response: str) -> List[str]:
        tokens = hex_response.upper().split()
        if "43" not in tokens:
            return []
        idx = tokens.index("43") + 1
        data = tokens[idx:]
        prefixes = ["P", "C", "B", "U"]
        codes: List[str] = []
        for i in range(0, len(data) - 1, 2):
            try:
                b1, b2 = int(data[i], 16), int(data[i + 1], 16)
            except ValueError:
                continue
            if b1 == 0 and b2 == 0:
                continue
            cat = prefixes[(b1 & 0xC0) >> 6]
            d1 = (b1 & 0x30) >> 4
            d2 = b1 & 0x0F
            d3 = (b2 & 0xF0) >> 4
            d4 = b2 & 0x0F
            codes.append(f"{cat}{d1}{d2:X}{d3:X}{d4:X}")
        return codes

    async def read_dtcs(self) -> List[str]:
        resp = await asyncio.to_thread(self._send_cmd_sync, "03")
        return self._decode_dtc_bytes(resp)

    async def clear_dtcs(self) -> bool:
        resp = await asyncio.to_thread(self._send_cmd_sync, "04")
        return "44" in resp.upper().split()

    async def read_live_telemetry(self) -> Dict[str, Any]:
        def _poll() -> Dict[str, Any]:
            with self._lock:
                rpm_bytes = self._extract_pid_bytes(self._send_cmd_unlocked("010C"), "0C", 2)
                coolant_bytes = self._extract_pid_bytes(self._send_cmd_unlocked("0105"), "05", 1)
                speed_bytes = self._extract_pid_bytes(self._send_cmd_unlocked("010D"), "0D", 1)
                throttle_bytes = self._extract_pid_bytes(self._send_cmd_unlocked("0111"), "11", 1)
                stft_bytes = self._extract_pid_bytes(self._send_cmd_unlocked("0106"), "06", 1)
                ltft_bytes = self._extract_pid_bytes(self._send_cmd_unlocked("0107"), "07", 1)
                volt_raw = self._send_cmd_unlocked("ATRV")

            rpm = round(((rpm_bytes[0] * 256) + rpm_bytes[1]) / 4.0, 1) if rpm_bytes else 0.0
            coolant = float(coolant_bytes[0] - 40) if coolant_bytes else 0.0
            speed = float(speed_bytes[0]) if speed_bytes else 0.0
            throttle = round((throttle_bytes[0] * 100.0) / 255.0, 1) if throttle_bytes else 0.0
            stft = round(((stft_bytes[0] - 128) * 100.0) / 128.0, 1) if stft_bytes else 0.0
            ltft = round(((ltft_bytes[0] - 128) * 100.0) / 128.0, 1) if ltft_bytes else 0.0

            try:
                battery = round(float(volt_raw.upper().replace("V", "").strip()), 2)
            except ValueError:
                battery = 12.6

            return {
                "recorded_at": datetime.now(timezone.utc),
                "rpm": rpm,
                "coolant_temp_c": coolant,
                "vehicle_speed_kmh": speed,
                "throttle_pos_pct": throttle,
                "engine_load_pct": round(min(100.0, throttle * 1.4), 1),
                "battery_voltage_v": battery,
                "intake_air_temp_c": 32.0,
                "short_term_fuel_trim_pct": stft,
                "long_term_fuel_trim_pct": ltft,
                "mode": self.mode_name,
                "scenario": "elm327_live",
                "actuator_states": {},
            }

        return await asyncio.to_thread(_poll)

    async def read_freeze_frame(self) -> Dict[str, Any]:
        live = await self.read_live_telemetry()
        live["recorded_at"] = live["recorded_at"].isoformat()
        return live

    async def execute_actuator(self, actuator_name: str, command: str) -> Dict[str, Any]:
        raise NotImplementedError(
            "ELM327 tiêu chuẩn chỉ hỗ trợ đọc/xóa OBD-II; hãy chuyển sang HIL_ESP32 hoặc SIMULATOR để chạy UDS Actuator Test."
        )