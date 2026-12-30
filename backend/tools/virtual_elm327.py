from collections import deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import random
import socket
import threading
import time
from typing import Any, Deque, Dict, List, Optional

OBD_HOST = "0.0.0.0"
OBD_PORT = 35000
WEB_HOST = "0.0.0.0"
WEB_PORT = 5174

state_lock = threading.Lock()

state: Dict[str, Any] = {
    "rpm": 850,
    "speed": 0,
    "coolant": 90,
    "throttle": 15.0,
    "voltage": 14.1,
    "maf": 3.4,
    "stft": 8.5,
    "ltft": 15.6,
    "dtcs": ["P0171", "P0300"],
    "plugged": True,
    "connected_clients": 0,
}

hex_logs: Deque[Dict[str, str]] = deque(maxlen=120)
log_seq = 0

active_clients: List[socket.socket] = []
server_socket_ref: Optional[socket.socket] = None


def add_hex_log(req: str, res: str) -> None:
    global log_seq
    with state_lock:
        log_seq += 1
        hex_logs.append(
            {
                "id": str(log_seq),
                "time": datetime.now().strftime("%H:%M:%S.%f")[:-3],
                "req": req,
                "res": res,
            }
        )


def encode_dtc(code: str) -> str:
    prefix_map = {"P": 0, "C": 1, "B": 2, "U": 3}
    code = code.strip().upper()
    if len(code) != 5 or code[0] not in prefix_map:
        return "00 00"
    try:
        first_byte = (prefix_map[code[0]] << 6) | (int(code[1], 16) << 4) | int(code[2], 16)
        second_byte = (int(code[3], 16) << 4) | int(code[4], 16)
        return f"{first_byte:02X} {second_byte:02X}"
    except ValueError:
        return "00 00"


def handle_obd_command(cmd: str) -> str:
    c = cmd.strip().upper().replace(" ", "")
    if not c:
        return ""
    if c == "ATZ":
        return "ELM327 v1.5"
    if c.startswith("AT"):
        if c == "ATRV":
            with state_lock:
                v = float(state["voltage"]) + random.uniform(-0.08, 0.08)
            return f"{v:.1f}V"
        return "OK"

    with state_lock:
        rpm_val = float(state["rpm"])
        speed_val = float(state["speed"])
        coolant_val = float(state["coolant"])
        throttle_val = float(state["throttle"])
        voltage_val = float(state["voltage"])
        maf_val = float(state["maf"])
        stft_val = float(state["stft"])
        ltft_val = float(state["ltft"])
        dtcs_copy = list(state["dtcs"])

    if c == "0100":
        return "41 00 BE 3E B8 11"
    if c == "0105":  # Coolant Temp: A - 40
        temp = max(-40, min(215, int(round(coolant_val + random.uniform(-0.5, 0.5)))))
        return f"41 05 {temp + 40:02X}"
    if c == "0106":  # STFT: (A - 128) * 100 / 128
        raw = max(0, min(255, int(round((stft_val + random.uniform(-0.6, 0.6)) * 128 / 100 + 128))))
        return f"41 06 {raw:02X}"
    if c == "0107":  # LTFT: (A - 128) * 100 / 128
        raw = max(0, min(255, int(round(ltft_val * 128 / 100 + 128))))
        return f"41 07 {raw:02X}"
    if c == "010C":  # RPM: (256*A + B) / 4
        jitter = random.uniform(-18, 18) if rpm_val > 0 else 0.0
        rpm = max(0, int(round(rpm_val + jitter)))
        raw = rpm * 4
        return f"41 0C {(raw >> 8) & 0xFF:02X} {raw & 0xFF:02X}"
    if c == "010D":  # Speed: A (km/h)
        spd = max(0, min(255, int(round(speed_val))))
        return f"41 0D {spd:02X}"
    if c == "0110":  # MAF: (256*A + B) / 100
        maf = max(0.0, maf_val + random.uniform(-0.1, 0.1))
        raw = int(round(maf * 100))
        return f"41 10 {(raw >> 8) & 0xFF:02X} {raw & 0xFF:02X}"
    if c == "0111":  # Throttle: A * 100 / 255
        raw = max(0, min(255, int(round(throttle_val * 255 / 100))))
        return f"41 11 {raw:02X}"
    if c == "0142":  # Voltage: (256*A + B) / 1000
        raw = int(round((voltage_val + random.uniform(-0.05, 0.05)) * 1000))
        return f"41 42 {(raw >> 8) & 0xFF:02X} {raw & 0xFF:02X}"
    if c == "03":  # Read Stored DTCs
        if not dtcs_copy:
            return "43 00 00"
        hex_codes = " ".join(encode_dtc(code) for code in dtcs_copy)
        return f"43 {hex_codes}"
    if c == "04":  # Clear DTCs
        with state_lock:
            state["dtcs"].clear()
        return "44"

    return "NO DATA"


