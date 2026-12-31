# Challenge 3: existing work and IssueLens direction

Research snapshot: 30 December 2026. This is a quick scan of public project descriptions, not a full feature or security audit.

## What already exists

| Project | Main approach | What IssueLens should learn from it |
| --- | --- | --- |
| [GitHub Issue Forms](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/configuring-issue-templates-for-your-repository) | Repository-maintained YAML forms collect structured information such as version, environment, and reproduction details. | Better intake forms help, but they do not themselves compare a report with public discussions or explain what evidence is still missing. |
| [gh-issue-triager](https://github.com/o-dace/gh-issue-triager) | Read-only CLI that uses a local LLM to classify public open issues and write a Markdown report with possible duplicates. Its documented duplicate pass compares issue titles. | Local, read-only triage is already established prior art. IssueLens should make its evidence and follow-up questions more useful than a label or title match. |
| [TriageFlow](https://github.com/tuan2k33/TriageFlow) | Repository-wide local analysis of issue and PR history for duplicates, stale or fixed reports, competing PRs, and label suggestions. It writes proposals rather than changing GitHub. | Repository history is valuable for duplicate checks. Keep any report snippets untrusted and never run reporter code as part of this project. |
| [Bug Triage Copilot](https://github.com/amirosla/bug-triage-copilot) | GitHub App with LLM summaries, missing-detail questions, embedding-based duplicate search, secret redaction, dashboard, and optional comments or labels. | A broad AI triage app is not a novel pitch. Its GitHub App, database, queue, and vector search also create more setup than a single-report intake review. |
| [jev-triage](https://github.com/ashafizullah/jev-triage) | GitHub App classifies and scores issues, checks completeness and duplicates, applies labels/comments, and records maintainer corrections. | Automation and a correction loop already exist. IssueLens can focus on a transparent human review step instead of competing on automatic actions. |
| [GitHub Issue Triage Agent](https://github.com/shambhavichaurasia/github-issue-triage-agent) | Read-only agent for public issues that searches repository code and proposes labels, confidence, rationale, and a draft reply for human review. | Read-only suggestions are useful but not unique. IssueLens can keep its output centered on linked issue evidence and concrete reproduction gaps. |

## Product decision

Do not pitch IssueLens as a generic AI labeler or claim that it can determine whether a bug is real. Existing projects already classify, find duplicates, ask for missing details, and sometimes write back to GitHub.

Focus IssueLens on **evidence-led intake review for one incoming bug report**:

1. A maintainer pastes a report and repository URL; the app does not need GitHub write permissions.
2. Tavily searches public GitHub discussions and returns linked results with snippets.
3. The model produces a short review card: what the report says, which related reports may matter, what reproduction details are missing, and what the maintainer could ask next.
4. Every match is framed as a lead. The app does not close, label, or comment on issues and does not execute submitted code.

The distinction is the lightweight single-report workflow and visible evidence trail, not a claim of unique duplicate-detection technology. Compare this framing against a small hand-reviewed set of incomplete, potentially repeated, and sufficiently detailed reports before adding automatic actions.

## Nebius and Tavily in this project

Tavily is the retrieval step: it finds public references that the review card can show and link. Nebius Token Factory is the intended hosted inference step that interprets the report and retrieved snippets. While credits are pending, the app can use its local model, an optional OpenAI-compatible cloud provider, or rules-based output; document the planned Nebius route and keep its configured path ready. Organizer guidance shared with the team says delayed credits will not be penalized and mock responses are acceptable meanwhile.

Challenge 3's safety constraint is part of the design: do not claim more than the supplied evidence verifies, and treat code from strangers as unsafe to run.
