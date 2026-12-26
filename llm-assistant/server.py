"""Web interface for the assistant.

Serves page.html and four endpoints. Standard library only. Every command runs
through the same orchestrator the CLI uses, so validation lives in one place.

Refuses to start without a password: unlike the CLI, this service is reachable
by anything on the network and it switches real devices.
"""
import base64, hmac, json, os, sys, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from assistant import ask_llm, validate, execute, OLLAMA, HA, DEVICES, MODEL

PAGE_FILE = os.path.join(ROOT, "page.html")
LOG = os.path.join(ROOT, "assistant.log")
LOG_LOCK = threading.Lock()
LOG_LIMIT = 50                     # entries returned to the browser
LOG_TAIL = 256 * 1024              # bytes of the log read to find them

# Short names for the interface. DEVICES holds descriptions written for the
# model; these are what a person would say out loud.
NAMES = {"light.ceiling_bulb": "ceiling bulb", "light.floor_lamp": "floor lamp"}

USER = os.environ.get("ASSISTANT_USER", "admin")
PASSWORD = os.environ.get("ASSISTANT_PASSWORD", "")
BIND = os.environ.get("ASSISTANT_BIND", "0.0.0.0")
PORT = int(os.environ.get("ASSISTANT_PORT", "8181"))

if not PASSWORD:
    sys.exit("ASSISTANT_PASSWORD is not set - refusing to start")
if not os.environ.get("HA_TOKEN"):
    sys.exit("HA_TOKEN is not set - load .env first")
if not os.path.exists(PAGE_FILE):
    sys.exit("page.html is missing")

EXPECTED = "Basic " + base64.b64encode(
    ("%s:%s" % (USER, PASSWORD)).encode()).decode()

HEADERS = {"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
           "Referrer-Policy": "no-referrer", "Cache-Control": "no-store"}

_page = {"text": None, "mtime": 0}
_models = {"names": [], "at": 0}


def get(url, headers=None, timeout=15):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def page():
    m = os.path.getmtime(PAGE_FILE)
    if _page["text"] is None or m != _page["mtime"]:
        with open(PAGE_FILE, encoding="utf-8") as f:
            _page["text"], _page["mtime"] = f.read(), m
    return _page["text"]


def ha_states():
    data = get(HA + "/api/states",
               {"Authorization": "Bearer " + os.environ.get("HA_TOKEN", "")})
    out = []
    for s in data:
        if s["entity_id"] in DEVICES:
            a = s.get("attributes") or {}
            b = a.get("brightness")
            rgb = a.get("rgb_color")
            out.append({"entity": s["entity_id"],
                        "label": NAMES.get(s["entity_id"], s["entity_id"]),
                        "state": s["state"],
                        "brightness": round(b / 2.55) if isinstance(b, int) else None,
                        "mode": a.get("color_mode"),
                        "temp": a.get("color_temp_kelvin"),
                        "rgb": list(rgb) if isinstance(rgb, (list, tuple)) else None})
    return sorted(out, key=lambda d: d["entity"])


def model_names():
    """Names Ollama actually serves. This is the allowlist for the model field:
    the browser sends a name, and nothing unlisted reaches the API call."""
    if time.time() - _models["at"] > 60:
        try:
            data = get(OLLAMA.rsplit("/api/", 1)[0] + "/api/tags")
            _models["names"] = [m["name"] for m in data.get("models", []) if m.get("name")]
            _models["at"] = time.time()
        except Exception:
            pass
    return _models["names"]


