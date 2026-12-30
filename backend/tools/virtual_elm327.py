import random
import socket
import threading

HOST = "0.0.0.0"
PORT = 35000

# Trạng thái động cơ ảo (có thể đổi trực tiếp bằng lệnh trên terminal)
state = {
    "rpm": 850,          # vòng/phút
    "speed": 0,          # km/h (chỉnh > 0 để test khóa Safety Interlock)
    "coolant": 90,       # độ C
    "maf": 3.4,          # g/s
    "stft": 8.5,         # %
    "ltft": 15.6,        # %
    "voltage": 14.1,     # V
    "throttle": 15.0,    # %
    "dtcs": ["P0171", "P0300"],
}


def encode_dtc(code: str) -> str:
    prefix_map = {"P": 0, "C": 1, "B": 2, "U": 3}
    code = code.strip().upper()
    if len(code) != 5 or code[0] not in prefix_map:
        return "00 00"
    first_byte = (prefix_map[code[0]] << 6) | (int(code[1], 16) << 4) | int(code[2], 16)
    second_byte = (int(code[3], 16) << 4) | int(code[4], 16)
    return f"{first_byte:02X} {second_byte:02X}"


def handle_obd_command(cmd: str) -> str:
    c = cmd.strip().upper().replace(" ", "")
    if not c:
        return ""
    if c == "ATZ":
        return "ELM327 v1.5"
    if c.startswith("AT"):
        if c == "ATRV":
            v = state["voltage"] + random.uniform(-0.1, 0.1)
            return f"{v:.1f}V"
        return "OK"

    if c == "0100":
        return "41 00 BE 3E B8 11"
    if c == "0105":  # Coolant Temp: A - 40
        temp = max(-40, min(215, int(state["coolant"] + random.uniform(-1, 1))))
        return f"41 05 {temp + 40:02X}"
    if c == "0106":  # STFT: (A - 128) * 100 / 128
        val = int(round((state["stft"] + random.uniform(-0.8, 0.8)) * 128 / 100 + 128))
        val = max(0, min(255, val))
        return f"41 06 {val:02X}"
    if c == "0107":  # LTFT: (A - 128) * 100 / 128
        val = int(round(state["ltft"] * 128 / 100 + 128))
        val = max(0, min(255, val))
        return f"41 07 {val:02X}"
    if c == "010C":  # RPM: (256*A + B) / 4
        rpm = max(0, int(state["rpm"] + random.uniform(-25, 25)))
        raw = rpm * 4
        return f"41 0C {(raw >> 8) & 0xFF:02X} {raw & 0xFF:02X}"
    if c == "010D":  # Speed: A (km/h)
        spd = max(0, min(255, int(state["speed"])))
        return f"41 0D {spd:02X}"
    if c == "0110":  # MAF: (256*A + B) / 100
        maf = max(0.0, state["maf"] + random.uniform(-0.15, 0.15))
        raw = int(round(maf * 100))
        return f"41 10 {(raw >> 8) & 0xFF:02X} {raw & 0xFF:02X}"
    if c == "0111":  # Throttle: A * 100 / 255
        raw = max(0, min(255, int(round(state["throttle"] * 255 / 100))))
        return f"41 11 {raw:02X}"
    if c == "0142":  # Control Module Voltage: (256*A + B) / 1000
        raw = int(round((state["voltage"] + random.uniform(-0.05, 0.05)) * 1000))
        return f"41 42 {(raw >> 8) & 0xFF:02X} {raw & 0xFF:02X}"
    if c == "03":    # Read Stored DTCs
        if not state["dtcs"]:
            return "43 00 00"
        hex_codes = " ".join(encode_dtc(code) for code in state["dtcs"])
        return f"43 {hex_codes}"
    if c == "04":    # Clear DTCs
        state["dtcs"].clear()
        return "44"

    return "NO DATA"


def client_worker(conn: socket.socket, addr):
    print(f"[ELM327-EMU] Client kết nối: {addr}")
    buffer = ""
    try:
        while True:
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
                payload = f"{resp}\r\r>"
                conn.sendall(payload.encode("ascii"))
    finally:
        conn.close()
        print(f"[ELM327-EMU] Client ngắt kết nối: {addr}")


def interactive_console():
    print("Lệnh điều khiển nhanh: rpm 2500 | speed 40 | coolant 112 | fault P0420 | clear | status")
    while True:
        try:
            line = input("ECU> ").strip()
        except EOFError:
            break
        parts = line.split()
        if not parts:
            continue
        cmd = parts[0].lower()
        if cmd in ("rpm", "speed", "coolant") and len(parts) == 2:
            state[cmd] = float(parts[1])
            print(f"Đã đặt {cmd} = {state[cmd]}")
        elif cmd == "fault" and len(parts) == 2:
            code = parts[1].upper()
            if code not in state["dtcs"]:
                state["dtcs"].append(code)
            print(f"Danh sách DTC hiện tại: {state['dtcs']}")
        elif cmd == "clear":
            state["dtcs"].clear()
            print("Đã xóa toàn bộ DTC trong ECU ảo.")
        elif cmd == "status":
            print(state)


def main():
    threading.Thread(target=interactive_console, daemon=True).start()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((HOST, PORT))
        srv.listen(5)
        print(f"[ELM327-EMU] Đang chạy giả lập ELM327 v1.5 tại tcp://{HOST}:{PORT}")
        while True:
            conn, addr = srv.accept()
            threading.Thread(target=client_worker, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    main()