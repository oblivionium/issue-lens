# Existing issue-triage projects: problem analysis

Research reviewed on 31 December 2026. This compares the behavior described in the linked issue, project READMEs, and platform documentation. README claims and small in-repository evaluations are not independent production benchmarks.

## 1. The failure IssueLens should be built around

The most useful concrete failure is in [Claude Code issue #55006](https://github.com/anthropics/claude-code/issues/55006). A reporter says a text-similarity bot called three thematically related reports duplicates even though the claims, evidence, and time periods differed. The reporter describes the downstream cost: they wrote a rebuttal, reacted to the bot, and still expected a maintainer to reconcile several issue bodies. They also proactively distinguish this proposal from another related issue about removing auto-close: one asks to replace the similarity heuristic; the other asks to remove automatic closure. The page marks #55006 “not planned”; it is one reporter's account, not an official Anthropic confirmation or a representative error-rate study, and the page does not establish why it was closed.

The technical distinction is important: retrieval similarity answers “which old reports should I inspect?” It does not answer “do these reports describe the same defect?” Raising a similarity threshold trades false positives for missed candidates. A second model can help compare candidates, but it cannot rescue a relevant report that retrieval never found, and a model verdict can still sound certain while being wrong.

The strongest workflow suggested by this case is:

1. Retrieve candidates broadly and cheaply.
2. Compare the new report and each candidate on concrete claims: observed behavior, expected behavior, reproduction trigger, version, environment, time/regression window, and evidence.
3. Show both overlap and differences with links to the source text.
4. Use “possible duplicate,” “related,” and “not enough evidence” as distinct outcomes. Keep the decision with a person.

## 2. Project-by-project findings

### GitHub Agentic Workflows: AI issue triage

The [gallery workflow](https://github.github.io/gh-aw/gallery/ai-issue-triage/) covers a broad end-to-end checklist: completeness, related issue lookup, type and priority, duplicate-versus-related reasoning, coding-agent readiness, and focused questions. Its analysis is read-only; constrained safe outputs perform GitHub writes. The docs themselves recommend advisory reports and human review before consequential labels or routing.

**Risk:** the workflow's safe-output boundary constrains what actions can happen, but it does not prove the classification is correct. It can still label a real report incorrectly. It also asks a bot to assess a fairly broad set of decisions in one pass, so users need visible evidence and a correction path. Its labels have side effects in downstream automation, and the docs warn that labels must exist before the workflow applies them.

**Lesson:** separate a trustworthy analysis from any mutation. Our first version should return a review artifact only, with no GitHub write token, label, comment, or close action.

### issuesort

[issuesort](https://github.com/Sev7nOfNine/issuesort) embeds the title and body, compares against open issues by cosine similarity, reports items above a configurable threshold, and uses an LLM to suggest labels. It can run as a CLI or GitHub Action and can post comments or apply labels. Its README explicitly says issue text is sent to the configured model provider.

**Risks:** an embedding score is a ranking signal, not a duplicate probability. A threshold such as `0.83` does not establish that two issues share the same root claim. The documented search is against open issues, so closed, fixed, or rejected history is outside that candidate set. Action use requests issue write permission even if label application is turned off in the example. Sending report bodies to a third-party model creates a privacy boundary. The repository's current license is “MIT + NO CLAUDE LICENSE,” which excludes Anthropic and its affiliates and is source-available rather than OSI-approved open source; do not reuse its code without resolving license compatibility.

**Lesson:** use similarity only to select candidates, show the score as a retrieval hint, and compare the contents before making a relationship claim. State what data leaves the app.

### repo-assistant

[repo-assistant](https://github.com/guillermoscript/repo-assistant) syncs issues, uses embeddings and a two-stage retrieval/LLM judge, supports duplicate/possible-duplicate labels, comment commands, cross-repo use, and an opt-in 72-hour auto-closer. It has a useful human override idea: removal/reopen/reply/reaction can interrupt the closer. It also publishes a 13-scenario self-evaluation with 13/13 results, including only three duplicate cases and two threshold-edge cases.

**Risks:** the grace period and override signals reduce harm but do not make automated closure safe; an unobserved or misunderstood disagreement can still let a false positive close a valid report. The evaluation is encouraging but small and self-run against the project's own setup, so it cannot support broad accuracy claims. The documented setup combines a GitHub App, Node 20+, PostgreSQL with pgvector, and an OpenAI account. The README says the project is still in its initial, local stage, which makes operational maturity a separate question from feature count.

**Lesson:** record corrections, but never equate “no one objected within a window” with “the model was right.” Build an evaluation set with independent labels and enough related-but-not-duplicate cases.

### bug-triage-copilot

[Bug Triage Copilot](https://github.com/amirosla/bug-triage-copilot) receives GitHub webhooks, queues work in RQ/Redis, stores data in PostgreSQL/pgvector, redacts common secret patterns, asks an LLM for summary/priority/labels/questions, finds semantic neighbors, and can post comments or labels. It validates model JSON and retries a repair prompt.

**Risks:** this is a substantial service stack for a first-pass single-report demo. The documented secret masking is regex-based, which is useful but cannot guarantee that every secret or private detail is removed. The original issue body is stored. A retry that asks the same model to repair its own output is format recovery, not an independent correctness check. Per-repository similarity thresholds still need calibration. The project describes itself as “production-grade,” but that wording is not evidence of measured field accuracy.

**Lesson:** keep the first slice small, minimize storage, make data handling explicit, validate every structured field, and distinguish format validity from factual validity.

### oss-triage-copilot

[OSS Triage Co-pilot](https://github.com/rooshyp/oss-triage-copilot) is the closest architectural overlap: it ingests closed issues/PRs, builds local embeddings and per-repository retrieval, asks Claude to classify only retrieved candidates, rejects citations outside the candidate set, and keeps replies read-only. It also documents a prior rate-limit bug where ingestion could wait up to an hour before failing.

**Documented limitations:** ingestion is newest-first and bounded by a limit, does not incrementally sync, and must be rerun; the “resolution comment” is heuristically the last comment before closure and may not explain the resolution; there is no auth layer; and an Anthropic key is required to triage. GitHub tokens are recommended because anonymous API limits can be exhausted on real comment histories.

**Lesson:** validate that a cited issue actually exists in the retrieved set, but also validate that the quoted passage supports the exact claim. Make incomplete/stale repository history visible. An issue's final comment is not necessarily its resolution.

### BEE (Bug rEport analyzEr)

[BEE](https://github.com/sea-lab-wm/bee-tool) is valuable non-LLM prior art. It classifies issue type and structures observed behavior (OB), expected behavior (EB), and steps to reproduce (S2R), using fastText and SVM sentence classifiers. It can identify missing elements without asking an LLM to invent them.

**Risks:** the repository documents an older stack (Java 8, Node 14, CoreNLP 3.9), a separate CoreNLP server, and a public HTTP API endpoint. Its labels are limited to bug/enhancement/question and OB/EB/S2R; it is not a semantic duplicate adjudicator. The GPL-3.0 license and old runtime make it unsuitable to copy into a small hackathon app without deliberate license and maintenance work.

**Lesson:** implement a small, deterministic extractor ourselves: parse common issue-template headings, preserve the original text, and report field presence/absence without claiming that a field is substantively sufficient. Use the model for ambiguous comparisons, not basic form bookkeeping.

### GitHub Issue Triage Bot (IsmaelMartinez)

The [GitHub Issue Triage Bot](https://github.com/IsmaelMartinez/github-issue-triage-bot) is important prior art for the reproducibility angle. Its README describes pure template parsing for missing sections (no AI), retrieval over project documentation and historical issues, and feedback from maintainers/reporters. It says it does not auto-label, close, or assign. The current README also says the experiment is being retired: semantic recall over full issue history was the capability that proved useful in practice and is moving into a local index / GitHub's native search.

**Risks and lessons:** the demonstrated implementation requires a GitHub App with issue, contents, and PR read/write permissions, plus Go, Docker, Terraform, GCP Cloud Run, Neon/pgvector, and a Gemini budget. That is a lot of infrastructure for a personal hackathon demo and broader permissions than a read-only report reviewer needs. The project's own retirement note is useful evidence that an all-in-one bot is not necessarily the durable value; exact missing-template feedback and repository-history recall are smaller capabilities worth retaining. Missing section detection still only measures whether a template section is filled; it does not establish whether the contents are actionable.

### Probot Stale

[Probot Stale](https://github.com/probot/stale) is non-AI process automation: it marks and closes inactive issues/PRs after a configured interval. The repository was archived in 2023. It is not a direct competitor in reproducibility analysis, but it shows why activity-based cleanup should remain separate from judgments about whether a bug is real or resolved. Silence is not evidence that a report is invalid.

## 3. Shared problems and design decisions

Issue search itself is now a commodity too. GitHub made semantic/hybrid issue search generally available in April 2026, with REST/GraphQL API access, and began previewing in-form duplicate suggestions in June ([GA announcement](https://github.blog/changelog/2026-04-02-improved-search-for-github-issues-is-now-generally-available/), [duplicate suggestions preview](https://github.com/orgs/community/discussions/199395)). That means IssueLens should not lead with “we find similar issues”; it needs to explain whether the report gives enough reproducibility evidence and what precise detail would resolve uncertainty. Use GitHub's issue search for repository history and Tavily for docs, changelogs, release notes, and discussions that GitHub's issue index does not cover.

| Repeated problem | Why it harms maintainers/reporters | Decision for our build |
| --- | --- | --- |
| Similarity treated as a verdict | Adjacent symptoms get called duplicates; a threshold moves errors instead of understanding them. | Retrieval ranks candidates; a separate comparator returns duplicate, related, or uncertain with supporting and contradicting evidence. |
| High-confidence language without calibrated evidence | A fluent explanation can make a weak match look settled. | Confidence must be low when fields or candidate text are missing; scores are not probabilities unless calibrated. |
| Open-only or stale candidate corpus | Fixed/rejected reports and new cases can be missed. | Include open and closed public issue history where available; show the indexing limit and retrieval failure. |
| Missing details guessed from prose | A model can fabricate reproduction steps or expected behavior. | Deterministic field extraction keeps source spans; absent values remain absent and become questions. |
| Automatic writes in the first pass | A false duplicate can silence a reporter or trigger other automation. | Read-only output; no GitHub write credentials or automatic closure. |
| Little representative evaluation | A tiny self-authored suite can make weak behavior look perfect. | Hand-label duplicate, related, distinct, incomplete, and contradictory cases; report false-duplicate precision separately from candidate recall. |
| Data leaves the repository | Reports may contain private logs, tokens, or unreleased product details. | Redact common secrets, minimize payload, disclose providers, and use only public/synthetic data in the demo. Regex redaction is defense-in-depth, not a guarantee. |

The system should not promise that a model can verify whether a bug is real. It can say what the report claims, what prior evidence resembles it, what differs, and what evidence is missing.

### Research on report quality

The 2020 *Empirical Software Engineering* paper [The significance of bug report elements](https://link.springer.com/article/10.1007/S10664-020-09882-Z) interviewed 35 developers, surveyed 305, and mined issues from 250 popular GitHub projects. It reports that over 70% of reports lacked one or more examined elements; it also found statistically significant relationships between several elements and resolution time across subsets of projects. This supports investing in report quality, but it is a 2020 study and its associations do not establish that asking an AI for more fields causes faster resolution.

The 2022 [Android reproduction study](https://people.ece.ubc.ca/mjulia/publications/Reproduction_of_Bug_Reports_for_Android_Apps_2022.pdf) examined 180 reproducible Android-app reports. It reports that 92% had at least one missing reproduction step and 74% had a step that compressed multiple app operations into one description. This is strong evidence that “a steps field is nonempty” is a weak completeness check, but the numbers are Android-specific and should not be presented as rates for all OSS issue trackers.

## 4. Free GPU hosting for the demo

[Hugging Face ZeroGPU](https://huggingface.co/docs/hub/en/spaces-zerogpu) is the best currently documented free GPU-hosting fit for a demo. A free personal account in good standing (verified email and account older than 30 days) can host up to two Gradio ZeroGPU Spaces. The shared `large` GPU is half an RTX Pro 6000 Blackwell with 48 GB VRAM. The free quota is 5 GPU minutes per day, reset 24 hours after first use, and requests share a queue. ZeroGPU is Gradio-only.

That makes it reasonable for a short hackathon demo if the account qualifies, but it is not an always-on free inference server. The app must visibly handle cold starts, queue delay, exhausted quota, and fallback output. A public Gradio Space has visible source, so do not place secrets or private issue data in source or fixtures; choose visibility intentionally and store keys as Space secrets. If the account does not meet eligibility, use local/mock development until a qualifying account or Nebius credits are available; do not claim a free notebook session is stable production hosting.

**Implementation update, 31 December 2026:** the app now uses React/Vite with FastAPI. The current ZeroGPU documentation limits ZeroGPU Spaces to Gradio, so the React/FastAPI app does not use that hosting path. Current inference choices are mock/rules, local Ollama, an OpenAI-compatible cloud endpoint, or Nebius. A future ZeroGPU demo would need a separate Gradio interface or an external inference service.

## 5. Build direction

Build an **evidence-first issue investigation copilot**, not another automatic label bot:

1. Deterministically extract observed behavior, expected behavior, reproduction steps, version, and environment, preserving the reporter's wording and source location.
2. Assess reproducibility detail quality: a field can be present but still be too vague. Ask focused, answerable questions about the missing precondition, input, version, environment, or observed error without making up facts.
3. Search via Tavily and public GitHub issue history; distinguish retrieval candidates from adjudicated matches.
4. Compare the new report with the best candidates on shared and differing claims, including version/regression evidence when supplied.
5. Separate reported evidence, retrieved evidence, and inferred hypotheses in the UI. Use an explicit uncertain outcome when either side lacks evidence.
6. Keep the workflow read-only. It evaluates reproducibility information; it does not try to run arbitrary code or claim it reproduced a bug.
7. Keep inference behind a provider adapter: use local Ollama or an OpenAI-compatible cloud endpoint while Nebius access is pending; keep deterministic fallback available. ZeroGPU is not part of the current React/FastAPI build because its hosting SDK is Gradio-only.

The differentiation is not “AI issue triage,” which these projects already do. It is a maintainer-facing evidence report that assesses whether the supplied report is actually reproducible, compares historical candidates without treating similarity as proof, and separates known facts from hypotheses. Some prior projects cover individual parts of this workflow, so the claim must stay narrow and be demonstrated with measured examples.

GitHub now offers both semantic issue search and inline duplicate suggestions, so any prototype that retrieves prior reports must show what it adds after retrieval: report quality analysis, evidence provenance, and clarification questions tied to the actual missing reproduction condition.

## Source quality notes

- The #55006 issue is a concrete first-person failure report, but one case does not establish prevalence. Its “not planned” state does not tell us whether the maintainers agreed or disagreed with its diagnosis.
- Product READMEs document intended features; they do not independently establish quality. Repo Assistant's published 13-scenario score is a useful smoke suite, not an external benchmark.
- The Reddit discussion about AI drive-by PRs is anecdotal and concerns pull requests rather than issue reports. It illustrates maintainer cost and context-fit concerns, not a measured rate.
- The pasted “Issue Envoy” URL (`issueenvoy.com`) currently redirects to Isoplane, a .NET/WebAssembly hosting project. It does not substantiate an issue-triage product claim and is excluded from this comparison.
