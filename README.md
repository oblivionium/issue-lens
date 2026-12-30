# QueueLens

QueueLens is a starter app for Hack the New Year 2027, Challenge 3: Open-Source Maintenance. It gives a maintainer a cautious first pass over a bug report by searching public GitHub discussions, highlighting missing reproduction details, and summarizing the available evidence.

## What’s here

- A small FastAPI app with a browser-based report form.
- Tavily searches public GitHub results for related issues and discussions. Search works in keyless mode for early development; an API key can be added later for higher limits.
- A local Ollama model reviews the report alongside those results when available. If Ollama is not running, transparent rules-based triage still works.
- Nebius Token Factory takes over inference when `NEBIUS_API_KEY` and `NEBIUS_MODEL` are configured.
- The review includes a confidence label, references, missing information, and suggested next steps.
- The app does not execute submitted code or automatically label or close issues.

## Setup

Python 3.12 or newer is recommended. The project venv is already present in this workspace.

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Set these values in `.env`:

- `LOCAL_MODEL`: defaults to `granite4:tiny-h`, served by Ollama at `LOCAL_BASE_URL`.
- `TAVILY_API_KEY`: optional. Without it, the app uses Tavily’s keyless Search endpoint, which is free and rate-limited.
- `NEBIUS_API_KEY` and `NEBIUS_MODEL`: optional until Nebius credits are available. When both are set, Nebius handles inference.
- `LOCAL_BASE_URL`: defaults to `http://127.0.0.1:11434/v1/`. It can point to Ollama or another OpenAI-compatible local server.
- `NEBIUS_BASE_URL`: defaults to `https://api.tokenfactory.nebius.com/v1/`.

To use the local model, install Ollama if needed. Start the service in one terminal:

```bash
ollama serve
```

Then download the model in another terminal:

```bash
ollama pull granite4:tiny-h
```

QueueLens can also run without Ollama by using its rules-based first pass. The default Granite 4 Tiny-H model is an Apache 2.0 MoE model with 7B total parameters and 1B active parameters; Ollama lists its Q4 download at about 4.2 GB. A smaller dense option is `qwen3:4b`, listed at about 2.5 GB.

## Intel Arc GPU and remote inference

QueueLens only needs an OpenAI-compatible chat endpoint, so `LOCAL_BASE_URL` can point to an inference server on this machine or through an SSH tunnel.

Intel’s WSL2 checks are `ls -l /dev/dxg` and `clinfo -l`; the first should show the WSL GPU device and the second should list an Intel GPU. In the current workspace, `/dev/dxg` is absent and `clinfo` lists no device, so this WSL session cannot use the GPU yet. The Windows host does detect the Arc 140T. Intel’s current WSL guide says to update the Windows GPU driver and restart WSL when `/dev/dxg` is missing. See [Intel’s WSL2 GPU setup](https://www.intel.com/content/www/us/en/developer/articles/tool/pytorch-prerequisites-for-intel-gpu/2-15.html).

For direct Intel GPU inference in WSL, `llama.cpp` has a SYCL/Level Zero backend and an OpenAI-compatible `llama-server`. It requires the Intel user-mode runtime and oneAPI toolkit; see the [SYCL backend guide](https://github.com/ggml-org/llama.cpp/blob/master/docs/backend/SYCL.md) and [server API guide](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md). Point `LOCAL_BASE_URL` at that server and set `LOCAL_MODEL` to its model alias.

To use the other laptop without exposing its inference port on the network, run Ollama there and create a local SSH forward from this WSL machine:

```bash
ssh -N -L 11435:127.0.0.1:11434 <ssh-host-alias>
```

Then set `LOCAL_BASE_URL=http://127.0.0.1:11435/v1/` in `.env`. Use a `LOCAL_MODEL` name that is pulled on the remote laptop. The SSH host alias still needs to be supplied before a tunnel can be started.

Start the development server:

```bash
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000>. The API schema is available at <http://127.0.0.1:8000/docs>.

## First-pass flow

1. The reporter or maintainer enters the issue and reproduction context.
2. Tavily searches public GitHub pages using the repository, title, and observed behavior.
3. A local model reviews the report and search snippets as untrusted data, or the app uses a rules-based first pass if Ollama is unavailable. Nebius Token Factory replaces local inference when configured.
4. QueueLens displays which analysis path ran and the original search links so a maintainer can verify them.

Search results are leads rather than proof. The model is instructed to avoid claiming a bug is confirmed and to identify uncertainty. API credentials stay on the server in `.env`; the browser never receives them.

## API

`POST /api/triage` accepts JSON with `repository_url`, `title`, and `report`. Optional fields are `steps_to_reproduce`, `expected_behavior`, `actual_behavior`, `version`, and `environment`.

`GET /api/health` reports the configured Tavily access mode and inference path without exposing secret values.

## Next build steps

- Add a human review queue and capture maintainer feedback on triage quality.
- Improve duplicate matching with repository-specific issue metadata and links.
- Add examples for common missing reproduction details by language and framework.
- Measure false duplicate suggestions and time saved before expanding automation.