def client_worker(conn: socket.socket, addr: Any) -> None:
    with state_lock:
        active_clients.append(conn)
        state["connected_clients"] = len(active_clients)
    print(f"[ELM327-EMU] AutoDiag đã kết nối từ {addr}")
    buffer = ""
    try:
        while True:
            with state_lock:
                if not state["plugged"]:
                    break
            data = conn.recv(1024)
            if not data:
                break
            buffer += data.decode("ascii", errors="ignore")
            while "\r" in buffer or "\n" in buffer:
                sep = "\r" if "\r" in buffer else "\n"
                cmd, buffer = buffer.split(sep, 1)
                cmd = cmd.strip()
                if not cmd:
                    continue
                resp = handle_obd_command(cmd)
                add_hex_log(cmd.upper(), resp)
                payload = f"{resp}\r\r>"
                conn.sendall(payload.encode("ascii"))
    except OSError:
        pass
    finally:
        try:
            conn.close()
        except OSError:
            pass
        with state_lock:
            if conn in active_clients:
                active_clients.remove(conn)
            state["connected_clients"] = len(active_clients)
        print(f"[ELM327-EMU] Ngắt kết nối client: {addr}")


def obd_server_loop() -> None:
    global server_socket_ref
    while True:
        with state_lock:
            is_plugged = bool(state["plugged"])
        if not is_plugged:
            time.sleep(0.25)
            continue

        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.settimeout(0.5)
        try:
            srv.bind((OBD_HOST, OBD_PORT))
            srv.listen(5)
            with state_lock:
                server_socket_ref = srv
            print(f"[ELM327-EMU] Cổng OBD-II đang mở tại tcp://{OBD_HOST}:{OBD_PORT}")
            while True:
                with state_lock:
                    if not state["plugged"]:
                        break
                try:
                    conn, addr = srv.accept()
                    threading.Thread(target=client_worker, args=(conn, addr), daemon=True).start()
                except socket.timeout:
                    continue
                except OSError:
                    break
        except OSError as exc:
            print(f"[ELM327-EMU] Lỗi mở cổng {OBD_PORT}: {exc}")
            time.sleep(1.0)
        finally:
            try:
                srv.close()
            except OSError:
                pass
            with state_lock:
                if server_socket_ref is srv:
                    server_socket_ref = None


def set_plugged_state(plugged: bool) -> None:
    with state_lock:
        state["plugged"] = plugged
        srv = server_socket_ref
        clients_to_close = list(active_clients) if not plugged else []

    if not plugged:
        add_hex_log("SYS_EVENT", "UNPLUGGED_OBD_PORT_35000")
        if srv:
            try:
                srv.close()
            except OSError:
                pass
        for c in clients_to_close:
            try:
                c.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                c.close()
            except OSError:
                pass
    else:
        add_hex_log("SYS_EVENT", "PLUGGED_OBD_PORT_35000")


