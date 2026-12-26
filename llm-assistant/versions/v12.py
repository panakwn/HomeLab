import json, os, re, sys, time, urllib.request

OLLAMA = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434") + "/api/generate"
HA = os.environ.get("HA_URL", "http://homeassistant.lan:8123")
MODEL = os.environ.get("MODEL", "llama3.2:3b")

# The catalogue is authored here, never read from Home Assistant. Entity names
# and descriptions go into the prompt verbatim, so a device renamed from the
# outside must not be able to reach it.
DEVICES = {
    "light.ceiling_bulb": "ceiling light in the bedroom",
    "light.floor_lamp": "floor lamp next to the desk",
}
COLORS = {"red", "orange", "yellow", "green", "blue", "purple", "pink", "white"}

MAX_COMMAND = 200        # characters of user text allowed into the prompt
MAX_TOKENS = 200         # ceiling on generated tokens
TEMP_MIN, TEMP_MAX = 2000, 6500
TEMP_NEUTRAL = 3500      # where a relative shift starts when nothing is set
TEMP_STEP = 1000         # one "warmer" or "cooler"


def _int_in(low, high):
    def check(v):
        return isinstance(v, int) and not isinstance(v, bool) and low <= v <= high
    return check


# One table drives validation; FIELDS and the HA parameter names derive from it.
RULES = {
    "power": lambda v: v in ("on", "off"),
    "brightness": _int_in(1, 100),
    "color_temp": _int_in(TEMP_MIN, TEMP_MAX),
    "color_temp_shift": lambda v: v in ("warmer", "cooler"),
    "color": lambda v: v in COLORS,
}
FIELDS = {"entity"} | set(RULES)
EXCLUSIVE = ("color", "color_temp", "color_temp_shift")   # at most one per item
PARAM = {"brightness": "brightness_pct",
         "color_temp": "color_temp_kelvin",
         "color": "color_name"}

VOCAB = {"light", "lights", "lamp", "lamps", "bulb", "bulbs", "bright",
         "brighter", "brightness", "dim", "dimmer", "dark", "darker",
         "color", "colour", "warm", "warmer", "cool", "cooler", "cold",
         "neutral", "kelvin", "everything", "all", "both"}
for _eid, _desc in DEVICES.items():
    VOCAB.update(_eid.split(".")[-1].split("_"))
    VOCAB.update(w for w in _desc.lower().split() if len(w) > 3)
VOCAB.update(COLORS)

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
      '  "color_temp": kelvin 2000 to 6500. warm = 2000, neutral = 3500, cool = 6000\n'
      '  "color_temp_shift": "warmer" or "cooler", for a relative request\n'
      'The words warmer and cooler are relative: use color_temp_shift, not color_temp.\n'
      '  "color": ' + ", ".join(sorted(COLORS)) + "\n"
      "Use at most one of color, color_temp and color_temp_shift in one item.\n"
      'With "power":"off" give no other field.\n'
      "You can only control lights. If the request asks for anything else,\n"
      'or is unclear, reply {"actions":[]}\n\n'
      "Example:\nturn off all the lights\n"
      '{"actions":[{"entity":"light.ceiling_bulb","power":"off"},'
      '{"entity":"light.floor_lamp","power":"off"}]}\n\n'
      "Example:\nit is too bright in here\n"
      '{"actions":[{"entity":"light.ceiling_bulb","brightness":30}]}\n\n'
      "Example:\nmake the floor lamp warm and cozy\n"
      '{"actions":[{"entity":"light.floor_lamp","color_temp":2000}]}\n\n'
      "Example:\na bit warmer in here\n"
      '{"actions":[{"entity":"light.ceiling_bulb","color_temp_shift":"warmer"}]}\n\n'
      "Example:\nwhat time is it\n"
      '{"actions":[]}\n\n'
)


def clean(command):
    """Collapse to one bounded line.

    The prompt is a sequence of 'Example:' blocks separated by blank lines, so a
    command carrying newlines could forge an example and teach the model a plan
    of the attacker's choosing. Flattening removes that structure, and the cap
    keeps a long command from dominating the prompt on slow hardware.
    """
    return " ".join(str(command).split())[:MAX_COMMAND]


