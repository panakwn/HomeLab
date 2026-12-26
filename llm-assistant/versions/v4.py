import json, os, sys, time, urllib.request

OLLAMA = "http://127.0.0.1:11434/api/generate"
HA = "http://homeassistant.lan:8123"
TOKEN = os.environ["HA_TOKEN"]
MODEL = "llama3.2:3b"

DEVICES = {
    "light.main_bulb": "ceiling light in the bedroom",
    "light.desk_lamp": "floor lamp next to the desk",
}
COLORS = {"red", "orange", "yellow", "green", "blue", "purple", "pink", "white"}
ACTIONS = {"turn_on", "turn_off", "set_brightness", "set_color_temp", "set_color"}

SYSTEM = (
    "You control these lights:\n"
    + "\n".join(f"{k} = {v}" for k, v in DEVICES.items())
    + "\n\nReply with one JSON object only.\n"
      'Format: {"actions":[{"entity":"<id>","action":"<action>"}]}\n'
      "Actions:\n"
      "  turn_on\n"
      "  turn_off\n"
      '  set_brightness  needs "value": number 1 to 100\n'
      '  set_color_temp  needs "value": 2000 (warm) to 6500 (cold)\n'
      '  set_color       needs "value": ' + ", ".join(sorted(COLORS)) + "\n"
      "Add one item for every light that must change.\n"
      'If unclear or unrelated: {"actions":[]}\n\n'
      "Example:\nturn off all the lights\n"
      '{"actions":[{"entity":"light.main_bulb","action":"turn_off"},'
      '{"entity":"light.desk_lamp","action":"turn_off"}]}\n\n'
      "Example:\nit is too bright in here\n"
      '{"actions":[{"entity":"light.main_bulb","action":"set_brightness","value":30}]}\n\n'
      "Example:\nmake the desk lamp warm and cozy\n"
      '{"actions":[{"entity":"light.desk_lamp","action":"set_color_temp","value":2200}]}\n\n'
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

def check_int(value, low, high, label):
    if not isinstance(value, int) or isinstance(value, bool):
        return "%s needs a number, got %r" % (label, value)
    if not low <= value <= high:
        return "%s out of range: %s" % (label, value)
    return None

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
            err = check_int(value, 1, 100, "brightness")
            if err:
                return None, err
        elif action == "set_color_temp":
            err = check_int(value, 2000, 6500, "color temp")
            if err:
                return None, err
        elif action == "set_color":
            if value not in COLORS:
                return None, "unknown color: %r" % (value,)
        else:
            value = None
        plan.append((entity, action, value))
    return plan, None

def execute(entity, action, value):
    if action == "set_brightness":
        service, data = "turn_on", {"entity_id": entity, "brightness_pct": value}
    elif action == "set_color_temp":
        service, data = "turn_on", {"entity_id": entity, "color_temp_kelvin": value}
    elif action == "set_color":
        service, data = "turn_on", {"entity_id": entity, "color_name": value}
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
    print("executed: %s %s%s" % (action, entity, "" if value is None else " = %s" % value))