def apply_preset(preset_name: str) -> None:
    with state_lock:
        if preset_name == "normal":
            state.update(
                {
                    "rpm": 850,
                    "speed": 0,
                    "coolant": 90,
                    "throttle": 14.0,
                    "voltage": 14.1,
                    "maf": 3.2,
                    "stft": 1.2,
                    "ltft": 2.0,
                    "dtcs": [],
                }
            )
        elif preset_name == "lean_misfire":
            state.update(
                {
                    "rpm": 1180,
                    "speed": 0,
                    "coolant": 94,
                    "throttle": 19.0,
                    "voltage": 13.9,
                    "maf": 2.1,
                    "stft": 14.8,
                    "ltft": 18.5,
                    "dtcs": ["P0171", "P0300"],
                }
            )
        elif preset_name == "overheat":
            state.update(
                {
                    "rpm": 1350,
                    "speed": 0,
                    "coolant": 115,
                    "throttle": 20.0,
                    "voltage": 13.6,
                    "maf": 4.1,
                    "stft": 3.0,
                    "ltft": 4.5,
                    "dtcs": ["P0217"],
                }
            )
        elif preset_name == "low_voltage":
            state.update(
                {
                    "rpm": 780,
                    "speed": 0,
                    "coolant": 88,
                    "throttle": 14.0,
                    "voltage": 11.1,
                    "maf": 3.0,
                    "stft": 5.5,
                    "ltft": 6.0,
                    "dtcs": ["P0562", "U0100"],
                }
            )
        elif preset_name == "catalyst":
            state.update(
                {
                    "rpm": 900,
                    "speed": 0,
                    "coolant": 92,
                    "throttle": 15.0,
                    "voltage": 14.0,
                    "maf": 3.5,
                    "stft": 2.5,
                    "ltft": 4.0,
                    "dtcs": ["P0420"],
                }
            )


