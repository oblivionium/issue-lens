<div align="center">

# IssueLens

**Evidence-first issue investigation for open-source maintainers**

Check whether a report gives maintainers enough detail to attempt reproduction, find relevant project history, and see the evidence behind each suggestion. IssueLens leaves the decision with the maintainer.

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Gradio](https://img.shields.io/badge/Gradio-UI-F97316?style=flat-square&logo=gradio&logoColor=white)](https://www.gradio.app/)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg?style=flat-square)](LICENSE)

</div>

## Contents

<div align="center">

[Features](#features) · [How it works](#how-it-works) · [Quick start](#quick-start) · [Providers](#providers) · [ZeroGPU](#host-on-hugging-face-zerogpu) · [Safety](#safety-and-limits) · [Project layout](#project-layout)

</div>

## Features

- **Check reproducibility details.** Separate missing fields from vague details and useful narrative text that has no recognized heading.
- **Find project context.** Search same-repository issues with GitHub hybrid search. Optionally search public docs and release information with Tavily.
- **Compare reports with evidence.** Show source-linked candidate issues and verify model quotations against the supplied report and fetched issue body.
- **Keep maintainers in control.** GitHub access is read-only. IssueLens does not close issues, apply labels, post comments, run submitted code, or claim that a bug is confirmed.

## How it works

1. Paste a public GitHub issue URL, or enter the repository and report manually. A URL can fill blank repository, title, and report fields; your existing text is kept. Comments are not fetched.
2. A deterministic extractor checks observed behavior, expected behavior, reproduction steps, version, and environment. It marks details as missing, vague, or not explicitly structured instead of guessing.
3. GitHub hybrid issue search retrieves same-repository candidates. A text score ranks the shortlist; it does not decide whether issues are duplicates.
4. If `TAVILY_API_KEY` is configured, Tavily searches public documentation and related project context.
5. The selected model compares the report with candidates. Verified quotes and links are shown separately from model hypotheses. If inference is unavailable, candidates stay uncertain and the structural review remains available.

Each review separates **reported evidence**, **retrieved evidence**, and **inferred hypotheses**. No search result is not proof that no earlier issue exists.

## Technology

<div align="center">

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Gradio](https://img.shields.io/badge/Gradio-UI-F97316?style=for-the-badge&logo=gradio&logoColor=white)](https://www.gradio.app/)
[![Hugging Face](https://img.shields.io/badge/Hugging_Face-ZeroGPU-FFD21E?style=for-the-badge&logo=huggingface&logoColor=111111)](https://huggingface.co/docs/hub/en/spaces-zerogpu)

</div>

The interface and workflow are Python and Gradio. GitHub’s public issue API supplies repository history; Tavily is optional for documentation and release context. Model inference can use Nebius or Hugging Face ZeroGPU, with a deterministic mock path for local development.

## Quick start

Python 3.12 or newer is recommended.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python app.py
```

Open the local URL printed by Gradio. The example configuration uses `MODEL_PROVIDER=mock`, so you can explore the interface and report-structure review without model credentials. Public GitHub issue lookup still needs network access.

To try a review, paste a public issue URL or enter a repository URL, title, and report. Add version, environment, expected behavior, actual behavior, and reproduction steps when available.

## Providers

Configure local development in `.env`; on Hugging Face Spaces use Variables and Secrets.

| Setting | What it does |
| --- | --- |
| `MODEL_PROVIDER=mock` | Default. Runs deterministic report review; candidate relationships remain uncertain. |
| `MODEL_PROVIDER=zerogpu` | Uses the hosted Qwen model in a Hugging Face ZeroGPU Space. |
| `MODEL_ID=Qwen/Qwen2.5-3B-Instruct` | Model loaded by the ZeroGPU provider. |
| `MAX_CANDIDATES=5` | Candidate shortlist size, capped by the workflow. |
| `TAVILY_API_KEY` | Optional; enables public docs and troubleshooting searches. |
| `GITHUB_TOKEN` | Optional token for higher public GitHub API limits. Use read-only access. |
| `NEBIUS_API_KEY` and `NEBIUS_MODEL` | When both are set, Nebius Token Factory takes priority over `MODEL_PROVIDER`. |
| `NEBIUS_BASE_URL` | Optional Nebius endpoint override. Defaults to `https://api.tokenfactory.nebius.com/v1/`. |

Keep `.env` out of Git. API keys belong in local environment settings or Space Secrets, never in the issue form or source files. When an active model provider is used, report text and retrieved snippets are sent to that provider. Tavily queries can include terms derived from the report. Use public or redacted content.

## Host on Hugging Face ZeroGPU

The app can be deployed as a Gradio Space with `zero-a10g` suggested hardware. Its ZeroGPU path uses `Qwen/Qwen2.5-3B-Instruct`; only model inference requests GPU time. ZeroGPU is shared and quota-limited, so availability and current account eligibility can change. Check the [ZeroGPU documentation](https://huggingface.co/docs/hub/en/spaces-zerogpu) before deployment.

When creating the Space, put this metadata at the top of the Space repository’s own `README.md`:

```yaml
---
title: IssueLens — Evidence-first issue investigation
sdk: gradio
app_file: app.py
suggested_hardware: zero-a10g
---
```

1. Create a Gradio Space and select ZeroGPU hardware. A public Space makes its source code public.
2. Add `MODEL_PROVIDER=zerogpu`, `MODEL_ID=Qwen/Qwen2.5-3B-Instruct`, and `MAX_CANDIDATES=5` as Variables.
3. Add `TAVILY_API_KEY` as a Secret if you want documentation search. `GITHUB_TOKEN` is optional and should be read-only.
4. For Nebius inference, add `NEBIUS_API_KEY` and `NEBIUS_MODEL` as Secrets. Nebius takes priority when both are set.
5. Push the project to the Space repository. `app.py` starts the interface and loads the model when ZeroGPU is selected and Nebius is not configured.

The mock provider remains available for local development when ZeroGPU is unavailable or its quota is exhausted.

## Safety and limits

- IssueLens uses GitHub read endpoints only. It does not modify repositories or execute submitted code.
- Issue URL ingestion reads the issue title and body, not comments or pull requests. Search and body retrieval can be incomplete or rate-limited.
- Tavily is optional. Retrieved pages can be irrelevant; source links are provided for manual review.
- Candidate ranking is deterministic, but model assessments are not calibrated. Exact-quote checks can reject useful paraphrases. A candidate without a fetched issue body cannot be promoted to a possible duplicate.
- Report-field heuristics can misread unusual wording. “Ready for maintainer review” means there is enough detail to attempt reproduction; it does not verify the bug.

## Project layout

```text
app.py                         Gradio entrypoint
web/ui.py                      Issue intake and evidence review interface
triage_agent/report_fields.py  Deterministic report-structure checks
triage_agent/retrieval.py      GitHub and Tavily retrieval
triage_agent/workflow.py       Evidence validation and review assembly
triage_agent/providers.py      Nebius, ZeroGPU, and mock provider selection
triage_agent/zerogpu_model.py  Qwen inference for ZeroGPU
requirements.txt               Python dependencies
.env.example                   Local configuration template
LICENSE                        GNU General Public License, version 3
```

## License

IssueLens is licensed under the [GNU General Public License v3.0](LICENSE).
