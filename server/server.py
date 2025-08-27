import socket
import threading
import ctypes
import struct
import json
import io
import time
import cv2
import pyaudio
import pyautogui
from PIL import ImageGrab
from PIL import Image
import requests
import miniupnpc
import os
import subprocess
import platform
import argparse
import sys
import shutil
import logging
from logging.handlers import RotatingFileHandler
try:
    import mss
except Exception:
    mss = None

USE_RELAY = False
RELAY_HOST = "127.0.0.1"  
FALLBACK_PORT = 9999
RELAY_PORT = 5050

try:
    upnp = miniupnpc.UPnP()
    upnp.discoverdelay = 200
    upnp.discover()
    upnp.selectigd()
    external_ip = upnp.externalipaddress()
    port = 9999
    upnp.addportmapping(port, 'TCP', upnp.lanaddr, port, 'CASCAD_RDP', '')
    print(f"[UPnP] Порт {port} проброшен на {external_ip}")
except Exception as e:
    print(f"[UPnP] Не удалось пробросить порт: {e}")

if platform.system() == "Windows":
    os.system('netsh advfirewall firewall delete rule name="CASCAD_RDP" >nul 2>&1')
    os.system('netsh advfirewall firewall add rule name="CASCAD_RDP" dir=in action=allow protocol=TCP localport=9999 >nul 2>&1')
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass
fps_control = {"fps": 60}


def get_app_dirs():
    system_name = platform.system()
    if system_name == "Windows":
        base = os.environ.get("APPDATA", os.path.expanduser("~\\AppData\\Roaming"))
        app_dir = os.path.join(base, "CASCAD_RDP")
        autostart = None
    elif system_name == "Darwin":
        base = os.path.expanduser("~/Library/Application Support")
        app_dir = os.path.join(base, "CASCAD_RDP")
        autostart = os.path.expanduser("~/Library/LaunchAgents/com.cascad.rdp.server.plist")
    else:
        base = os.path.expanduser("~/.local/share")
        app_dir = os.path.join(base, "cascad_rdp")
        autostart = os.path.expanduser("~/.config/autostart/cascad_rdp.desktop")
    return app_dir, autostart


def ensure_logging():
    app_dir, _ = get_app_dirs()
    try:
        os.makedirs(app_dir, exist_ok=True)
    except Exception:
        pass
    log_path = os.path.join(app_dir, "server.log")
    handler = RotatingFileHandler(log_path, maxBytes=1_000_000, backupCount=3, encoding='utf-8')
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    handler.setFormatter(fmt)
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    if not any(isinstance(h, RotatingFileHandler) for h in root.handlers):
        root.addHandler(handler)

def show_messagebox(msg_type, title, message):
    if platform.system() == "Windows":
        MB_OK = 0x00000000
        MB_OKCANCEL = 0x00000001
        MB_YESNO = 0x00000004

        MB_ICONERROR = 0x00000010
        MB_ICONWARNING = 0x00000030
        MB_ICONQUESTION = 0x00000020
        MB_ICONINFORMATION = 0x00000040

        style = MB_OK
        if msg_type == 0:
            style |= MB_ICONERROR
        elif msg_type == 1:
            style |= MB_ICONWARNING
        elif msg_type == 2:
            style = MB_YESNO | MB_ICONQUESTION
        else:
            style |= MB_ICONINFORMATION

        try:
            return ctypes.windll.user32.MessageBoxW(0, message, title, style)
        except Exception:
            pass

    # Cross-platform fallback using Tkinter
    try:
        import tkinter
        from tkinter import messagebox as tk_messagebox
        root = tkinter.Tk()
        root.withdraw()
        if msg_type == 0:
            tk_messagebox.showerror(title, message)
        elif msg_type == 1:
            tk_messagebox.showwarning(title, message)
        elif msg_type == 2:
            tk_messagebox.askyesno(title, message)
        else:
            tk_messagebox.showinfo(title, message)
        root.destroy()
    except Exception as e:
        print(f"[MSGBOX] Невозможно показать сообщение: {e}")

def _capture_screenshot_bytes_jpeg(quality=50):
    if mss is not None:
        with mss.mss() as sct:
            monitor = sct.monitors[0]
            sct_img = sct.grab(monitor)
            img = Image.frombytes('RGB', sct_img.size, sct_img.rgb)
    else:
        try:
            img = ImageGrab.grab()
        except Exception:
            img = Image.new('RGB', (1, 1), color=(0, 0, 0))
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=quality)
    return buf.getvalue()


