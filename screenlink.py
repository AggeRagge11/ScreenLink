import io
import secrets
import socket
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox

import mss
from PIL import Image
import qrcode
from flask import Flask, Response, abort
from werkzeug.serving import make_server

APP_NAME = "ScreenLink"
PORT = 8765
FPS = 12
JPEG_QUALITY = 65
MAX_WIDTH = 1440

app = Flask(__name__)
state_lock = threading.Lock()
latest_frame = None
running = False
access_token = secrets.token_urlsafe(18)

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">
<meta name="apple-mobile-web-app-capable" content="yes">
<title>ScreenLink</title>
<style>
html,body{margin:0;width:100%;height:100%;background:#101510;color:#e8eee6;font-family:Arial,sans-serif}
body{display:flex;flex-direction:column;align-items:center;justify-content:center}
header{padding:12px;color:#c7d4c2;font-size:14px}
img{display:block;width:100%;height:auto;max-height:calc(100vh - 54px);object-fit:contain}
.note{font-size:12px;color:#9eaa99;padding:8px}
</style>
</head>
<body>
<header>SCREENLINK · LIVE PC SCREEN</header>
<img src="/stream/TOKEN" alt="Waiting for the PC screen…">
<div class="note">Keep this page open while ScreenLink is running.</div>
</body></html>"""

@app.get("/")
def index():
    return PAGE.replace("TOKEN", access_token)

@app.get("/stream/<token>")
def stream(token):
    if not secrets.compare_digest(token, access_token):
        abort(404)

    def generate():
        boundary = b"--frame"
        while True:
            with state_lock:
                frame = latest_frame
                active = running
            if frame is not None:
                yield boundary + b"\r\nContent-Type: image/jpeg\r\nContent-Length: " + str(len(frame)).encode() + b"\r\n\r\n" + frame + b"\r\n"
            elif not active:
                time.sleep(0.25)
            else:
                time.sleep(0.05)
            time.sleep(1 / FPS)
    return Response(generate(), mimetype="multipart/x-mixed-replace; boundary=frame",
                    headers={"Cache-Control": "no-store, no-cache, must-revalidate"})

def get_lan_ip():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("192.0.2.1", 80))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()

class ScreenLink:
    def __init__(self, root):
        self.root = root
        self.root.title("ScreenLink")
        self.root.geometry("480x620")
        self.root.resizable(False, False)
        self.server = None
        self.server_thread = None
        self.capture_thread = None
        self.stop_event = threading.Event()
        self.qr_photo = None

        style = ttk.Style()
        style.configure("Title.TLabel", font=("Segoe UI", 22, "bold"))
        style.configure("Info.TLabel", font=("Segoe UI", 10))
        style.configure("Action.TButton", font=("Segoe UI", 11), padding=9)

        outer = ttk.Frame(root, padding=22)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="ScreenLink", style="Title.TLabel").pack(pady=(0, 4))
        ttk.Label(outer, text="Mirror your Windows screen to your iPhone.", style="Info.TLabel").pack(pady=(0, 16))

        self.status = tk.StringVar(value="Not sharing")
        ttk.Label(outer, textvariable=self.status, font=("Segoe UI", 11, "bold")).pack(pady=5)

        self.qr_label = ttk.Label(outer, text="Start sharing to generate your QR code.")
        self.qr_label.pack(pady=12)

        self.url_var = tk.StringVar(value="")
        self.url_entry = ttk.Entry(outer, textvariable=self.url_var, width=48, state="readonly", justify="center")
        self.url_entry.pack(pady=5)

        buttons = ttk.Frame(outer)
        buttons.pack(pady=12)
        self.start_button = ttk.Button(buttons, text="Start sharing", style="Action.TButton", command=self.start)
        self.start_button.pack(side="left", padx=5)
        self.stop_button = ttk.Button(buttons, text="Stop", style="Action.TButton", command=self.stop, state="disabled")
        self.stop_button.pack(side="left", padx=5)

        ttk.Separator(outer).pack(fill="x", pady=15)
        instructions = (
            "HOW TO CONNECT\n"
            "1. Connect your iPhone and PC to the same Wi-Fi.\n"
            "2. Press Start sharing.\n"
            "3. Scan the QR code with your iPhone camera.\n"
            "4. Tap the link that appears. It opens in Safari.\n\n"
            "NOTES\n"
            "• This only displays your screen; it cannot control your PC.\n"
            "• Keep this window open while sharing.\n"
            "• Windows Firewall may ask for permission. Allow access on\n"
            "  private networks only.\n"
            "• Anyone with the QR/link on your Wi-Fi can view the screen.\n"
            "• Stop sharing before closing this app."
        )
        ttk.Label(outer, text=instructions, justify="left", style="Info.TLabel").pack(anchor="w", pady=5)

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def start(self):
        global running, access_token
        if self.server is not None:
            return
        access_token = secrets.token_urlsafe(18)
        ip = get_lan_ip()
        if ip == "127.0.0.1":
            messagebox.showerror("Network not found", "Could not detect your Wi-Fi network. Connect your PC to Wi-Fi or Ethernet and try again.")
            return
        url = f"http://{ip}:{PORT}/"
        try:
            self.server = make_server("0.0.0.0", PORT, app, threaded=True)
        except OSError as exc:
            self.server = None
            messagebox.showerror("Could not start", f"Port {PORT} may already be in use.\n\n{exc}")
            return

        self.stop_event.clear()
        with state_lock:
            running = True
        self.server_thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.server_thread.start()
        self.capture_thread = threading.Thread(target=self.capture_loop, daemon=True)
        self.capture_thread.start()

        self.url_var.set(url)
        qr = qrcode.QRCode(box_size=6, border=2)
        qr.add_data(url)
        qr.make(fit=True)
        image = qr.make_image(fill_color="#172318", back_color="#f1f3ed").convert("RGB")
        image.thumbnail((260, 260))
        from PIL import ImageTk
        self.qr_photo = ImageTk.PhotoImage(image)
        self.qr_label.configure(image=self.qr_photo, text="")
        self.status.set("LIVE · Scan the QR code with your iPhone")
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")

    def capture_loop(self):
        global latest_frame
        try:
            with mss.mss() as sct:
                monitor = sct.monitors[1]
                while not self.stop_event.is_set():
                    shot = sct.grab(monitor)
                    image = Image.frombytes("RGB", shot.size, shot.rgb)
                    if image.width > MAX_WIDTH:
                        new_height = int(image.height * MAX_WIDTH / image.width)
                        image = image.resize((MAX_WIDTH, new_height), Image.Resampling.LANCZOS)
                    buffer = io.BytesIO()
                    image.save(buffer, format="JPEG", quality=JPEG_QUALITY, optimize=True)
                    with state_lock:
                        latest_frame = buffer.getvalue()
                    time.sleep(1 / FPS)
        except Exception as exc:
            self.root.after(0, lambda: messagebox.showerror("Screen capture error", str(exc)))
            self.root.after(0, self.stop)

    def stop(self):
        global running, latest_frame
        self.stop_event.set()
        with state_lock:
            running = False
            latest_frame = None
        if self.server is not None:
            try:
                self.server.shutdown()
                self.server.server_close()
            except Exception:
                pass
            self.server = None
        self.status.set("Not sharing")
        self.url_var.set("")
        self.qr_photo = None
        self.qr_label.configure(image="", text="Start sharing to generate your QR code.")
        self.start_button.configure(state="normal")
        self.stop_button.configure(state="disabled")

    def on_close(self):
        self.stop()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    ScreenLink(root)
    root.mainloop()
