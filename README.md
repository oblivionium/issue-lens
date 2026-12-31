<div align="center">

# IssueLens

**Evidence-first issue investigation for open-source maintainers**

Review reproduction details, compare relevant project history, and give maintainers a grounded next step.

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![React](https://img.shields.io/badge/React-19-149ECA?style=flat-square&logo=react&logoColor=white)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg?style=flat-square)](LICENSE)

</div>

## What it does

- Checks whether a report includes observed behavior, expected behavior, reproduction steps, version, and environment.
- Searches the same repository's public issue history and can search public web context with Tavily.
- Shows related reports, source links, missing details, and suggested follow-up questions.
- Keeps GitHub read-only. IssueLens does not label, close, or comment on issues and does not execute submitted code.

Similar wording alone is not enough to call something a duplicate. Every match is a lead for a maintainer to verify.

## Run locally

You need Python 3.12+ and Node.js 20.19+.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
cd frontend
npm install
```

Start the API from the project root:

```bash
source .venv/bin/activate
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

In another terminal, start the frontend:

```bash
cd frontend
npm run dev
```

Open the URL Vite prints, usually `http://127.0.0.1:5173`. The frontend proxies `/api` requests to FastAPI. With the default `MODEL_PROVIDER=mock`, report-structure review works without an inference key. GitHub and Tavily lookups need network access.

For a single production-style local process, build the frontend and run FastAPI:

```bash
cd frontend && npm run build && cd ..
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Then open `http://127.0.0.1:8000`. `python app.py` starts the same server.

## Configure integrations

Copy `.env.example` to `.env` and keep credentials there. Never commit `.env` or put keys in the browser.

| Setting | Purpose |
| --- | --- |
| `TAVILY_API_KEY` | Enables public documentation and project-context search. |
| `GITHUB_TOKEN` | Optional read-only token for higher public GitHub API limits. |
| `MODEL_PROVIDER=mock` | Deterministic report checks with no model request. |
| `MODEL_PROVIDER=ollama` | Local inference through Ollama's OpenAI-compatible API. |
| `MODEL_PROVIDER=openrouter` | Hosted inference through an OpenAI-compatible endpoint such as OpenRouter. |
| `NEBIUS_API_KEY` and `NEBIUS_MODEL` | Use Nebius Token Factory; configured Nebius credentials take priority. |
| `LOCAL_MODEL` and `LOCAL_BASE_URL` | Ollama model name and local API URL. |
| `CLOUD_API_KEY`, `CLOUD_MODEL`, `CLOUD_BASE_URL` | Hosted model credentials, model name, and API URL. |

For local Ollama, start Ollama, pull a model, and set `MODEL_PROVIDER=ollama`:

```bash
ollama pull qwen2.5:3b
```

For OpenRouter, set `MODEL_PROVIDER=openrouter`, add `CLOUD_API_KEY`, and choose a currently available model in `CLOUD_MODEL`. `openrouter/free` is the default routing alias; availability can vary. For Nebius, set both `NEBIUS_API_KEY` and `NEBIUS_MODEL`.

When a model provider is active, the report and retrieved snippets are sent to that provider for analysis. Tavily queries include terms derived from the report. Use public or redacted issue text when sending data to hosted services.

## Use it from an application

IssueLens exposes a small JSON API. A maintainer dashboard or a GitHub `issues.opened` webhook can send a public issue URL for a read-only review:

```bash
curl http://127.0.0.1:8000/api/triage \
  -H 'Content-Type: application/json' \
  -d '{"issue_url":"https://github.com/anthropics/claude-code/issues/55006"}'
```

The response contains a status, report-field assessment, candidate issues, retrieved evidence, and suggested next steps. A webhook integration can display that response in a maintainer dashboard or save it as an internal triage note. Keep any GitHub token read-only and require a maintainer to verify the source links before acting. IssueLens itself has no GitHub write action.

For a deployed application, put the API behind your existing authentication and rate limits. Keep provider keys on the server and avoid forwarding private reports to external model or search services without an appropriate data policy.

## Deploy with Docker

The included `Dockerfile` builds the React frontend and serves it through FastAPI on port `7860`. Pass credentials as runtime environment variables or host secrets. Do not bake `.env` into the image.

Hugging Face ZeroGPU currently supports the Gradio SDK only, so it does not host this React + FastAPI build. Use a regular Docker host or an API model provider for this version. See the [ZeroGPU compatibility documentation](https://huggingface.co/docs/hub/en/spaces-zerogpu).

## Safety and limits

- Only public HTTPS GitHub repositories and issues are searched. Comments are not fetched.
- Search may be incomplete or rate-limited. No search result does not prove that an earlier report does not exist.
- Report-field checks and model assessments can be wrong. “Ready for a reproduction attempt” does not confirm a bug.
- Submitted code is never run, and GitHub is never modified.

## Project layout

```text
app.py                         Local API entrypoint
app/main.py                    FastAPI routes and frontend serving
frontend/src/                  React interface and styles
triage_agent/workflow.py       Report review and evidence assembly
triage_agent/retrieval.py      GitHub and Tavily retrieval
triage_agent/providers.py      Nebius, OpenRouter-compatible, Ollama, and mock inference
requirements.txt               Python dependencies
frontend/package.json          Frontend dependencies and scripts
```

## License

IssueLens is licensed under the [GNU General Public License v3.0](LICENSE).
