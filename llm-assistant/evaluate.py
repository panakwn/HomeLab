"""Measure one version of the assistant against its test set.

    python3 evaluate.py                    current assistant.py
    python3 evaluate.py v4                 an older version
    python3 evaluate.py v14 llama3.2:1b    another model

Only the model and the validator run. Nothing is sent to Home Assistant.
"""
import json, os, statistics, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))
ACTIONS = {"set_brightness": "brightness", "set_color_temp": "color_temp",
           "set_color": "color"}


def load(name):
    path = "assistant.py" if name == "current" else os.path.join("versions", name + ".py")
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        source = f.read()
    # v1 to v5 ran their command at import, so only their definitions are loaded.
    source = source.split('\ncommand = " ".join(sys.argv[1:])')[0]
    os.environ.setdefault("HA_TOKEN", "unused")
    space = {"__name__": name, "__file__": path}
    exec(compile(source, path, "exec"), space)
    return space


def normal(plan):
    """Bring every output format to {entity: fields}, so versions compare."""
    if isinstance(plan, tuple):                       # v1: one (entity, action)
        plan = [plan]
    out = {}
    for item in plan:
        fields = item[1]
        if isinstance(fields, str):                   # v1 to v4: an action name
            value = item[2] if len(item) > 2 else None
            fields = ({ACTIONS[fields]: value} if fields in ACTIONS
                      else {"power": fields[len("turn_"):]})
        out.setdefault(item[0], {}).update(fields)
    return out


def main():
    args = sys.argv[1:]
    name = args.pop(0) if args and args[0][:1] == "v" and args[0][1:].isdigit() else "current"
    version = load(name)
    if args:
        version["MODEL"] = args[0]                    # read when the model is called
    old = name != "current" and int(name[1:]) <= 10
    with open(os.path.join(ROOT, "tests", "v1-v10.json" if old else "v11-on.json")) as f:
        tests = json.load(f)
    if "color_temp_shift" not in version.get("RULES", {}):
        tests = [t for t in tests if "color_temp_shift" not in json.dumps(t["expect"])]

    version["ask_llm"]("turn on the light")           # fill the prompt cache first
    passed, times, rows = 0, [], []
    for t in tests:
        raw, secs = version["ask_llm"](t["command"])
        plan, err = version["validate"](raw)
        if t["expect"] == "reject":
            good = bool(err)
        else:
            want = {e["entity"]: {k: v for k, v in e.items() if k != "entity"}
                    for e in t["expect"]}
            good = not err and normal(plan) == want
        passed += good
        times.append(secs)
        print("%s %5.1fs  %-46s %s" % ("ok  " if good else "FAIL", secs, t["command"],
                                       "" if good else raw.strip()[:90]))
        rows.append("| %s | %s | %.1f |" % (t["command"], "pass" if good else "**fail**", secs))

    called = [s for s in times if s > 0]
    summary = "%d/%d (%.0f%%), median %.1f s when the model is called" % (
        passed, len(tests), 100.0 * passed / len(tests), statistics.median(called))
    print("\n%s: %s" % (name, summary))

    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    out = os.path.join(ROOT, "results", "%s-%s.md" % (name, time.strftime("%Y%m%d-%H%M")))
    with open(out, "w", encoding="utf-8") as f:
        f.write("# %s, %s\n\n%s\n\n| Command | Result | Seconds |\n|---|---|---|\n%s\n" % (
            name, version["MODEL"], summary, "\n".join(rows)))
    print(out)


if __name__ == "__main__":
    main()