DASHBOARD_HTML = r"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Bảng Điều Khiển Ô Tô Ảo — SIL ECU Simulator</title>
  <style>
    :root {
      --bg: #0b1120;
      --card: #111827;
      --border: #1f2937;
      --text: #f3f4f6;
      --muted: #9ca3af;
      --accent: #38bdf8;
      --green: #22c55e;
      --red: #ef4444;
      --amber: #f59e0b;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      padding: 16px;
      font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--text);
    }
    .header {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px 18px;
      margin-bottom: 14px;
    }
    .title h1 {
      margin: 0;
      font-size: 18px;
      color: var(--accent);
      letter-spacing: 0.3px;
    }
    .title p {
      margin: 4px 0 0;
      font-size: 12px;
      color: var(--muted);
    }
    .port-controls {
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }
    .badge {
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      border: 1px solid transparent;
    }
    .badge.ok { background: rgba(34, 197, 94, 0.15); color: #4ade80; border-color: rgba(34, 197, 94, 0.4); }
    .badge.off { background: rgba(239, 68, 68, 0.15); color: #f87171; border-color: rgba(239, 68, 68, 0.4); }
    .badge.info { background: rgba(56, 189, 248, 0.12); color: #7dd3fc; border-color: rgba(56, 189, 248, 0.35); }
    button {
      cursor: pointer;
      border: 1px solid var(--border);
      background: #1e293b;
      color: var(--text);
      padding: 8px 13px;
      border-radius: 8px;
      font-size: 12.5px;
      font-weight: 600;
      transition: 0.15s;
    }
    button:hover { background: #334155; }
    button.btn-plug-on { background: #15803d; border-color: #22c55e; }
    button.btn-plug-on:hover { background: #166534; }
    button.btn-plug-off { background: #b91c1c; border-color: #ef4444; }
    button.btn-plug-off:hover { background: #991b1b; }
    .grid {
      display: grid;
      grid-template-columns: 1fr;
      gap: 14px;
    }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px 16px;
    }
    .card h2 {
      margin: 0 0 12px;
      font-size: 14px;
      text-transform: uppercase;
      letter-spacing: 0.6px;
      color: var(--muted);
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .sliders {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
      gap: 12px;
    }
    .slider-box {
      background: #0f172a;
      border: 1px solid #1e293b;
      border-radius: 10px;
      padding: 10px 12px;
    }
    .slider-top {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      margin-bottom: 6px;
      font-size: 12.5px;
    }
    .slider-val {
      font-family: Consolas, monospace;
      font-size: 15px;
      font-weight: 700;
      color: var(--accent);
    }
    .slider-val.warn { color: var(--amber); }
    .slider-val.danger { color: var(--red); }
    input[type="range"] {
      width: 100%;
      accent-color: var(--accent);
      cursor: pointer;
    }
    .hint {
      font-size: 11px;
      color: var(--muted);
      margin-top: 4px;
    }
    .presets {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 12px;
    }
    .presets button.preset-normal { border-color: rgba(34, 197, 94, 0.5); color: #86efac; }
    .presets button.preset-fault { border-color: rgba(245, 158, 11, 0.5); color: #fcd34d; }
    .dtc-bar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
      padding-top: 10px;
      border-top: 1px solid var(--border);
    }
    .dtc-chip {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      background: rgba(239, 68, 68, 0.16);
      border: 1px solid rgba(239, 68, 68, 0.45);
      color: #fca5a5;
      padding: 4px 10px;
      border-radius: 6px;
      font-family: Consolas, monospace;
      font-weight: 700;
      font-size: 13px;
    }
    .dtc-chip span { cursor: pointer; color: #fff; font-weight: bold; }
    .dtc-input {
      background: #0f172a;
      border: 1px solid #334155;
      color: #fff;
      padding: 6px 10px;
      border-radius: 6px;
      width: 110px;
      font-family: Consolas, monospace;
      text-transform: uppercase;
    }
    .hex-console {
      background: #050811;
      border: 1px solid #1e293b;
      border-radius: 8px;
      padding: 10px;
      height: 220px;
      overflow-y: auto;
      font-family: Consolas, 'Courier New', monospace;
      font-size: 12px;
      line-height: 1.55;
    }
    .hex-row {
      display: grid;
      grid-template-columns: 92px 1fr 1.3fr;
      gap: 8px;
      border-bottom: 1px dashed rgba(30, 41, 59, 0.7);
      padding: 2px 0;
    }
    .hex-time { color: #64748b; }
    .hex-req { color: #38bdf8; }
    .hex-res { color: #4ade80; }
  </style>
</head>
<body>
  <div class="header">
    <div class="title">
      <h1>XE Ô TÔ MÔ PHỎNG (SIL VIRTUAL ECU & ELM327)</h1>
      <p>Giao thức chuẩn SAE J1979 / J2012 • Cổng TCP 35000 • Demo chia đôi màn hình cùng AutoDiag</p>
    </div>
    <div class="port-controls">
      <span id="plugBadge" class="badge ok">ĐÃ CẮM GIẮC OBD-II (35000)</span>
      <span id="clientBadge" class="badge info">Client: 0</span>
      <button id="plugBtn" class="btn-plug-off" onclick="togglePlug()">Rút giắc OBD-II</button>
    </div>
  </div>

  <div class="grid">
    <div class="card">
      <h2>Thông số cảm biến động cơ (PIDs thời gian thực)</h2>
      <div class="sliders">
        <div class="slider-box">
          <div class="slider-top">
            <span>Vòng tua máy (PID 010C)</span>
            <span id="val_rpm" class="slider-val">850 RPM</span>
          </div>
          <input id="in_rpm" type="range" min="0" max="7000" step="50" value="850" oninput="pushSlider('rpm', this.value)" />
          <div class="hint">Garanti chuẩn: 750 – 950 RPM</div>
        </div>

        <div class="slider-box">
          <div class="slider-top">
            <span>Tốc độ xe (PID 010D)</span>
            <span id="val_speed" class="slider-val">0 km/h</span>
          </div>
          <input id="in_speed" type="range" min="0" max="180" step="5" value="0" oninput="pushSlider('speed', this.value)" />
          <div class="hint">Kéo &gt; 0 km/h để test khóa Safety Interlock</div>
        </div>

        <div class="slider-box">
          <div class="slider-top">
            <span>Nhiệt độ nước làm mát (PID 0105)</span>
            <span id="val_coolant" class="slider-val">90 °C</span>
          </div>
          <input id="in_coolant" type="range" min="40" max="130" step="1" value="90" oninput="pushSlider('coolant', this.value)" />
          <div class="hint">Ngưỡng quá nhiệt nguy hiểm: &ge; 105 °C</div>
        </div>

        <div class="slider-box">
          <div class="slider-top">
            <span>Điện áp ắc quy (ATRV / 0142)</span>
            <span id="val_voltage" class="slider-val">14.1 V</span>
          </div>
          <input id="in_voltage" type="range" min="10.0" max="15.5" step="0.1" value="14.1" oninput="pushSlider('voltage', this.value)" />
          <div class="hint">Máy phát sạc chuẩn: 13.8 – 14.4 V</div>
        </div>

        <div class="slider-box">
          <div class="slider-top">
            <span>Bướm ga (PID 0111)</span>
            <span id="val_throttle" class="slider-val">15.0 %</span>
          </div>
          <input id="in_throttle" type="range" min="0" max="100" step="1" value="15" oninput="pushSlider('throttle', this.value)" />
          <div class="hint">Độ mở cánh bướm ga điện tử</div>
        </div>

        <div class="slider-box">
          <div class="slider-top">
            <span>Hiệu chỉnh xăng STFT / LTFT</span>
            <span id="val_trim" class="slider-val">+8.5% / +15.6%</span>
          </div>
          <input id="in_ltft" type="range" min="-20" max="35" step="0.5" value="15.6" oninput="pushSlider('ltft', this.value)" />
          <div class="hint">Tổng &gt; +15% báo hiệu hỗn hợp nghèo xăng</div>
        </div>
      </div>
    </div>

    <div class="card">
      <h2>Tạo Pan Bệnh & Quản Lý Mã Lỗi ECU (Mode 03 / Mode 04)</h2>
      <div class="presets">
        <button class="preset-normal" onclick="applyPreset('normal')">Xe bình thường (Xóa pan)</button>
        <button class="preset-fault" onclick="applyPreset('lean_misfire')">Pan 1: Hở cổ hút &amp; Bỏ máy (P0171, P0300)</button>
        <button class="preset-fault" onclick="applyPreset('overheat')">Pan 2: Quá nhiệt động cơ (P0217)</button>
        <button class="preset-fault" onclick="applyPreset('low_voltage')">Pan 3: Yếu bình &amp; Mất CAN (P0562, U0100)</button>
        <button class="preset-fault" onclick="applyPreset('catalyst')">Pan 4: Hỏng bầu xúc tác (P0420)</button>
      </div>
      <div class="dtc-bar">
        <strong style="font-size:12.5px;color:#9ca3af;">DTC đang lưu:</strong>
        <div id="dtcList" style="display:flex;gap:6px;flex-wrap:wrap;"></div>
        <input id="newDtc" class="dtc-input" maxlength="5" placeholder="VD: P0118" />
        <button onclick="addDtc()">+ Bơm mã lỗi</button>
        <button onclick="clearDtcs()">Xóa sạch DTC</button>
      </div>
    </div>

    <div class="card">
      <h2>
        <span>Luồng khung truyền OBD-II AT / Hex trực tiếp (TX / RX)</span>
        <button style="padding:4px 10px;font-size:11px;" onclick="clearLogs()">Xóa màn hình Log</button>
      </h2>
      <div id="hexConsole" class="hex-console"></div>
    </div>
  </div>

  <script>
    let currentPlugged = true;
    let isDragging = false;
    let lastLogId = "0";

    document.querySelectorAll('input[type="range"]').forEach(el => {
      el.addEventListener('mousedown', () => isDragging = true);
      el.addEventListener('mouseup', () => isDragging = false);
      el.addEventListener('touchstart', () => isDragging = true);
      el.addEventListener('touchend', () => isDragging = false);
    });

    async function postControl(payload) {
      await fetch('/api/control', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      fetchState();
    }

    function pushSlider(key, val) {
      const num = parseFloat(val);
      if (key === 'rpm') document.getElementById('val_rpm').textContent = `${Math.round(num)} RPM`;
      if (key === 'speed') document.getElementById('val_speed').textContent = `${Math.round(num)} km/h`;
      if (key === 'coolant') document.getElementById('val_coolant').textContent = `${Math.round(num)} °C`;
      if (key === 'voltage') document.getElementById('val_voltage').textContent = `${num.toFixed(1)} V`;
      if (key === 'throttle') document.getElementById('val_throttle').textContent = `${num.toFixed(1)} %`;
      postControl({ set: { [key]: num } });
    }

    function togglePlug() {
      postControl({ plugged: !currentPlugged });
    }

    function applyPreset(name) {
      postControl({ preset: name });
    }

    function addDtc() {
      const inp = document.getElementById('newDtc');
      const code = inp.value.trim().toUpperCase();
      if (/^[PCBU][0-9A-F]{4}$/.test(code)) {
        postControl({ add_dtc: code });
        inp.value = '';
      } else {
        alert('Mã DTC phải gồm 5 ký tự chuẩn (VD: P0171, C0035, B0001, U0100)');
      }
    }

    function removeDtc(code) {
      postControl({ remove_dtc: code });
    }

    function clearDtcs() {
      postControl({ clear_dtcs: true });
    }

    function clearLogs() {
      document.getElementById('hexConsole').innerHTML = '';
      postControl({ clear_logs: true });
    }

    async function fetchState() {
      try {
        const res = await fetch('/api/state');
        const data = await res.json();
        const st = data.state;
        currentPlugged = st.plugged;

        const plugBadge = document.getElementById('plugBadge');
        const plugBtn = document.getElementById('plugBtn');
        if (st.plugged) {
          plugBadge.className = 'badge ok';
          plugBadge.textContent = 'ĐÃ CẮM GIẮC OBD-II (35000)';
          plugBtn.className = 'btn-plug-off';
          plugBtn.textContent = 'Rút giắc OBD-II';
        } else {
          plugBadge.className = 'badge off';
          plugBadge.textContent = 'ĐÃ RÚT GIẮC OBD-II (NGẮT CỔNG)';
          plugBtn.className = 'btn-plug-on';
          plugBtn.textContent = 'Cắm lại giắc OBD-II';
        }

        const cBadge = document.getElementById('clientBadge');
        cBadge.textContent = st.connected_clients > 0
          ? `AutoDiag: ĐÃ KẾT NỐI (${st.connected_clients})`
          : 'AutoDiag: Đang chờ kết nối...';

        if (!isDragging) {
          document.getElementById('in_rpm').value = st.rpm;
          document.getElementById('in_speed').value = st.speed;
          document.getElementById('in_coolant').value = st.coolant;
          document.getElementById('in_voltage').value = st.voltage;
          document.getElementById('in_throttle').value = st.throttle;
          document.getElementById('in_ltft').value = st.ltft;
        }

        document.getElementById('val_rpm').textContent = `${Math.round(st.rpm)} RPM`;
        const spdEl = document.getElementById('val_speed');
        spdEl.textContent = `${Math.round(st.speed)} km/h`;
        spdEl.className = st.speed > 0 ? 'slider-val warn' : 'slider-val';

        const coolEl = document.getElementById('val_coolant');
        coolEl.textContent = `${Math.round(st.coolant)} °C`;
        coolEl.className = st.coolant >= 105 ? 'slider-val danger' : 'slider-val';

        const voltEl = document.getElementById('val_voltage');
        voltEl.textContent = `${Number(st.voltage).toFixed(1)} V`;
        voltEl.className = st.voltage < 11.8 ? 'slider-val danger' : 'slider-val';

        document.getElementById('val_throttle').textContent = `${Number(st.throttle).toFixed(1)} %`;
        document.getElementById('val_trim').textContent = `${st.stft >= 0 ? '+' : ''}${Number(st.stft).toFixed(1)}% / ${st.ltft >= 0 ? '+' : ''}${Number(st.ltft).toFixed(1)}%`;

        const dtcBox = document.getElementById('dtcList');
        if (!st.dtcs || st.dtcs.length === 0) {
          dtcBox.innerHTML = '<span style="color:#4ade80;font-size:12.5px;">Không có lỗi (Hệ thống sạch)</span>';
        } else {
          dtcBox.innerHTML = st.dtcs.map(code =>
            `<span class="dtc-chip">${code} <span onclick="removeDtc('${code}')" title="Xóa mã này">&times;</span></span>`
          ).join('');
        }

        const consoleEl = document.getElementById('hexConsole');
        if (data.logs && data.logs.length > 0) {
          const newestId = data.logs[data.logs.length - 1].id;
          if (newestId !== lastLogId) {
            lastLogId = newestId;
            consoleEl.innerHTML = data.logs.map(item =>
              `<div class="hex-row">
                <span class="hex-time">[${item.time}]</span>
                <span class="hex-req">REQ &larr; ${item.req}</span>
                <span class="hex-res">RES &rarr; ${item.res}</span>
              </div>`
            ).join('');
            consoleEl.scrollTop = consoleEl.scrollHeight;
          }
        }
      } catch (e) {}
    }

    setInterval(fetchState, 350);
    fetchState();
  </script>
</body>
</html>
"""


class DashboardHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send_json(self, payload: Dict[str, Any], status: int = 200) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        if self.path == "/" or self.path.startswith("/index.html"):
            html_bytes = DASHBOARD_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html_bytes)))
            self.end_headers()
            self.wfile.write(html_bytes)
        elif self.path == "/api/state":
            with state_lock:
                snapshot = dict(state)
                snapshot["dtcs"] = list(state["dtcs"])
                logs_snapshot = list(hex_logs)
            self._send_json({"state": snapshot, "logs": logs_snapshot})
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self) -> None:
        if self.path != "/api/control":
            self.send_response(404)
            self.end_headers()
            return

        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        data = json.loads(body)

        if "plugged" in data:
            set_plugged_state(bool(data["plugged"]))
        if "preset" in data:
            apply_preset(str(data["preset"]))
        if "set" in data and isinstance(data["set"], dict):
            with state_lock:
                for k, v in data["set"].items():
                    if k in ("rpm", "speed", "coolant", "throttle", "voltage", "maf", "stft", "ltft"):
                        state[k] = float(v)
        if "add_dtc" in data:
            code = str(data["add_dtc"]).strip().upper()
            with state_lock:
                if code and code not in state["dtcs"]:
                    state["dtcs"].append(code)
        if "remove_dtc" in data:
            code = str(data["remove_dtc"]).strip().upper()
            with state_lock:
                if code in state["dtcs"]:
                    state["dtcs"].remove(code)
        if data.get("clear_dtcs"):
            with state_lock:
                state["dtcs"].clear()
        if data.get("clear_logs"):
            with state_lock:
                hex_logs.clear()

        self._send_json({"ok": True})


def main() -> None:
    threading.Thread(target=obd_server_loop, daemon=True).start()
    httpd = ThreadingHTTPServer((WEB_HOST, WEB_PORT), DashboardHandler)
    httpd.daemon_threads = True
    print("=================================================================")
    print(f"[SIL-CAR] Bang dieu khien O to Ao: http://localhost:{WEB_PORT}")
    print(f"[ELM327 ] Cong OBD-II TCP Socket : tcp://localhost:{OBD_PORT}")
    print("=================================================================")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[SIL-CAR] Da dung mo phong.")


if __name__ == "__main__":
    main()