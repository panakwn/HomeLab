import json, os, sys, time, urllib.request

OLLAMA = "http://127.0.0.1:11434/api/generate"
HA = "http://homeassistant.lan:8123"
TOKEN = os.environ["HA_TOKEN"]
MODEL = "llama3.2:3b"

DEVICES = {
    "light.main_bulb": "ceiling light in the bedroom",
    "light.desk_lamp": "floor lamp next to the desk",
}
ACTIONS = {"turn_on", "turn_off", "set_brightness"}

SYSTEM = (
    "You control these lights:\n"
    + "\n".join(f"{k} = {v}" for k, v in DEVICES.items())
    + "\n\nReply with one JSON object only.\n"
      'Format: {"actions":[{"entity":"<id>","action":"turn_on"}]}\n'
      'Allowed actions: turn_on, turn_off, set_brightness\n'
      'set_brightness needs "value", a number from 1 to 100.\n'
      "Add one item for every light that must change.\n"
      'If unclear or unrelated: {"actions":[]}\n\n'
      "Example:\nturn on the desk lamp\n"
      '{"actions":[{"entity":"light.desk_lamp","action":"turn_on"}]}\n\n'
      "Example:\nturn off all the lights\n"
      '{"actions":[{"entity":"light.main_bulb","action":"turn_off"},'
      '{"entity":"light.desk_lamp","action":"turn_off"}]}\n\n'
      "Example:\nit is too bright in here\n"
      '{"actions":[{"entity":"light.main_bulb","action":"set_brightness","value":30}]}\n\n'
      "Example:\nwhat time is it\n"
      '{"actions":[]}\n\n'
)

def post(url, payload, headers):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=180) as r:
        body = r.read().decode()
    return json.loads(body) if body.strip() else None

def ask_llm(command):
    t = time.time()
    out = post(OLLAMA, {
        "model": MODEL,
        "prompt": SYSTEM + command + "\n",
        "format": "json",
        "stream": False,
        "options": {"temperature": 0},
    }, {"Content-Type": "application/json"})
    return out["response"], time.time() - t

def validate(raw):
    try:
        d = json.loads(raw)
    except json.JSONDecodeError:
        return None, "not valid JSON"
    items = d.get("actions")
    if not isinstance(items, list):
        return None, "missing actions list"
    if not items:
        return None, "model declined"
    plan = []
    for it in items:
        if not isinstance(it, dict):
            return None, "bad item"
        entity, action, value = it.get("entity"), it.get("action"), it.get("value")
        if entity not in DEVICES:
            return None, "unknown entity: %s" % entity
        if action not in ACTIONS:
            return None, "unknown action: %s" % action
        if action == "set_brightness":
            if not isinstance(value, int) or isinstance(value, bool):
                return None, "brightness needs a number, got %r" % (value,)
            if not 1 <= value <= 100:
                return None, "brightness out of range: %s" % value
        else:
            value = None
        plan.append((entity, action, value))
    return plan, None

def execute(entity, action, value):
    if action == "set_brightness":
        service, data = "turn_on", {"entity_id": entity, "brightness_pct": value}
    else:
        service, data = action, {"entity_id": entity}
    post("%s/api/services/light/%s" % (HA, service), data,
         {"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"})

command = " ".join(sys.argv[1:])
if not command:
    print("usage: python3 assistant.py <command>")
    sys.exit(1)

raw, secs = ask_llm(command)
print("model (%.1fs): %s" % (secs, raw.strip()))

plan, err = validate(raw)
if err:
    print("rejected: %s" % err)
    sys.exit(1)

for entity, action, value in plan:
    execute(entity, action, value)
    print("executed: %s %s%s" % (action, entity, "" if value is None else " = %d" % value))
