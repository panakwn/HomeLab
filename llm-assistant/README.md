# LLM Assistant

Controls the lights in Home Assistant with plain English, using a language model that runs on this server. No command leaves the local network. This is the practical part of my thesis.

The model is a ready-made one (`llama3.2:3b`, not trained by me). What I built around it is the prompt, the output format, the checks on every answer, the web interface and the tests.

## How it works

```mermaid
flowchart LR
    C([Command]) --> F{Word filter}
    F -->|about lights| M[Model]
    F -->|anything else| R([Refused])
    M -->|JSON| V{Checks}
    V -->|valid| H[Home Assistant]
    V -->|anything wrong| R
```

1. The command is cut to one line of up to 200 characters
2. A word filter refuses commands that have nothing to do with lights
3. The model turns the command into JSON
4. The JSON is checked against a fixed list of devices, fields and values. If one item is wrong, the whole answer is refused
5. Only then is Home Assistant called

```
make the floor lamp red
{"actions":[{"entity":"light.floor_lamp","color":"red"}]}
```

## Results

| | |
|---|---|
| Last measured version | v13 |
| Accuracy | **27 of 28 commands (96%)** |
| Typical response | 5.0 s |

Every version, with what changed and how well it did, is in [versions](versions/README.md).

Measured on an AMD FX-8320 with DDR3 and no GPU. The model reads about 15 tokens/s and writes about 6 tokens/s. The fixed part of the prompt goes first so that Ollama can reuse it: the same command took 14.7 s the first time and 3.9 s the second.

## Files

- `assistant.py` — the assistant, also usable from the terminal
- `server.py`, `page.html` — web interface
- `evaluate.py`, `tests/` — accuracy and response time tests
- `versions/` — all versions and their results
- `assistant.service` — starts the web interface at boot

## Setup

Needs Python 3, [Ollama](../ollama/README.md) and Home Assistant. No Python packages.

```bash
cp .env.example .env      # fill in the Home Assistant token and a password
chmod 600 .env
set -a; . ./.env; set +a

python3 assistant.py turn on the floor lamp
python3 server.py         # http://<server>:8181
```

The lights are listed in `DEVICES` in `assistant.py`. To start at boot, change the user and paths in `assistant.service` and follow the steps at the top of that file.

## Tests

```bash
python3 evaluate.py                    # current version
python3 evaluate.py v5                 # an older version
python3 evaluate.py v13 llama3.2:1b    # another model
```

No light is switched during the tests. Each run is saved in `results/`.

## Security

- The model never talks to Home Assistant. It only proposes JSON, and the code decides
- Device names in the prompt are written in the code, not read from Home Assistant
- The command is flattened to one line, so it cannot add fake examples to the prompt
- The web interface needs a password and does not start without one. It uses plain HTTP, so it is for the LAN and WireGuard only
- The token and password are in `.env`, which is not tracked by git

## Limitations

- English only, two lights
- The model can still pick the wrong light: v13 turned on both lights for "turn on the kitchen light", which does not exist. The checks cannot catch this, because the answer is valid
- The word filter also refuses valid commands without a known word, such as "switch it off"
- The tests were used while building the assistant, and two of them are also examples in the prompt. The percentages show progress between versions, not accuracy on new commands
