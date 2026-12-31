---
title: IssueLens — Evidence-first Issue Investigation Copilot
sdk: gradio
app_file: app.py
suggested_hardware: zero-a10g
---

# IssueLens — Evidence-first Issue Investigation Copilot

Challenge 3 prototype for Hack the New Year 2027. It helps maintainers investigate a growing stream of issues, including AI-generated reports, by checking reproducibility details and comparing the report with public context. It does not decide that a bug is real, close an issue, apply labels, or run submitted code.

## What the review separates

- **Reported:** fields and sections explicitly present in the supplied report. The extractor is deterministic and does not fill missing details by guessing.
- **Retrieved:** issues found by GitHub's public issue search and context from Tavily searches for project documentation, changelogs, and troubleshooting material.
- **Inferred:** a model's pairwise comparison and a reproducibility readiness assessment. Candidate citations are accepted only when their quoted text appears in the supplied report and retrieved issue body.

The readiness check distinguishes a missing field from a field that is present but too vague. For example, “click Save; it crashes” is not treated as sufficient reproduction detail; the review can ask for the starting state, input, exact error, project version, and environment. These are questions for the reporter, not assumptions about the cause.

## Workflow

1. Paste report fields or provide a public GitHub issue URL. With a URL, the app reads the issue title and original body through GitHub's public REST API and fills fields the user left blank. Comments are not ingested.
2. A BEE-inspired deterministic extractor checks explicit observed behavior, expected behavior, and reproduction-step sections. It preserves narrative text and marks unstructured or vague details without claiming they were absent.
3. GitHub's hybrid issue search retrieves same-repository issue candidates. A small deterministic text score only ranks these candidates for review; it never labels one a duplicate.
4. Tavily searches public documentation, changelogs, and troubleshooting context. If no Tavily key is configured, this context search is skipped and shown as a limitation.
5. Nebius or the ZeroGPU model compares the report with candidates. A duplicate candidate needs quotes verified against both the submitted report and a fetched issue body. Similar titles or embeddings alone are not enough.
6. The UI shows missing and vague reproduction details, source links, overlap and differences, confidence, and limitations. The maintainer makes the final decision.

GitHub access is read-only. The app uses only `issues` read endpoints; it does not need or request an issue-write token. URLs from search results are validated before any issue-body fetch. Retrieved text and report text are treated as untrusted data.

## Free GPU hosting: Hugging Face Spaces ZeroGPU

The intended free hosted model path is a Gradio Space on Hugging Face ZeroGPU. The model is `Qwen/Qwen2.5-3B-Instruct`; `@spaces.GPU` wraps only inference while the Gradio app handles intake and retrieval.

ZeroGPU is shared, queued GPU compute, not a dedicated always-on GPU server. Hugging Face currently documents **5 GPU minutes per day for a free account**, resetting 24 hours after first use. Free personal accounts need a verified email and an account older than 30 days, and may host up to two ZeroGPU Spaces. Capacity and queue time are not guaranteed. When inference fails or the quota is exhausted, IssueLens returns a deterministic, low-confidence review and marks the fallback in the response. See the [ZeroGPU guide](https://huggingface.co/docs/hub/en/spaces-zerogpu) for current limits.

To deploy:

1. Create a public Gradio Space on an eligible personal account and choose `ZeroGPU` hardware (`zero-a10g`). The Space code will be public; keep all keys in Space Settings > Secrets.
2. Add `TAVILY_API_KEY` as a secret. Without it, public docs/changelog retrieval is skipped.
3. Add `GITHUB_TOKEN` as an optional secret with only public/read access if you need higher GitHub API limits. No write permissions are needed.
4. Add `MODEL_PROVIDER=zerogpu` as a Space variable. Keep `MODEL_ID=Qwen/Qwen2.5-3B-Instruct` unless you choose a compatible model.
5. Push the repository to the Space. Its `app.py` launches the Gradio UI and loads the model at startup, as required by ZeroGPU's recommended pattern.

If the account does not meet ZeroGPU eligibility or the daily GPU quota is insufficient, do not present Colab or a notebook tunnel as a stable API host. Local development can continue with the `mock` provider; Nebius becomes the hosted inference provider once hackathon credits are available.

## Nebius integration

Nebius Token Factory is the planned hosted inference backend for the final project. Set `NEBIUS_API_KEY`, `NEBIUS_MODEL`, and optionally `NEBIUS_BASE_URL` in Space Secrets/Variables or a local `.env`. When all required Nebius fields are set, Nebius takes priority over ZeroGPU. Until access is available, the ZeroGPU model or deterministic fallback can support the prototype, and the intended Nebius route is documented here.

## Local development

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python app.py
```

The local `.env.example` sets `MODEL_PROVIDER=mock`, so the app works without provider credentials. Set `TAVILY_API_KEY` to enable live context retrieval. `MODEL_PROVIDER=zerogpu` is intended for a ZeroGPU Space, not a local Intel Arc runtime.

## Output and limits

`analyze_issue()` accepts `repository_url`, `issue_url`, `title`, `report`, `steps_to_reproduce`, `expected_behavior`, `actual_behavior`, `version`, and `environment`. The Gradio UI calls the same function used by the workflow layer.

The duplicate path is intentionally conservative. GitHub search and Tavily may miss prior work; issue bodies may be inaccessible or rate-limited; model citations may fail verification. A candidate without a fetched issue body cannot be promoted to `possible_duplicate`. “Potentially actionable” means a maintainer has the main report details to attempt reproduction, not that the bug is confirmed.

The project is a prototype, not a validated classifier. Report-field heuristics can mark unusual but useful reports as vague; maintainers should review those prompts and provide examples to evaluate before automation is considered.

## Research notes

See [the existing-project analysis](docs/existing-project-analysis.md) and [the competitive scan](docs/competitive-scan.md) for prior-art findings and product rationale.
