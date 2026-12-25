"""StreamHype: press a key (or tap your phone) and a hype banner + sound plays on your stream.

    python streamhype.py                        uses config.json next to this file
    python streamhype.py --config my.json       use another config
    python streamhype.py --phone                also serve the button panel to your phone (same Wi-Fi)

OBS: add a Browser source with the URL  http://localhost:8777/overlay  (1920 x 1080).
Button panel:                            http://localhost:8777/

Only the Python standard library is used. Global hotkeys use Windows' RegisterHotKey
(the same system OBS uses); on macOS/Linux the button panel still works.
"""
import argparse, json, os, queue, socket, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
CFG, MOMENTS = {}, {}
SOUNDS_DIRS = []                      # config folder's sounds/ first, then the built-in sounds/

clients, clients_lock = [], threading.Lock()
fight = {"on": False, "timer": None}


def log(text):
    print(f"[{time.strftime('%H:%M:%S')}] {text}", flush=True)


def broadcast(msg):
    data = json.dumps(msg)
    with clients_lock:
        for q in list(clients):
            q.put(data)


def set_fight(on):
    if fight["timer"]:
        fight["timer"].cancel()
        fight["timer"] = None
    fight["on"] = on
    secs = CFG.get("fight", {}).get("auto_off_seconds", 90)
    if on and secs:
        fight["timer"] = threading.Timer(secs, lambda: set_fight(False))
        fight["timer"].daemon = True
        fight["timer"].start()
    broadcast({"type": "fight", "on": on})
    log(f"fight mode {'ON' if on else 'off'}")


def fire(mid):
    m = MOMENTS.get(mid)
    if not m:
        return False
    kind = m.get("type", "moment")
    if kind == "fight":
        set_fight(not fight["on"])
    elif kind == "stop":
        set_fight(False)
        broadcast({"type": "stop"})
        log("stop all")
    else:
        broadcast({"type": "moment", "moment": m})
        log(m.get("label", mid))
    return True


