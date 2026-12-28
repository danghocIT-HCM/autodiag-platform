from typing import Any, Dict, List, Tuple


class SafetyInterlockService:
    """Bộ kiểm tra điều kiện an toàn vật lý trước khi kích hoạt cơ cấu chấp hành trên xe."""

    SUPPORTED_ACTUATORS: Dict[str, str] = {
        "cooling_fan": "Quạt làm mát két nước (Radiator Cooling Fan)",
        "fuel_pump": "Bơm nhiên liệu áp suất thấp (Fuel Pump Relay)",
        "egr_valve": "Van tuần hoàn khí thải (EGR Solenoid Valve)",
        "evap_purge": "Van thanh lọc hơi xăng (EVAP Purge Valve)",
        "ac_clutch": "Ly hợp lốc điều hòa (A/C Compressor Clutch)",
        "injector_1": "Kim phun nhiên liệu xy-lanh số 1 (Cylinder 1 Injector)",
    }

    @classmethod
    def evaluate(
        cls,
        actuator_name: str,
        command: str,
        telemetry: Dict[str, Any],
        operator_confirm: bool,
    ) -> Tuple[bool, List[str]]:
        reasons: List[str] = []

        if actuator_name not in cls.SUPPORTED_ACTUATORS:
            reasons.append(f"Cơ cấu '{actuator_name}' không nằm trong danh sách cho phép.")

        if not operator_confirm:
            reasons.append("Chưa có xác nhận an toàn từ kỹ thuật viên (operator_confirm=False).")

        speed = float(telemetry.get("vehicle_speed_kmh", 0.0))
        rpm = float(telemetry.get("rpm", 0.0))
        battery = float(telemetry.get("battery_voltage_v", 12.6))
        coolant = float(telemetry.get("coolant_temp_c", 85.0))

        # Quy tắc 1: Xe bắt buộc đứng yên hoàn toàn
        if speed > 0.5:
            reasons.append(
                f"VI PHẠM AN TOÀN: Xe đang di chuyển ({speed} km/h > 0 km/h). Không được kích hoạt cơ cấu chấp hành."
            )

        # Quy tắc 2: Vòng tua động cơ không được vượt ngưỡng không tải an toàn
        if rpm > 1200.0:
            reasons.append(
                f"VI PHẠM AN TOÀN: Vòng tua máy quá cao ({rpm} RPM > 1200 RPM). Yêu cầu đưa động cơ về chế độ không tải."
            )

        # Quy tắc 3: Điện áp ắc quy phải đạt tối thiểu 11.5V để tránh sập nguồn ECU khi đóng rơ-le
        if battery < 11.5:
            reasons.append(
                f"VI PHẠM AN TOÀN: Điện áp ắc quy yếu ({battery} V < 11.5 V). Nguy cơ sụt áp ECU khi đóng tải."
            )

        # Quy tắc 4: Cấm tắt quạt làm mát khi nước làm mát đang quá nhiệt
        if actuator_name == "cooling_fan" and command == "OFF" and coolant >= 105.0:
            reasons.append(
                f"VI PHẠM AN TOÀN: Nhiệt độ nước làm mát đang cao ({coolant}°C >= 105°C), cấm lệnh tắt quạt làm mát."
            )

        return (len(reasons) == 0), reasons