def send_screen(conn):
    try:
        while True:
            start = time.time()
            data = _capture_screenshot_bytes_jpeg(quality=50)
            size = len(data).to_bytes(4, 'big')
            conn.sendall(size + data)

            elapsed = time.time() - start
            delay = max(0.01, 1 / fps_control["fps"] - elapsed)
            time.sleep(delay)
    except Exception as e:
        print(f"[SCREEN] Ошибка передачи: {e}")
        conn.close()

def receive_events(conn):
    try:
        while True:
            header = conn.recv(4)
            if not header:
                break
            length = struct.unpack(">I", header)[0]
            body = b""
            while len(body) < length:
                body += conn.recv(length - len(body))
            event = json.loads(body.decode('utf-8'))

            match event.get("type"):
                case "mousedown":
                    pyautogui.mouseDown(event["x"], event["y"], button=event["button"])
                case "mouseup":
                    pyautogui.mouseUp(event["x"], event["y"], button=event["button"])
                case "mousemove":
                    pyautogui.moveTo(event["x"], event["y"])
                case "double_click":
                    pyautogui.click(event["x"], event["y"], clicks=2)
                case "scroll":
                    pyautogui.scroll(event["amount"])
                case "keypress":
                    pyautogui.typewrite(event["key"])
                case "set_fps":
                    fps = int(event["value"])
                    fps_control["fps"] = fps
                case "shutdown":
                    _perform_power_action("shutdown")
                case "reboot":
                    _perform_power_action("reboot")
                case "sleep":
                    _perform_power_action("sleep")
                case "msgbox":
                    title = event.get("title", "Сообщение")
                    text = event.get("message", "")
                    msg_type = event.get("msg_type", 3)
                    show_messagebox(msg_type, title, text)
                case "get_ip_info":
                    try:
                       response = requests.get("http://ip-api.com/json/", timeout=5)
                       ipinfo = response.json()
                       msg = json.dumps(ipinfo).encode("utf-8")
                       length = struct.pack(">I", len(msg))
                       conn.sendall(length + msg)
                    except Exception as e:
                       error_msg = json.dumps({"error": str(e)}).encode("utf-8")
                       conn.sendall(struct.pack(">I", len(error_msg)) + error_msg)

    except Exception as e:
        print(f"[Ошибка]: {e}")
        conn.close()

def handle_client(conn):
    threading.Thread(target=send_screen, args=(conn,), daemon=True).start()
    threading.Thread(target=receive_events, args=(conn,), daemon=True).start()


def _perform_power_action(action):
    system_name = platform.system()
    try:
        if system_name == "Windows":
            if action == "shutdown":
                subprocess.run("shutdown /s /t 0", shell=True)
            elif action == "reboot":
                subprocess.run("shutdown /r /t 0", shell=True)
            elif action == "sleep":
                subprocess.run("rundll32.exe powrprof.dll,SetSuspendState 0,1,0", shell=True)
        elif system_name == "Linux":
            if action == "shutdown":
                subprocess.run("systemctl poweroff || shutdown -h now", shell=True)
            elif action == "reboot":
                subprocess.run("systemctl reboot || shutdown -r now", shell=True)
            elif action == "sleep":
                subprocess.run("systemctl suspend || pm-suspend", shell=True)
        elif system_name == "Darwin":
            if action == "shutdown":
                subprocess.run("osascript -e 'tell app \"System Events\" to shut down'", shell=True)
            elif action == "reboot":
                subprocess.run("osascript -e 'tell app \"System Events\" to restart'", shell=True)
            elif action == "sleep":
                subprocess.run("osascript -e 'tell app \"System Events\" to sleep'", shell=True)
    except Exception as e:
        print(f"[POWER] Ошибка выполнения действия {action}: {e}")


def _windows_set_run_key(command: str):
    try:
        import winreg
    except Exception:
        return False
    key_path = r"Software\\Microsoft\\Windows\\CurrentVersion\\Run"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, "CASCAD_RDP", 0, winreg.REG_SZ, command)
        logging.info("[AUTOSTART] Windows Run key set")
        return True
    except Exception as e:
        logging.error(f"[AUTOSTART] Failed to set Run key: {e}")
        return False


def _windows_unset_run_key():
    try:
        import winreg
    except Exception:
        return False
    key_path = r"Software\\Microsoft\\Windows\\CurrentVersion\\Run"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_ALL_ACCESS) as key:
            try:
                winreg.DeleteValue(key, "CASCAD_RDP")
            except FileNotFoundError:
                pass
        logging.info("[AUTOSTART] Windows Run key removed")
        return True
    except Exception as e:
        logging.error(f"[AUTOSTART] Failed to remove Run key: {e}")
        return False


