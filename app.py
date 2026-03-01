import base64
import io
import os
from pathlib import Path

from flask import Flask, request, send_from_directory

try:
    import win32print
    import win32ui
    from PIL import Image, ImageDraw, ImageFont, ImageWin
except ImportError:
    win32print = win32ui = Image = ImageDraw = ImageFont = ImageWin = None

app = Flask(__name__)
BASE = Path(__file__).resolve().parent


@app.after_request
def _cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return resp


def find_ql700():
    if win32print is None:
        raise RuntimeError("Install pywin32: pip install pywin32")
    flags = win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
    for (_, _, name, _) in win32print.EnumPrinters(flags):
        if "QL-700" in (name or ""):
            return name
    raise RuntimeError("No Brother QL-700 printer found. Install the driver first.")


def print_image_to_ql700(img: Image.Image) -> None:
    if win32print is None or win32ui is None or ImageWin is None:
        raise RuntimeError("Install pywin32 and Pillow: pip install pywin32 Pillow")
    printer_name = find_ql700()
    img = img.convert("RGB")
    hdc = win32ui.CreateDC()
    hdc.CreatePrinterDC(printer_name)
    hdc.StartDoc("Label")
    hdc.StartPage()
    page_w = hdc.GetDeviceCaps(8)
    page_h = hdc.GetDeviceCaps(10)
    dib = ImageWin.Dib(img)
    dib.draw(hdc.GetHandleOutput(), (0, 0, page_w, page_h))
    hdc.EndPage()
    hdc.EndDoc()
    hdc.DeleteDC()


@app.route("/")
def index():
    # Backend only: don't serve the form. The page is at 002413.xyz
    return "Backend only. Use 002413.xyz to print.", 404, {"Content-Type": "text/plain; charset=utf-8"}


@app.route("/api/print", methods=["OPTIONS"])
def api_print_options():
    resp = app.make_response(("", 204))
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Methods"] = "POST, OPTIONS"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    resp.headers["Access-Control-Max-Age"] = "86400"
    return resp


@app.route("/api/print", methods=["POST"])
def api_print():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    urgency = (data.get("urgency") or "").strip().lower()
    date_str = (data.get("date") or "").strip()
    if not text:
        return "No text provided.", 400
    if urgency not in ("low", "medium", "high"):
        urgency = "medium"
    # Format date for display (YYYY-MM-DD -> MM/DD/YYYY); accept any 10-char date-like string
    if date_str:
        try:
            from datetime import datetime
            s = date_str.strip()[:10]
            parsed = datetime.strptime(s, "%Y-%m-%d")
            date_display = parsed.strftime("%d/%m/%Y")
        except (ValueError, TypeError):
            date_display = ""
    else:
        date_display = ""

    # Build a simple label image: 696×271 (62×29 mm), centered text
    w, h = 696, 271
    img = Image.new("RGB", (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Fonts: TASK label, main text, urgency text
    try:
        font_task = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 36)
        font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 82)
        font_urgency = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 32)
    except OSError:
        try:
            font_task = ImageFont.truetype("arial.ttf", 36)
            font = ImageFont.truetype("arial.ttf", 82)
            font_urgency = ImageFont.truetype("arial.ttf", 32)
        except OSError:
            font_task = font = font_urgency = ImageFont.load_default()

    # "TASK" label on top, a bit higher
    task_label = "TASK"
    bbox_s = draw.textbbox((0, 0), task_label, font=font_task)
    tw_s = bbox_s[2] - bbox_s[0]
    draw.text(((w - tw_s) // 2, 0), task_label, fill=(0, 0, 0), font=font_task)

    # Line between TASK and main text (full width)
    line_y = 44
    draw.line([(0, line_y), (w, line_y)], fill=(0, 0, 0), width=2)

    # Wrap long text into a few lines and center
    max_chars = 18
    words = text.split()
    lines = []
    current = []
    length = 0
    for word in words:
        if length + len(word) + len(current) <= max_chars:
            current.append(word)
            length += len(word)
        else:
            if current:
                lines.append(" ".join(current))
            current = [word]
            length = len(word)
    if current:
        lines.append(" ".join(current))
    lines = lines[:4]  # max 4 lines

    # Main text: bigger, positioned further up (below "TASK")
    line_height = 64
    total_h = len(lines) * line_height
    y0 = 48  # start higher so block is further up
    for i, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=font)
        tw = bbox[2] - bbox[0]
        x = (w - tw) // 2
        y = y0 + i * line_height
        draw.text((x, y), line, fill=(0, 0, 0), font=font)

    # Line under the big text (more space below big text)
    main_bottom = y0 + len(lines) * line_height
    line2_y = main_bottom + 36
    draw.line([(0, line2_y), (w, line2_y)], fill=(0, 0, 0), width=2)

    # Urgency and date beneath the line (ASCII separator so printer/font never fails)
    urgency_part = f"Urgency: {urgency.capitalize()}"
    if date_display:
        urgency_text = f"{urgency_part} - {date_display}"
    else:
        urgency_text = urgency_part
    bbox_u = draw.textbbox((0, 0), urgency_text, font=font_urgency)
    tw_u = bbox_u[2] - bbox_u[0]
    urgency_y = line2_y + 18
    draw.text(((w - tw_u) // 2, urgency_y), urgency_text, fill=(0, 0, 0), font=font_urgency)

    # Rotate so text runs along the tape (portrait)
    img = img.rotate(-90, expand=True)

    try:
        print_image_to_ql700(img)
        return "", 204
    except Exception as e:
        return str(e), 500


def _local_ip():
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return None


def _open_browser(url: str, delay: float = 1.5) -> None:
    import subprocess
    import threading
    import time
    import webbrowser

    def _open():
        time.sleep(delay)
        chrome_paths = [
            os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
        ]
        for path in chrome_paths:
            if path and os.path.isfile(path):
                try:
                    subprocess.Popen([path, url])
                    return
                except Exception:
                    pass
        webbrowser.open(url)
    threading.Thread(target=_open, daemon=True).start()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "3000"))
    ip = _local_ip()
    url = f"http://localhost:{port}"
    print(f"House Printer: {url}")
    if ip:
        print(f"On your network: http://{ip}:{port}")
    _open_browser(url)
    app.run(host="0.0.0.0", port=port)