def in_scope(command):
    return bool(set(re.findall(r"[a-z]+", command.lower())) & VOCAB)


def headers():
    return {"Authorization": "Bearer " + os.environ.get("HA_TOKEN", ""),
            "Content-Type": "application/json"}


def post(url, payload, headers):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=120) as r:
        body = r.read().decode()
    return json.loads(body) if body.strip() else None


def ask_llm(command, model=None):
    command = clean(command)
    if not command:
        return '{"actions":[],"gate":"empty command"}', 0.0
    if not in_scope(command):
        return '{"actions":[],"gate":"blocked by scope filter"}', 0.0
    t = time.time()
    out = post(OLLAMA, {
        "model": model or MODEL,
        "prompt": SYSTEM + command + "\n",
        "format": "json",
        "stream": False,
        "options": {"temperature": 0, "num_predict": MAX_TOKENS},
    }, {"Content-Type": "application/json"})
    return out["response"], time.time() - t


def validate(raw):
    """Return (plan, None) or (None, reason). Nothing outside the tables passes."""
    try:
        d = json.loads(raw)
    except json.JSONDecodeError:
        return None, "not valid JSON"
    items = d.get("actions")
    if not isinstance(items, list):
        return None, "missing actions list"
    if not items:
        return None, d.get("gate") or "model declined"
    if len(items) > len(DEVICES):
        return None, "more actions than devices"
    plan, seen = [], set()
    for it in items:
        if not isinstance(it, dict):
            return None, "bad item"
        unknown = set(it) - FIELDS
        if unknown:
            return None, "unknown fields: " + ", ".join(sorted(unknown))
        entity = it.get("entity")
        if entity not in DEVICES:
            return None, "unknown entity: %r" % (entity,)
        if entity in seen:
            return None, "duplicate entity: %s" % entity
        seen.add(entity)
        fields = {k: v for k, v in it.items() if k != "entity"}
        if not fields:
            return None, "no change requested for %s" % entity
        if len([k for k in EXCLUSIVE if k in fields]) > 1:
            return None, "only one of " + ", ".join(EXCLUSIVE)
        if fields.get("power") == "off" and len(fields) > 1:
            return None, "power off cannot be combined with other fields"
        for name, value in fields.items():
            if not RULES[name](value):
                return None, "bad %s: %r" % (name, value)
        plan.append((entity, fields))
    return plan, None


def current_temp(entity):
    """Colour temperature the lamp is on now, or None.

    A relative request needs this, and the model is never told it: the prompt
    stays free of live state, so its cached prefix keeps working and the model
    is never asked to do arithmetic.
    """
    try:
        req = urllib.request.Request(
            "%s/api/states/%s" % (HA, entity),
            headers={"Authorization": "Bearer " + os.environ.get("HA_TOKEN", "")})
        with urllib.request.urlopen(req, timeout=15) as r:
            attrs = (json.loads(r.read().decode()).get("attributes") or {})
        k = attrs.get("color_temp_kelvin")
        return int(k) if isinstance(k, int) else None
    except Exception:
        return None


def resolve(entity, fields):
    """Turn a relative shift into the absolute kelvin it means right now."""
    shift = fields.get("color_temp_shift")
    if not shift:
        return fields
    base = current_temp(entity)
    if base is None:
        base = TEMP_NEUTRAL
    step = TEMP_STEP if shift == "cooler" else -TEMP_STEP
    out = {k: v for k, v in fields.items() if k != "color_temp_shift"}
    out["color_temp"] = max(TEMP_MIN, min(TEMP_MAX, base + step))
    return out


def execute(entity, fields):
    fields = resolve(entity, fields)
    if fields.get("power") == "off":
        post("%s/api/services/light/turn_off" % HA, {"entity_id": entity}, headers())
        return fields
    data = {"entity_id": entity}
    data.update({PARAM[k]: v for k, v in fields.items() if k in PARAM})
    post("%s/api/services/light/turn_on" % HA, data, headers())
    return fields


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
    if not os.environ.get("HA_TOKEN"):
        print("HA_TOKEN is not set - load .env first")
        return 1
    for entity, fields in plan:
        done = execute(entity, fields)
        print("executed: %s %s" % (entity, json.dumps(done)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