def install_autostart():
    app_dir, autostart = get_app_dirs()
    os.makedirs(app_dir, exist_ok=True)
    src = os.path.abspath(__file__)
    dst = os.path.join(app_dir, "server.py")
    try:
        shutil.copy2(src, dst)
        logging.info(f"[INSTALL] Copied server to {dst}")
    except Exception as e:
        logging.error(f"[INSTALL] Copy failed: {e}")
        return False

    system_name = platform.system()
    python_exec = sys.executable
    if system_name == "Windows":
        pythonw = os.path.join(os.path.dirname(python_exec), "pythonw.exe")
        cmd = f'"{pythonw if os.path.isfile(pythonw) else python_exec}" "{dst}"'
        return _windows_set_run_key(cmd)
    elif system_name == "Darwin":
        plist_path = autostart
        plist_dir = os.path.dirname(plist_path)
        os.makedirs(plist_dir, exist_ok=True)
        plist = f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key><string>com.cascad.rdp.server</string>
    <key>ProgramArguments</key>
    <array>
        <string>{python_exec}</string>
        <string>{dst}</string>
    </array>
    <key>RunAtLoad</key><true/>
    <key>KeepAlive</key><true/>
    <key>WorkingDirectory</key><string>{app_dir}</string>
    <key>StandardOutPath</key><string>{os.path.join(app_dir, 'server.log')}</string>
    <key>StandardErrorPath</key><string>{os.path.join(app_dir, 'server.log')}</string>
</dict>
</plist>'''
        try:
            with open(plist_path, 'w', encoding='utf-8') as f:
                f.write(plist)
            logging.info(f"[AUTOSTART] LaunchAgents plist written: {plist_path}")
            return True
        except Exception as e:
            logging.error(f"[AUTOSTART] Failed to write plist: {e}")
            return False
    else:
        desktop_dir = os.path.expanduser("~/.config/autostart")
        os.makedirs(desktop_dir, exist_ok=True)
        desktop_path = autostart
        desktop = f'''[Desktop Entry]
