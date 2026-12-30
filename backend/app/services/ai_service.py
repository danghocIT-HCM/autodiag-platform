import asyncio
import json
from typing import Any, Dict, List
import httpx
from google import genai
from google.genai import types
from app.core.config import settings


class DiagnosticAIService:
    """Phân tích mã lỗi DTC + Freeze-Frame bằng Gemini AI, tự động dự phòng bằng Rule Engine khi không có API Key."""

    RULE_KNOWLEDGE_BASE: Dict[str, Dict[str, Any]] = {
        "P0171": {
            "root_cause": "Hỗn hợp nhiên liệu quá nghèo (System Too Lean Bank 1) — lượng khí nạp thực tế lớn hơn lượng xăng phun.",
            "checks": [
                "Kiểm tra rò rỉ đường ống chân không (vacuum leak) sau cảm biến lưu lượng khí nạp MAF.",
                "Vệ sinh dây nhiệt cảm biến MAF bằng dung dịch chuyên dụng và kiểm tra tín hiệu g/s.",
                "Đo áp suất bơm nhiên liệu tại thanh rail (tiêu chuẩn 3.0 – 4.0 bar) và kiểm tra lọc xăng.",
            ],
        },
        "P0300": {
            "root_cause": "Bỏ máy ngẫu nhiên nhiều xy-lanh (Random/Multiple Cylinder Misfire) gây rung giật và tăng khí thải.",
            "checks": [
                "Tháo kiểm tra khe hở điện cực và tình trạng muội than trên bugi các xy-lanh.",
                "Đo điện trở cuộn dây bô-bin đánh lửa (Ignition Coil) và kiểm tra giắc cắm cao áp.",
                "Kiểm tra áp suất nén buồng đốt và độ đồng đều lưu lượng kim phun.",
            ],
        },
        "P0217": {
            "root_cause": "Động cơ quá nhiệt nghiêm trọng (Engine Coolant Overtemperature) — nguy cơ cong vênh mặt quy-lát.",
            "checks": [
                "Dừng xe an toàn, kiểm tra mực nước làm mát trong bình phụ và két nước (chỉ mở nắp khi máy nguội).",
                "Chạy Actuator Test kiểm tra hoạt động của quạt làm mát két nước (cooling_fan) và rơ-le quạt.",
                "Kiểm tra van hằng nhiệt (Thermostat) có bị kẹt đóng và kiểm tra rò rỉ bơm nước.",
            ],
        },
        "P0420": {
            "root_cause": "Hiệu suất bộ xúc tác khí thải (Catalytic Converter Bank 1) giảm dưới ngưỡng chuẩn.",
            "checks": [
                "So sánh dạng sóng điện áp cảm biến Oxy trước (B1S1) và sau bầu xúc tác (B1S2).",
                "Kiểm tra rò rỉ cổ xả trước cảm biến Oxy.",
                "Đánh giá tình trạng hao dầu động cơ hoặc bỏ máy kéo dài làm hỏng lõi xúc tác.",
            ],
        },
        "P0562": {
            "root_cause": "Điện áp hệ thống điện thấp (System Voltage Low) làm sai lệch tín hiệu cảm biến và gây lỗi giao tiếp CAN.",
            "checks": [
                "Đo điện áp tĩnh bình ắc quy khi tắt máy (chuẩn >= 12.4V) và khi nổ máy (chuẩn 13.8V – 14.4V).",
                "Kiểm tra dây curoa máy phát điện (Alternator) và cọc bình ắc quy có bị oxy hóa lỏng lẻo không.",
            ],
        },
        "C0035": {
            "root_cause": "Mạch cảm biến tốc độ bánh xe trước bên trái (ABS Wheel Speed Sensor) mất tín hiệu hoặc hở mạch.",
            "checks": [
                "Kiểm tra giắc nối và dây dẫn cảm biến tốc độ bánh trước trái tại hốc bánh xe.",
                "Vệ sinh mạt sắt bám trên đầu cảm biến từ tính và vòng răng tạo xung ABS.",
            ],
        },
        "B0001": {
            "root_cause": "Lỗi mạch kích nổ túi khí người lái giai đoạn 1 (Driver Frontal Stage 1 Deployment Control).",
            "checks": [
                "Ngắt cọc âm ắc quy 10 phút trước khi thao tác; kiểm tra cáp xoắn vô lăng (Clock Spring).",
                "Đo kiểm tra trở kháng giắc túi khí theo đúng quy trình an toàn SRS.",
            ],
        },
        "U0100": {
            "root_cause": "Mất kết nối truyền thông mạng CAN Bus với hộp điều khiển động cơ ECM/PCM.",
            "checks": [
                "Đo điện trở đầu cuối mạng CAN High – CAN Low tại cổng OBD-II chân 6 và 14 (tiêu chuẩn ~60 Ohm).",
                "Kiểm tra nguồn cấp chính (IGN/B+) và dây mass của hộp ECM.",
            ],
        },
    }

    @staticmethod
    def _build_prompt(
        dtc_records: List[Dict[str, Any]],
        freeze_frame: Dict[str, Any],
    ) -> str:
        return (
            "Bạn là kỹ sư chẩn đoán ô tô bậc thầy (Master Automotive Diagnostic Technician). "
            "Hãy phân tích chéo danh sách mã lỗi DTC và dữ liệu Freeze-Frame dưới đây bằng tiếng Việt kỹ thuật chính xác, ngắn gọn.\n"
            "Bắt buộc trả về DUY NHẤT một đối tượng JSON hợp lệ gồm đúng 4 khóa:\n"
            '- "summary": string (tóm tắt nguyên nhân gốc rễ và mối liên hệ giữa các mã lỗi).\n'
            '- "severity": chỉ chọn 1 trong 4 giá trị "LOW", "MEDIUM", "HIGH", "CRITICAL".\n'
            '- "freeze_frame_insights": mảng chuỗi (list[str]) nhận xét các thông số bất thường (RPM, nhiệt độ nước làm mát, điện áp ắc quy, STFT/LTFT).\n'
            '- "repair_checklist": mảng đối tượng gồm {"dtc_code": "mã lỗi hoặc GENERAL", "task": "bước kiểm tra cụ thể kèm tiêu chuẩn đo lường"}.\n\n'
            f"Danh sách DTC: {json.dumps(dtc_records, ensure_ascii=False)}\n"
            f"Dữ liệu Freeze-Frame: {json.dumps(freeze_frame, ensure_ascii=False)}"
        )

    @staticmethod
    def _normalize_ai_payload(parsed: Dict[str, Any], engine_label: str) -> Dict[str, Any]:
        severity = str(parsed.get("severity", "MEDIUM")).upper()
        if severity not in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}:
            severity = "MEDIUM"

        insights = parsed.get("freeze_frame_insights")
        if not isinstance(insights, list) or not insights:
            insights = ["Các thông số Freeze-Frame đã được phân tích bởi AI."]
        else:
            insights = [str(item) for item in insights]

        raw_checklist = parsed.get("repair_checklist")
        checklist: List[Dict[str, str]] = []
        if isinstance(raw_checklist, list):
            for step in raw_checklist:
                if isinstance(step, dict) and step.get("task"):
                    checklist.append(
                        {
                            "dtc_code": str(step.get("dtc_code", "GENERAL")).upper(),
                            "task": str(step["task"]),
                        }
                    )
        if not checklist:
            checklist.append(
                {"dtc_code": "GENERAL", "task": "Kiểm tra trực quan hệ thống liên quan và xóa lỗi chạy thử."}
            )

        return {
            "engine": engine_label,
            "severity": severity,
            "summary": str(parsed.get("summary", "Đã hoàn tất phân tích chẩn đoán AI.")),
            "freeze_frame_insights": insights,
            "repair_checklist": checklist,
        }

    @classmethod
    async def analyze(
        cls,
        dtc_records: List[Dict[str, Any]],
        freeze_frame: Dict[str, Any],
    ) -> Dict[str, Any]:
        # 1. Ưu tiên Gemini API
        if settings.GEMINI_API_KEY.strip():
            try:
                return await cls._analyze_with_gemini(dtc_records, freeze_frame)
            except Exception as exc:
                fallback = cls._analyze_with_rules(dtc_records, freeze_frame)
                fallback["engine"] = f"RULE_FALLBACK (Gemini lỗi: {type(exc).__name__})"
                return fallback

        # 2. Dự phòng OpenAI-compatible (nếu cấu hình)
        if settings.LLM_API_KEY.strip():
            try:
                return await cls._analyze_with_llm(dtc_records, freeze_frame)
            except Exception as exc:
                fallback = cls._analyze_with_rules(dtc_records, freeze_frame)
                fallback["engine"] = f"RULE_FALLBACK (LLM lỗi: {type(exc).__name__})"
                return fallback

        # 3. Bộ luật chuyên gia nội bộ (offline)
        return cls._analyze_with_rules(dtc_records, freeze_frame)

    @classmethod
    async def _analyze_with_gemini(
        cls,
        dtc_records: List[Dict[str, Any]],
        freeze_frame: Dict[str, Any],
    ) -> Dict[str, Any]:
        prompt = cls._build_prompt(dtc_records, freeze_frame)

        def _call_gemini() -> str:
            client = genai.Client(api_key=settings.GEMINI_API_KEY.strip())
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.2,
                ),
            )
            return response.text or "{}"

        raw_text = await asyncio.to_thread(_call_gemini)
        cleaned = raw_text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.startswith("json"):
                cleaned = cleaned[4:].strip()

        parsed = json.loads(cleaned)
        return cls._normalize_ai_payload(parsed, f"GEMINI ({settings.GEMINI_MODEL})")

    @classmethod
    async def _analyze_with_llm(
        cls,
        dtc_records: List[Dict[str, Any]],
        freeze_frame: Dict[str, Any],
    ) -> Dict[str, Any]:
        prompt = cls._build_prompt(dtc_records, freeze_frame)
        headers = {
            "Authorization": f"Bearer {settings.LLM_API_KEY.strip()}",
            "Content-Type": "application/json",
        }
        body = {
            "model": settings.LLM_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"},
            "temperature": 0.2,
        }
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                f"{settings.LLM_BASE_URL.rstrip('/')}/chat/completions",
                headers=headers,
                json=body,
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            return cls._normalize_ai_payload(parsed, f"LLM ({settings.LLM_MODEL})")

    @classmethod
    def _analyze_with_rules(
        cls,
        dtc_records: List[Dict[str, Any]],
        freeze_frame: Dict[str, Any],
    ) -> Dict[str, Any]:
        insights: List[str] = []
        checklist: List[Dict[str, str]] = []
        summaries: List[str] = []
        severity = "LOW"

        # 1. Phân tích bất thường từ Freeze-Frame
        coolant = float(freeze_frame.get("coolant_temp_c", 90.0))
        battery = float(freeze_frame.get("battery_voltage_v", 13.8))
        stft = float(freeze_frame.get("short_term_fuel_trim_pct", 0.0))
        ltft = float(freeze_frame.get("long_term_fuel_trim_pct", 0.0))

        if coolant >= 105.0:
            severity = "CRITICAL"
            insights.append(
                f"Cảnh báo nhiệt độ nước làm mát đạt {coolant}°C (ngưỡng nguy hiểm >= 105°C) tại thời điểm lưu lỗi."
            )
        if battery < 11.8:
            severity = "HIGH" if severity != "CRITICAL" else severity
            insights.append(
                f"Điện áp ắc quy tại Freeze-Frame chỉ đạt {battery}V (< 11.8V), có thể gây sụt áp giả lỗi hàng loạt cảm biến."
            )
        if (stft + ltft) > 15.0:
            severity = "HIGH" if severity == "LOW" else severity
            insights.append(
                f"Tổng hiệu chỉnh nhiên liệu ngắn hạn + dài hạn đạt +{round(stft + ltft, 1)}%, xác nhận tình trạng thiếu xăng / thừa gió."
            )

        # 2. Phân tích từng mã lỗi DTC
        if not dtc_records:
            summaries.append("Không phát hiện mã lỗi DTC hiện hành trong ECU; các hệ thống chính hoạt động bình thường.")
            checklist.append(
                {"dtc_code": "GENERAL", "task": "Kiểm tra trực quan mức dầu động cơ, nước làm mát và điện áp ắc quy định kỳ."}
            )
        else:
            for item in dtc_records:
                code = str(item.get("code", "")).upper()
                rule = cls.RULE_KNOWLEDGE_BASE.get(code)
                if rule:
                    summaries.append(f"[{code}] {rule['root_cause']}")
                    for step in rule["checks"]:
                        checklist.append({"dtc_code": code, "task": step})
                    if code in ("P0217", "B0001", "U0100"):
                        severity = "CRITICAL"
                    elif severity == "LOW":
                        severity = "MEDIUM"
                else:
                    desc = item.get("description") or item.get("title_vi") or item.get("title") or "Lỗi hệ thống điện tử"
                    summaries.append(f"[{code}] {desc} — cần đo kiểm mạch điện và tín hiệu cảm biến liên quan.")
                    checklist.append(
                        {"dtc_code": code, "task": f"Kiểm tra giắc cắm, nguồn cấp và tín hiệu cảm biến liên quan tới mã lỗi {code}."}
                    )
                    if severity == "LOW":
                        severity = "MEDIUM"

        return {
            "engine": "RULE_BASED_EXPERT_FALLBACK",
            "severity": severity,
            "summary": " ".join(summaries),
            "freeze_frame_insights": insights or ["Các thông số Freeze-Frame nằm trong dải vận hành ổn định."],
            "repair_checklist": checklist,
        }