import json, os, re, sys, time, urllib.request

OLLAMA = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434") + "/api/generate"
HA = os.environ.get("HA_URL", "http://homeassistant.lan:8123")
MODEL = os.environ.get("MODEL", "llama3.2:3b")

DEVICES = {
    "light.main_bulb": "ceiling light in the bedroom",
    "light.desk_lamp": "floor lamp next to the desk",
}
COLORS = {"red", "orange", "yellow", "green", "blue", "purple", "pink", "white"}
FIELDS = {"entity", "power", "brightness", "color_temp", "color"}

VOCAB = {"light", "lights", "lamp", "lamps", "bulb", "bulbs", "bright",
         "brighter", "brightness", "dim", "dimmer", "dark", "darker",
         "color", "colour", "warm", "cool", "cold", "everything", "all", "both"}
for _eid, _desc in DEVICES.items():
    VOCAB.update(_eid.split(".")[-1].split("_"))
    VOCAB.update(w for w in _desc.lower().split() if len(w) > 3)
VOCAB.update(COLORS)


def in_scope(command):
    return bool(set(re.findall(r"[a-z]+", command.lower())) & VOCAB)

SYSTEM = (
    "You control these lights:\n"
    + "\n".join(f"{k} = {v}" for k, v in DEVICES.items())
    + "\n\nReply with one JSON object only.\n"
      'Format: {"actions":[{"entity":"<id>", ...fields}]}\n'
      "Include an item only for the lights the request refers to.\n"
      "Never include a light that was not mentioned.\n"
      "Fields are optional, but give at least one:\n"
      '  "power": "on" or "off"\n'
      '  "brightness": number 1 to 100\n'
      '  "color_temp": 2000 (warm) to 6500 (cold)\n'
      '  "color": ' + ", ".join(sorted(COLORS)) + "\n"
      "Never use color and color_temp in the same item.\n"
      'With "power":"off" give no other field.\n'
      "You can only control lights. If the request asks for anything else,\n"
      'or is unclear, reply {"actions":[]}\n\n'
      "Example:\nturn off all the lights\n"
      '{"actions":[{"entity":"light.main_bulb","power":"off"},'
      '{"entity":"light.desk_lamp","power":"off"}]}\n\n'
      "Example:\nit is too bright in here\n"
      '{"actions":[{"entity":"light.main_bulb","brightness":30}]}\n\n'
      "Example:\nmake the desk lamp warm and cozy\n"
      '{"actions":[{"entity":"light.desk_lamp","color_temp":2200}]}\n\n'
      "Example:\nwhat time is it\n"
      '{"actions":[]}\n\n'
)


def post(url, payload, headers):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=300) as r:
        body = r.read().decode()
    return json.loads(body) if body.strip() else None


def ask_llm(command, model=None):
    if not in_scope(command):
        return '{"actions":[],"gate":"blocked by scope filter"}', 0.0
    t = time.time()
    out = post(OLLAMA, {
        "model": model or MODEL,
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
        return None, d.get("gate") or "model declined"
    plan, seen = [], set()
    for it in items:
        if not isinstance(it, dict):
            return None, "bad item"
        extra = set(it) - FIELDS
        if extra:
            return None, "unknown fields: %s" % ", ".join(sorted(extra))
        entity = it.get("entity")
        if entity not in DEVICES:
            return None, "unknown entity: %s" % entity
        if entity in seen:
            return None, "duplicate entity: %s" % entity
        seen.add(entity)
        fields = {k: v for k, v in it.items() if k != "entity"}
        if not fields:
            return None, "no change requested for %s" % entity
        if "color" in fields and "color_temp" in fields:
            return None, "color and color_temp cannot be combined"
        power = fields.get("power")
        if power is not None and power not in ("on", "off"):
            return None, "bad power: %r" % (power,)
        if power == "off" and len(fields) > 1:
            return None, "power off cannot be combined with other fields"
        if "brightness" in fields:
            err = check_int(fields["brightness"], 1, 100, "brightness")
            if err:
                return None, err
        if "color_temp" in fields:
            err = check_int(fields["color_temp"], 2000, 6500, "color temp")
            if err:
                return None, err
        if "color" in fields and fields["color"] not in COLORS:
            return None, "unknown color: %r" % (fields["color"],)
        plan.append((entity, fields))
    return plan, None


def execute(entity, fields):
    token = os.environ["HA_TOKEN"]
    headers = {"Authorization": "Bearer " + token,
               "Content-Type": "application/json"}
    if fields.get("power") == "off":
        post("%s/api/services/light/turn_off" % HA, {"entity_id": entity}, headers)
        return
    data = {"entity_id": entity}
    if "brightness" in fields:
        data["brightness_pct"] = fields["brightness"]
    if "color_temp" in fields:
        data["color_temp_kelvin"] = fields["color_temp"]
    if "color" in fields:
        data["color_name"] = fields["color"]
    post("%s/api/services/light/turn_on" % HA, data, headers)


def main():
    command = " ".join(sys.argv[1:])
    if not command:
        print("usage: python3 assistant.py <command>")
        return 1
    raw, secs = ask_llm(command)
    print("model (%.1fs): %s" % (secs, raw.strip()))
    plan, err = validate(raw)
    if err:
        print("rejected: %s" % err)
        return 1
    for entity, fields in plan:
        execute(entity, fields)
        print("executed: %s %s" % (entity, json.dumps(fields)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