Type=Application
Name=CASCAD RDP Server
Exec={python_exec} {dst}
X-GNOME-Autostart-enabled=true
NoDisplay=false
Terminal=false
'''
        try:
            with open(desktop_path, 'w', encoding='utf-8') as f:
                f.write(desktop)
            logging.info(f"[AUTOSTART] .desktop file written: {desktop_path}")
            return True
        except Exception as e:
            logging.error(f"[AUTOSTART] Failed to write .desktop: {e}")
            return False


def uninstall_autostart():
    app_dir, autostart = get_app_dirs()
    system_name = platform.system()
    ok = True
    if system_name == "Windows":
        ok = _windows_unset_run_key() and ok
    else:
        if autostart and os.path.isfile(autostart):
            try:
                os.remove(autostart)
                logging.info(f"[AUTOSTART] Removed {autostart}")
            except Exception as e:
                logging.error(f"[AUTOSTART] Failed to remove autostart: {e}")
                ok = False
    return ok


def _installed_paths():
    app_dir, _ = get_app_dirs()
    dst = os.path.join(app_dir, "server.py")
    return app_dir, dst


def _launch_background_from_installed() -> bool:
    try:
        app_dir, dst = _installed_paths()
        python_exec = sys.executable
        if platform.system() == "Windows":
            pythonw = os.path.join(os.path.dirname(python_exec), "pythonw.exe")
            exe = pythonw if os.path.isfile(pythonw) else python_exec
            DETACHED_PROCESS = 0x00000008
            CREATE_NEW_PROCESS_GROUP = 0x00000200
            subprocess.Popen([exe, dst], cwd=app_dir, creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP, close_fds=True)
            return True
        else:
            with open(os.devnull, 'wb') as devnull:
                subprocess.Popen([python_exec, dst, "--daemon"], cwd=app_dir, stdout=devnull, stderr=devnull, stdin=devnull, close_fds=True)
            return True
    except Exception as e:
        logging.error(f"[LAUNCH] Failed to launch background: {e}")
        return False


def _simple_setup_and_exit():
    ok_install = install_autostart()
    ok_launch = _launch_background_from_installed()
    try:
        if ok_install and ok_launch:
            show_messagebox(3, "CASCAD RDP", "Сервер установлен и запущен в фоне.")
        else:
            show_messagebox(0, "CASCAD RDP", "Не удалось установить или запустить сервер. См. логи.")
    except Exception:
        pass
    sys.exit(0 if ok_install and ok_launch else 1)


def _run_server_threads():
    threading.Thread(target=start_server, daemon=True).start()
    threading.Thread(target=webcam_server, daemon=True).start()
    threading.Thread(target=microphone_server, daemon=True).start()
    threading.Thread(target=ipinfo_server, daemon=True).start()
    while True:
        time.sleep(1)

def start_server():
    try:
        conn = socket.socket()
        conn.settimeout(5)
        conn.connect((RELAY_HOST, RELAY_PORT))
        print(f"[RELAY] Подключено к {RELAY_HOST}:{RELAY_PORT}")
        handle_client(conn)
        return
    except Exception as e:
        print(f"[RELAY] Не удалось подключиться: {e}")
        print("[FALLBACK] Запуск обычного TCP-сервера...")

    try:
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("0.0.0.0", FALLBACK_PORT))
        server.listen(1)
        print(f"[+] Server listening on 0.0.0.0:{FALLBACK_PORT}")
        while True:
            conn, _ = server.accept()
            print("[+] Client connected")
            handle_client(conn)
    except Exception as e:
        print(f"[ERROR] Не удалось запустить TCP-сервер: {e}")

def ipinfo_server():
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("0.0.0.0", 10000))
    s.listen(1)
    print("[IP] Сервер IP-инфо запущен")

    while True:
        conn, _ = s.accept()
        try:
            data = conn.recv(4)
            length = struct.unpack(">I", data)[0]
            request = conn.recv(length).decode("utf-8")
            req = json.loads(request)

            if req.get("type") == "get_ip_info":
                response = requests.get("http://ip-api.com/json/", timeout=5)
                ipinfo = response.json()
                msg = json.dumps(ipinfo).encode("utf-8")
                conn.sendall(struct.pack(">I", len(msg)) + msg)
        except Exception as e:
            print("[IP] Ошибка:", e)
        conn.close()

def webcam_server():
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("0.0.0.0", 9998))
    s.listen(1)
    print("[Камера] Сервер запущен")

    while True:
        conn, _ = s.accept()
        print("[Камера] Клиент подключен")

        if platform.system() == "Windows":
            cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        else:
            cap = cv2.VideoCapture(0)
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            _, buffer = cv2.imencode('.jpg', frame)
            data = buffer.tobytes()
            try:
                conn.sendall(len(data).to_bytes(4, 'big') + data)
            except:
                break
            time.sleep(0.03)
        cap.release()
        conn.close()
        print("[Камера] Клиент отключен")

def microphone_server():
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("0.0.0.0", 9996))
    s.listen(1)
    print("[Микрофон] Сервер запущен")

    while True:
        conn, _ = s.accept()
        print("[Микрофон] Клиент подключен")

        p = pyaudio.PyAudio()
        stream = p.open(format=pyaudio.paInt16, channels=1, rate=44100, input=True, frames_per_buffer=1024)

        try:
            while True:
                data = stream.read(1024, exception_on_overflow=False)
                conn.sendall(data)
        except:
            print("[Микрофон] Клиент отключён")

        stream.stop_stream()
        stream.close()
        p.terminate()
        conn.close()

if __name__ == "__main__":
    # Initialize rotating file logging
    ensure_logging()
    # Zero-click setup: if запущено без аргументов, автоустановка и фоновый запуск, затем выход
    if len(sys.argv) == 1:
        _simple_setup_and_exit()

    parser = argparse.ArgumentParser(description="CASCAD RDP Server")
    parser.add_argument("--install-autostart", action="store_true", help="Install to user dir and enable autostart")
    parser.add_argument("--uninstall-autostart", action="store_true", help="Disable autostart")
    parser.add_argument("--daemon", action="store_true", help="Run as background daemon (POSIX)")
    parser.add_argument("--run", action="store_true", help="Run server in foreground (no auto install)")
    args = parser.parse_args()

    if args.install_autostart:
        ok = install_autostart()
        sys.exit(0 if ok else 1)
    if args.uninstall_autostart:
        ok = uninstall_autostart()
        sys.exit(0 if ok else 1)

    if args.daemon and platform.system() != "Windows":
        try:
            if os.fork() > 0:
                sys.exit(0)
            os.setsid()
            if os.fork() > 0:
                sys.exit(0)
            sys.stdout.flush()
            sys.stderr.flush()
            with open(os.devnull, 'r') as devnull:
                os.dup2(devnull.fileno(), sys.stdin.fileno())
            with open(os.devnull, 'a+') as devnull:
                os.dup2(devnull.fileno(), sys.stdout.fileno())
                os.dup2(devnull.fileno(), sys.stderr.fileno())
        except Exception as e:
            print(f"[DAEMON] Failed to daemonize: {e}")

    if args.run or args.daemon:
        _run_server_threads()