def log(**record):
    record["at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    try:
        with LOG_LOCK, open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError:
        pass


def read_log():
    try:
        size = os.path.getsize(LOG)
        with open(LOG, "rb") as f:
            f.seek(max(0, size - LOG_TAIL))
            lines = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return []
    out = []
    for line in reversed(lines):
        if len(out) >= LOG_LIMIT:
            break
        try:
            r = json.loads(line)
        except ValueError:
            continue
        plan = r.get("plan") or []
        detail = "\n".join("%s  %s" % (a["entity"], json.dumps(a["fields"])) for a in plan)
        if r.get("error"):
            detail = ("refused: %s" % r["error"]) + (("\n" + detail) if detail else "")
        out.append({"at": r.get("at", "")[11:16], "command": r.get("command", ""),
                    "model": r.get("model", ""), "ok": not r.get("error"),
                    "seconds": r.get("seconds", 0), "raw": detail or "(nothing)"})
    return out


def handle_command(command, who, model):
    raw, secs = ask_llm(command, model=model)
    secs = round(secs, 1)
    plan, err = validate(raw)
    if err:
        log(user=who, model=model, command=command, raw=raw, error=err, seconds=secs)
        return {"ok": False, "error": err, "raw": raw, "seconds": secs}
    done, failed = [], []
    for entity, fields in plan:
        try:
            done.append({"entity": entity, "fields": execute(entity, fields)})
        except Exception as e:
            failed.append("%s: %s" % (entity, str(e)[:120]))
    out = {"ok": not failed, "plan": done, "raw": raw, "seconds": secs}
    if failed:
        out["error"] = "; ".join(failed)
    log(user=who, model=model, command=command, raw=raw,
        plan=done, error=out.get("error"), seconds=secs)
    return out


class Handler(BaseHTTPRequestHandler):
    server_version = "llm-assistant"

    def log_message(self, fmt, *args):
        pass

    def reply(self, code, ctype, body, extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in list(HEADERS.items()) + list((extra or {}).items()):
            self.send_header(k, v)
        self.end_headers()
        if body:
            self.wfile.write(body)

    def send_json(self, obj, code=200):
        self.reply(code, "application/json; charset=utf-8",
                   json.dumps(obj, ensure_ascii=False).encode())

    def authorized(self):
        if hmac.compare_digest(self.headers.get("Authorization", ""), EXPECTED):
            return True
        if self.headers.get("Authorization"):
            time.sleep(1.0)          # a wrong header is a guess, not a first contact
        self.reply(401, "text/plain", b"",
                   {"WWW-Authenticate": 'Basic realm="assistant"'})
        return False

    def do_GET(self):
        if not self.authorized():
            return
        try:
            if self.path == "/":
                self.reply(200, "text/html; charset=utf-8", page().encode())
            elif self.path == "/api/state":
                self.send_json({"ok": True, "lights": ha_states(), "model": MODEL})
            elif self.path == "/api/models":
                self.send_json({"ok": True, "models": model_names(), "default": MODEL})
            elif self.path == "/api/log":
                self.send_json({"ok": True, "entries": read_log()})
            else:
                self.send_json({"ok": False, "error": "not found"}, 404)
        except Exception as e:
            self.send_json({"ok": False, "error": str(e)[:200]}, 502)

    def do_POST(self):
        if not self.authorized():
            return
        if self.path != "/api/command":
            return self.send_json({"ok": False, "error": "not found"}, 404)
        if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() \
                != "application/json":
            return self.send_json({"ok": False, "error": "expected application/json"}, 415)
        length = int(self.headers.get("Content-Length") or 0)
        if length > 4096:
            return self.send_json({"ok": False, "error": "request too large"}, 413)
        try:
            body = json.loads(self.rfile.read(length).decode())
            command = (body.get("command") or "").strip()
            model = (body.get("model") or "").strip() or None
        except (ValueError, AttributeError, UnicodeDecodeError):
            return self.send_json({"ok": False, "error": "bad request"}, 400)
        if not command:
            return self.send_json({"ok": False, "error": "empty command"}, 400)
        # The default always passes, so an unreachable Ollama is reported as such
        # instead of looking like a refused model.
        allowed = set(model_names()) | {MODEL}
        if model and model not in allowed:
            return self.send_json({"ok": False, "error": "unknown model"}, 400)
        try:
            self.send_json(handle_command(command, USER, model))
        except Exception as e:
            self.send_json({"ok": False, "error": str(e)[:200]}, 502)


if __name__ == "__main__":
    print("listening on http://%s:%d  (user: %s)" % (BIND, PORT, USER))
    ThreadingHTTPServer((BIND, PORT), Handler).serve_forever()
