# AtomCode Open API

> Convert [AtomCode](https://atomgit.com/atomgit_atomcode/atomcode) CodingPlan free model credits into a standard OpenAI API.

English | [中文](./README.md)

---

## What is this?

AtomCode provides a free CodingPlan with access to multiple LLMs including DeepSeek, GLM, and Qwen. This project wraps those credits into a standard OpenAI-compatible API, so any tool that supports the OpenAI API can use them directly.

## Supported Models

| Model | Description | Context |
|-------|-------------|---------|
| `deepseek-ai/DeepSeek-V4-Flash` | Fast inference | 1M |
| `deepseek-ai/DeepSeek-R1` | Deep reasoning | 128K |
| `deepseek-ai/DeepSeek-V3` / `V3.2` / `V4-Pro` | General | 128K |
| `zai-org/GLM-5` / `GLM-5.1` | Zhipu AI | 64K |
| `Qwen/Qwen3-235B-A22B` | Qwen large MoE | 128K |
| `MoonshotAI/Kimi-K2.6` / `K2.7-Code` | Moonshot | 128K |
| ... and more | Call `/v1/models` for full list | |

## Quick Start

### Prerequisites

- Python 3.9+
- AtomCode installed and logged in (`~/.atomcode/auth.toml` must exist)

### Install & Run

```bash
git clone https://github.com/baimocn/atomcode-open-api.git
cd atomcode-open-api
pip install -e .
atomcode-open-api
```

### Use with OpenAI SDK

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:8899/v1",
    api_key="anything",
)

response = client.chat.completions.create(
    model="deepseek-ai/DeepSeek-V4-Flash",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(response.choices[0].message.content)
```

### Use with curl

```bash
curl http://127.0.0.1:8899/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-ai/DeepSeek-V4-Flash","messages":[{"role":"user","content":"hello"}]}'
```

### Streaming

```python
stream = client.chat.completions.create(
    model="deepseek-ai/DeepSeek-V4-Flash",
    messages=[{"role": "user", "content": "Write a poem"}],
    stream=True,
)
for chunk in stream:
    if chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="")
```

## CLI Options

```
atomcode-open-api [-p PORT] [-H HOST] [-g GATEWAY ...] [-v]

  -p, --port PORT          Listen port (default: 8899)
  -H, --host HOST          Listen address (default: 127.0.0.1)
  -g, --gateway URL ...    Gateway URL(s); pass multiple to enable
                           multi-gateway failover
                           (default: https://api-ai.gitcode.com)
  --health-interval SEC    Multi-gateway health probe interval, seconds
                           (default: 30.0)
  --health-timeout SEC     Single health probe timeout, seconds (default: 10.0)
  -v, --verbose            Verbose logging
  --log-db PATH            Request log SQLite path
                           (default: ~/.atomcode_open_api/request_logs.db)
  --rate-limit N           Token refill rate per second (default: 10.0;
                           <=0 disables rate limiting)
  --queue-size N           Max rate-limit queue length (default: 50)
  --queue-timeout SEC      Max seconds a queued request waits (default: 30.0)
  --version                Show version
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/v1/models` | List available models |
| `POST` | `/v1/chat/completions` | Chat completions (streaming supported) |
| `GET` | `/health` | Health check and stats |
| `GET` | `/stats` | Persistent request stats (filter with `?hours=N`) |
| `GET` | `/` | Web status page |

## How It Works

1. **Auth**: Reads OAuth token from `~/.atomcode/auth.toml`
2. **Signing**: Adds `X-AtomCode-*` signature headers to each request
3. **Model mapping**: Maps short names (e.g. `deepseek-v4-flash`) to full names (e.g. `deepseek-ai/DeepSeek-V4-Flash`) to bypass "AtomCode exclusive" restrictions
4. **Proxy**: Forwards requests to the AtomCode API gateway, returns standard OpenAI format responses

## Quota

- CodingPlan Pro: 1000 calls per 5-hour window
- Token validity: 7 days (re-login in AtomCode after expiry)
- Check `GET /health` for current usage

## FAQ

### Token expired?

Run `/login` in AtomCode to log in again; the proxy picks up the new token automatically.

### Model returns "AtomCode exclusive"?

Use the full model name returned by `/v1/models` (e.g. `deepseek-ai/DeepSeek-V4-Flash`), not a short alias (e.g. `deepseek-v4-flash`).

### Can other machines on the LAN access it?

```bash
atomcode-open-api -H 0.0.0.0
```

### Is function calling supported?

Yes. This project is a pass-through proxy; all OpenAI API features (function calling, vision, streaming) are supported by the upstream models.

## Development

```bash
git clone https://github.com/baimocn/atomcode-open-api.git
cd atomcode-open-api
pip install -e ".[dev]"
python -m pytest
```

## Project Structure

```
atomcode-open-api/
├── atomcode_open_api/
│   ├── __init__.py       # Version info
│   ├── __main__.py       # python -m atomcode_open_api entry point
│   ├── auth.py           # OAuth auth reading
│   ├── signing.py        # Request signing implementation
│   ├── gateway.py        # API gateway communication
│   ├── health_checker.py # Multi-gateway health probing & failover
│   ├── logger_db.py      # Request log SQLite storage
│   ├── rate_limiter.py   # Token-bucket rate limiting
│   ├── models.py         # Model name mapping
│   ├── server.py         # HTTP proxy server
│   └── cli.py            # CLI entry point
├── tests/                # Unit tests
├── pyproject.toml        # Project config
├── README.md             # Chinese docs
├── README_EN.md          # English docs
└── LICENSE               # MIT License
```

## Acknowledgements

- [AtomCode](https://atomgit.com/atomgit_atomcode/atomcode) — 100% AI-generated open-source coding agent
- [DeepSeek](https://deepseek.com) — powerful reasoning models
- [Zhipu AI](https://zhipuai.cn) — GLM model family

## Disclaimer

This project is for learning and research purposes only. Please comply with AtomCode's terms of use and the CodingPlan service agreement. This project is not affiliated with AtomCode.

## License

[MIT](./LICENSE)
