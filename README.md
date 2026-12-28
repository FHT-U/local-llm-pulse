# local-llm-pulse

A tiny, dependency-free health checker for **local LLM servers** that speak the
OpenAI-compatible API — [llama.cpp](https://github.com/ggml-org/llama.cpp)
(`llama-server`), [Ollama](https://ollama.com), LM Studio, vLLM, and friends.

It answers the two questions you ask every time a local model "stops working":

1. Is the server up, and which models does it advertise? (`GET /v1/models`)
2. Does it actually answer a chat completion, and how fast?
   (`POST /v1/chat/completions`)

No API key is needed, read, or stored. Python 3.10+, standard library only.

## Quick start

```bash
git clone https://github.com/FHT-U/local-llm-pulse.git
cd local-llm-pulse
pip install .

# llama.cpp default port
local-llm-pulse --base-url http://127.0.0.1:8080 --chat

# Ollama
local-llm-pulse --base-url http://127.0.0.1:11434 --chat

# machine-readable output for scripts / cron / healthchecks
local-llm-pulse --base-url http://127.0.0.1:8080 --chat --json
```

Example output:

```text
[OK ] models: 1 model(s) advertised (12 ms)
[OK ] chat: reply: 'OK' (843 ms)
```

Exit code is `0` when every check passes and `1` otherwise, so it drops
straight into shell scripts, systemd units, or CI smoke tests:

```bash
local-llm-pulse --chat || systemctl --user restart my-llm.service
```

## Options

| Flag | Default | Meaning |
| --- | --- | --- |
| `--base-url` | `http://127.0.0.1:8080` | Server base URL, **without** `/v1` |
| `--chat` | off | Also send a tiny chat completion |
| `--model` | first advertised | Model id used by the chat check |
| `--timeout` | `5` | Seconds to wait for the models check |
| `--json` | off | Print JSON instead of text |

## Use as a library

```python
from local_llm_pulse import run_checks

for result in run_checks("http://127.0.0.1:8080", chat=True):
    print(result.name, result.ok, result.detail)
```

## Development

```bash
pip install -e .
python -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).
