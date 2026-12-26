# Ollama

Runs language models locally. Used by [LLM Assistant](../llm-assistant).

## Setup

```bash
docker compose up -d
docker exec ollama ollama pull llama3.2:3b
```

Models are stored in `./data`, which is not tracked by git.

## Notes

- Ollama has no authentication, so the port is bound to `127.0.0.1` and is not reachable from the LAN
- `OLLAMA_NUM_PARALLEL=1` and `OLLAMA_MAX_LOADED_MODELS=1` — one request and one model at a time, the CPU has no room for more
- `OLLAMA_KEEP_ALIVE=30m` — keeps the model in RAM, so not every command pays the loading time
