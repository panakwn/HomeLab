# Versions

Each file is a complete version of `assistant.py`. All results are with `llama3.2:3b` and `temperature: 0`.

| Version | What changed | Correct | Typical time |
|---|---|---|---|
| v1 | One light, on or off | not measured (at most 14/25) | — |
| v2 | Several lights in one command | not measured (at most 18/25) | — |
| v3 | Brightness | not measured (at most 21/25) | — |
| v4 | Color and color temperature | not measured | — |
| v5 | One JSON item per light instead of one per action | 21/25 (84%) | 4.0 s |
| v6 | Clearer sentence about which lights to include | 24/25 (96%) | 4.3 s |
| v7 | Prompt says it can only control lights | 24/25 (96%) | 4.3 s |
| v8 | Word filter in the code | 25/25 (100%) | 4.3 s |
| v9 | Separate message when the filter refuses | not measured | — |
| v10 | Simpler checks, limits on command and answer length | 25/25 (100%) | 4.7 s |
| v11 | New light names, warm / neutral / cool, relative "warmer" and "cooler" | 28/30 (93%) | 5.1 s |
| v12 | Prompt explains that "warmer" and "cooler" are relative | 29/30 (97%) | 5.1 s |
| v13 | "Warmer" and "cooler" removed | 27/28 (96%) | 5.0 s |
| v14 | Prompt says to refuse lights that are not in the list | not measured yet | — |

- **Correct** — the light, the fields and the values must all match, or the command must be refused when it should be
- **At most** — what the version could score with a perfect model, because its format cannot express the rest
- **Typical time** — median of the commands that reached the model, without the first one, which also loads the prompt
- v1 to v10 use `tests/v1-v10.json`. v11 and later use `tests/v11-on.json`, without the two "warmer" and "cooler" commands from v13 on. Percentages from different tests are not directly comparable. On the 28 commands that v11, v12 and v13 share, they got 27, 28 and 27

## What failed

- **v1** — "turn off the lights" switched off only one. "set the mood to more chill" gave an action that does not exist, and the checks refused it
- **v4** — the same "chill" command set a color and a color temperature on one light, and one cancels the other. v5 refuses that combination
- **v5** — three commands for one light changed both, and "play some music" changed the lights
- **v6, v7** — only "play some music". Changing the prompt did not fix it, the filter in v8 did
- **v11** — "turn on the kitchen light" turned on the ceiling bulb, and "warmer" gave a fixed 2000 K
- **v12** — "warmer" was still wrong
- **v13** — "turn on the kitchen light" turned on both lights. The same command passed in v12, so removing an unrelated line from the prompt was enough to change it

## v4 and v5

The same five commands, with the prompt already loaded:

| Command | v4 | v5 |
|---|---|---|
| make the desk lamp red | 4.8 s | 3.9 s |
| set the mood to more chill | 11.6 s | 6.4 s |
| i want cold white light to study | 8.6 s | 6.8 s |
| turn the lamp pitch black | 6.5 s | 6.1 s |
| set the temp to 2700 on all the lights at 50% | 15.4 s | 9.0 s |
| **Total** | **46.9 s** | **32.2 s** |

v5 writes a shorter answer, and at 6 tokens/s the length of the answer matters. The prompt also changed between the two.