# ---------------------------------------------------------------- web server
PAGES = {"/": "panel.html", "/panel": "panel.html", "/overlay": "overlay.html"}
TYPES = {".html": "text/html; charset=utf-8", ".wav": "audio/wav", ".mp3": "audio/mpeg",
         ".ogg": "audio/ogg", ".json": "application/json"}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path):
        if not path or not os.path.isfile(path):
            return self.send_error(404)
        with open(path, "rb") as fh:
            body = fh.read()
        self.reply(200, body, TYPES.get(os.path.splitext(path)[1].lower(), "application/octet-stream"))

    def do_GET(self):
        p = self.path.split("?")[0]
        if p in PAGES:
            return self.send_file(os.path.join(HERE, PAGES[p]))
        if p == "/config":
            public = {k: CFG.get(k) for k in ("name", "theme", "fight", "moments")}
            public["fight_on"] = fight["on"]
            return self.reply(200, json.dumps(public).encode(), "application/json")
        if p.startswith("/sounds/"):
            name = os.path.basename(p)                     # never allow paths outside the sounds folders
            for d in SOUNDS_DIRS:
                f = os.path.join(d, name)
                if os.path.isfile(f):
                    return self.send_file(f)
            return self.send_error(404)
        if p == "/events":
            return self.events()
        if p.startswith("/fire/"):                         # GET works too (Stream Deck "Website" buttons)
            return self.do_POST()
        self.send_error(404)

    def do_POST(self):
        p = self.path.split("?")[0]
        if p.startswith("/fire/"):
            ok = fire(p[len("/fire/"):])
            return self.reply(200 if ok else 404, json.dumps({"ok": ok}).encode(), "application/json")
        self.send_error(404)

    def events(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        q = queue.Queue()
        q.put(json.dumps({"type": "fight", "on": fight["on"]}))
        with clients_lock:
            clients.append(q)
        try:
            while True:
                try:
                    self.wfile.write(f"data: {q.get(timeout=15)}\n\n".encode())
                except queue.Empty:
                    self.wfile.write(b": ping\n\n")         # keeps the connection open
                self.wfile.flush()
        except (ConnectionError, OSError):
            pass
        finally:
            with clients_lock:
                if q in clients:
                    clients.remove(q)


# ---------------------------------------------------------------- global hotkeys (Windows)
MODS = {"alt": 0x1, "ctrl": 0x2, "shift": 0x4, "win": 0x8}
MOD_NOREPEAT = 0x4000
NAMED = {"PAUSE": 0x13, "SCROLLLOCK": 0x91, "INSERT": 0x2D, "HOME": 0x24, "END": 0x23,
         "PAGEUP": 0x21, "PAGEDOWN": 0x22, "DELETE": 0x2E}


def vk_of(name):
    n = name.strip().upper().replace(" ", "")
    if n.startswith("F") and n[1:].isdigit() and 1 <= int(n[1:]) <= 24:
        return 0x70 + int(n[1:]) - 1
    if n.startswith("NUM") and n[3:].isdigit() and len(n) == 4:
        return 0x60 + int(n[3:])
    if len(n) == 1 and n.isalnum():
        return ord(n)
    return NAMED.get(n)


def parse_key(spec):
    parts = [p for p in spec.replace(" ", "").split("+") if p]
    if not parts:
        return 0, None
    mods = 0
    for p in parts[:-1]:
        if p.lower() not in MODS:
            return 0, None
        mods |= MODS[p.lower()]
    return mods, vk_of(parts[-1])


def hotkey_loop():
    import ctypes, ctypes.wintypes as wt
    user32 = ctypes.windll.user32
    ids = {}
    for i, m in enumerate(CFG["moments"], start=1):
        spec = m.get("key")
        if not spec:
            continue
        mods, vk = parse_key(spec)
        if vk is None:
            print(f"  ! '{spec}' is not a key StreamHype knows, skipping {m.get('label')}", flush=True)
        elif user32.RegisterHotKey(None, i, mods | MOD_NOREPEAT, vk):
            ids[i] = m["id"]
            print(f"  {spec:<12} -> {m.get('label')}", flush=True)
        else:
            print(f"  ! {spec} is taken by another program (or reserved by Windows); "
                  f"'{m.get('label')}' only works from the panel", flush=True)
    msg = wt.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
        if msg.message == 0x0312 and msg.wParam in ids:    # WM_HOTKEY
            fire(ids[msg.wParam])


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))                    # sends nothing; just picks the LAN interface
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def load_config(path):
    with open(path, encoding="utf-8") as fh:
        cfg = json.load(fh)
    ids = [m.get("id") for m in cfg.get("moments", [])]
    if None in ids or len(ids) != len(set(ids)):
        sys.exit("config: every moment needs a unique \"id\"")
    return cfg


def main():
    ap = argparse.ArgumentParser(description="StreamHype: hotkey hype overlay for OBS")
    ap.add_argument("--config", default=os.path.join(HERE, "config.json"))
    ap.add_argument("--phone", action="store_true", help="serve the button panel on your local network")
    ap.add_argument("--port", type=int)
    a = ap.parse_args()
    for stream in (sys.stdout, sys.stderr):              # emoji in labels must never crash on old consoles
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass

    CFG.update(load_config(a.config))
    MOMENTS.update({m["id"]: m for m in CFG["moments"]})
    SOUNDS_DIRS[:] = [os.path.join(os.path.dirname(os.path.abspath(a.config)), "sounds"), os.path.join(HERE, "sounds")]
    port = a.port or CFG.get("port", 8777)
    phone = a.phone or CFG.get("phone", False)

    try:
        srv = ThreadingHTTPServer(("0.0.0.0" if phone else "127.0.0.1", port), Handler)
    except OSError:
        sys.exit(f"Port {port} is busy. Is StreamHype already running? Or set another \"port\" in the config.")
    srv.daemon_threads = True

    print(f"{CFG.get('name', 'StreamHype')}", flush=True)
    print(f"  OBS Browser source : http://localhost:{port}/overlay   (1920 x 1080)", flush=True)
    print(f"  Button panel       : http://localhost:{port}/", flush=True)
    if phone:
        print(f"  Phone panel        : http://{lan_ip()}:{port}/   (same Wi-Fi)", flush=True)
    if sys.platform == "win32":
        print("Hotkeys:", flush=True)
        threading.Thread(target=hotkey_loop, daemon=True).start()
        time.sleep(0.3)
    else:
        print("Global hotkeys are Windows-only; use the button panel.", flush=True)
    print("Ready. Keep this window open while you stream. Ctrl+C to quit.\n", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
