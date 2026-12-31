"""Gradio interface for a cautious, evidence-led issue review."""

from __future__ import annotations

import html
from collections.abc import Callable
from typing import Any
from urllib.parse import urlsplit

import gradio as gr


AnalysisFunction = Callable[[dict[str, str]], dict[str, Any]]

FORM_FIELDS = (
    "issue_url",
    "repository_url",
    "title",
    "report",
    "steps_to_reproduce",
    "expected_behavior",
    "actual_behavior",
    "version",
    "environment",
)

STATUS_LABELS = {
    "possible_duplicate": "Possible duplicate",
    "related_reports": "Related reports found",
    "needs_reproduction": "Needs reproduction details",
    "potentially_actionable": "Ready for maintainer review",
    "insufficient_information": "More information needed",
}

SOURCE_LABELS = {
    "huggingface_zerogpu": "Hugging Face ZeroGPU",
    "zero_gpu": "Hugging Face ZeroGPU",
    "nebius": "Nebius",
    "local_model": "Local model",
    "mock": "Demo fallback (mock)",
    "rules": "Rules-based fallback",
}

RELATIONSHIP_LABELS = {
    "possible_duplicate": "Possible duplicate",
    "related": "Related, distinct report",
    "not_duplicate": "Not a duplicate",
    "uncertain": "Needs human comparison",
}

CSS = """
:root { --ink: #15231e; --muted: #65736c; --line: #dce4df; --paper: #f3f6f2; --green: #176b50; }
body { background: var(--paper); }
.gradio-container { max-width: 1180px !important; }
.hero { padding: 24px 0 18px; }
.hero h1 { letter-spacing: -0.045em; }
.hero p { color: var(--muted); max-width: 760px; line-height: 1.55; }
.panel { border: 1px solid var(--line); border-radius: 16px; }
.review-card { color: var(--ink); }
.review-top { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 14px; }
.pill { display: inline-block; padding: 5px 10px; border-radius: 999px; background: #e7f1ea; color: #16583f; font-size: 12px; font-weight: 700; }
.pill-neutral { background: #edf0ee; color: #48564f; }
.review-summary { font-size: 16px; line-height: 1.6; margin: 0 0 18px; }
.review-section { margin-top: 22px; }
.review-section h3 { margin: 0 0 9px; font-size: 13px; letter-spacing: .07em; text-transform: uppercase; color: var(--muted); }
.part-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
.part, .candidate, .item, .evidence-card { border: 1px solid var(--line); border-radius: 11px; padding: 12px; background: #fff; }
.part strong, .candidate strong { display: block; margin-bottom: 6px; font-size: 12px; }
.part p, .candidate p, .item p, .evidence-card p { margin: 0; color: #405048; white-space: pre-wrap; overflow-wrap: anywhere; line-height: 1.5; font-size: 13px; }
.candidate-grid, .list-grid { display: grid; gap: 9px; }
.evidence-grid { display: grid; gap: 9px; }
.evidence-card h4 { margin: 0 0 6px; font-size: 12px; }
.evidence-link { display: inline-block; margin-top: 8px; color: var(--green); font-size: 12px; font-weight: 700; }
.evidence-tag { display: inline-block; margin-top: 8px; padding: 3px 7px; border-radius: 999px; background: #f6edda; color: #70581e; font-size: 10px; font-weight: 700; }
.quality-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.candidate-title { color: var(--ink); font-size: 14px; font-weight: 700; text-decoration: none; }
.candidate-title:hover { color: var(--green); text-decoration: underline; }
.candidate-meta { margin: 7px 0 9px !important; color: var(--muted) !important; font-size: 11px !important; }
.candidate h4 { margin: 12px 0 5px; font-size: 11px; text-transform: uppercase; color: var(--muted); letter-spacing: .06em; }
.candidate ul { margin: 4px 0; padding-left: 18px; color: #405048; font-size: 12px; line-height: 1.5; }
.quiet { color: var(--muted); font-size: 13px; line-height: 1.5; }
.caution { border-left: 3px solid #aa7b24; background: #fbf6e9; padding: 10px 12px; border-radius: 7px; color: #5c4a24; font-size: 12px; line-height: 1.5; }
.error-card { padding: 14px; border: 1px solid #e7b8ae; background: #fff2ef; color: #762d24; border-radius: 10px; }
.review-card a { overflow-wrap: anywhere; }
@media (max-width: 760px) { .part-grid, .quality-grid { grid-template-columns: 1fr; } }
"""


def _text(value: Any, fallback: str = "") -> str:
    if value is None:
        return fallback
    if isinstance(value, (str, int, float)):
        cleaned = str(value).strip()
        return cleaned or fallback
    return fallback


def _safe(value: Any, fallback: str = "") -> str:
    return html.escape(_text(value, fallback), quote=True)


def _safe_link(value: Any) -> str | None:
    raw = _text(value)
    try:
        parts = urlsplit(raw)
    except ValueError:
        return None
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        return None
    return html.escape(raw, quote=True)


def _github_issue_url(value: str) -> bool:
    try:
        parts = urlsplit(value.strip())
    except ValueError:
        return False
    path = [segment for segment in parts.path.split("/") if segment]
    return (
        parts.scheme == "https"
        and parts.netloc.casefold() in {"github.com", "www.github.com"}
        and len(path) == 4
        and path[2] == "issues"
        and path[3].isdigit()
    )


def _github_repo_url(value: str) -> bool:
    try:
        parts = urlsplit(value.strip())
    except ValueError:
        return False
    path = [segment for segment in parts.path.split("/") if segment]
    return (
        parts.scheme == "https"
        and parts.netloc.casefold() in {"github.com", "www.github.com"}
        and len(path) >= 2
    )


def _string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [_text(item) for item in value if _text(item)]


def _render_list(values: list[str], empty: str) -> str:
    if not values:
        return f'<p class="quiet">{html.escape(empty)}</p>'
    return '<div class="list-grid">' + "".join(
        f'<div class="item"><p>{html.escape(value)}</p></div>' for value in values
    ) + "</div>"


def _render_evidence_items(value: Any) -> str:
    items = _string_list(value)
    if not items:
        return ""
    return "<ul>" + "".join(f"<li>{html.escape(item)}</li>" for item in items) + "</ul>"


def _render_evidence_group(value: Any, empty: str, *, inferred: bool = False) -> str:
    if not isinstance(value, list) or not value:
        return f'<p class="quiet">{html.escape(empty)}</p>'

    cards: list[str] = []
    for index, item in enumerate(value, 1):
        if isinstance(item, dict):
            title = _safe(item.get("title"), _text(item.get("field"), f"Evidence {index}"))
            body = _safe(
                item.get("text"),
                _text(item.get("snippet"), _text(item.get("claim"), "No detail was provided.")),
            )
            source_url = _safe_link(item.get("url"))
        else:
            title = f"Evidence {index}"
            body = _safe(item, "No detail was provided.")
            source_url = None

        link = (
            f'<a class="evidence-link" href="{source_url}" target="_blank" rel="noopener noreferrer">Open source ↗</a>'
            if source_url
            else ""
        )
        tag = '<span class="evidence-tag">Hypothesis · verify</span>' if inferred else ""
        cards.append(
            f'<article class="evidence-card"><h4>{title}</h4><p>{body}</p>{link}{tag}</article>'
        )
    return '<div class="evidence-grid">' + "".join(cards) + "</div>"


def _render_gap(gap: Any, index: int) -> str:
    if isinstance(gap, dict):
        field = _safe(gap.get("field"), f"Reproducibility gap {index}")
        explanation = _safe(
            gap.get("explanation"),
            _text(gap.get("reason"), "The report does not establish this detail clearly."),
        )
        question = _safe(gap.get("question"), "")
        raw_status = _text(gap.get("status"), "uncertain").lower()
        if raw_status in {"missing", "absent", "not_provided"}:
            label = "Missing"
        elif raw_status in {"vague", "partial", "unclear", "ambiguous", "present_but_vague"}:
            label = "Present but vague"
        elif raw_status in {"present", "clear", "sufficient"}:
            label = "Present"
        elif raw_status in {"not_structured", "unstructured"}:
            label = "Not explicitly structured"
        else:
            label = "Uncertain"
        question_html = f'<p class="candidate-meta">Ask: {question}</p>' if question else ""
        return (
            f'<div class="item"><div class="review-top"><span class="pill pill-neutral">{label}</span></div>'
            f'<strong>{field}</strong><p>{explanation}</p>{question_html}</div>'
        )
    if _text(gap):
        return (
            '<div class="item"><div class="review-top"><span class="pill pill-neutral">Uncertain</span></div>'
            f'<p>{_safe(gap)}</p><p class="candidate-meta">The response did not say whether this detail is absent or merely vague.</p></div>'
        )
    return ""


def _gap_status(gap: Any) -> str:
    if not isinstance(gap, dict):
        return "missing"
    return _text(gap.get("status"), "missing").lower().replace("-", "_")


def _unique_gaps(values: list[Any]) -> list[Any]:
    unique: list[Any] = []
    seen: set[tuple[str, str]] = set()
    for value in values:
        if isinstance(value, dict):
            key = (_text(value.get("field")).casefold(), _text(value.get("explanation")).casefold())
        else:
            key = ("", _text(value).casefold())
        if key != ("", "") and key not in seen:
            seen.add(key)
            unique.append(value)
    return unique


def _render_candidate(candidate: Any, index: int) -> str:
    if not isinstance(candidate, dict):
        return ""

    title = _safe(candidate.get("title"), f"Candidate {index}")
    snippet = _safe(candidate.get("snippet"), "No source snippet was provided.")
    rationale = _safe(candidate.get("rationale"), "No comparison rationale was provided.")
    relationship = _text(candidate.get("relationship"), "uncertain")
    relationship_label = html.escape(RELATIONSHIP_LABELS.get(relationship, "Needs human comparison"))
    href = _safe_link(candidate.get("url"))
    if href:
        title_html = f'<a class="candidate-title" href="{href}" target="_blank" rel="noopener noreferrer">{title}</a>'
    else:
        title_html = f'<strong>{title}</strong>'

    evidence_for = _render_evidence_items(candidate.get("evidence_for"))
    evidence_against = _render_evidence_items(candidate.get("evidence_against"))
    comparison = f"<p>{rationale}</p>"
    if evidence_for:
        comparison += f"<h4>Evidence in common</h4>{evidence_for}"
    if evidence_against:
        comparison += f"<h4>Candidate-side evidence</h4>{evidence_against}"

    return (
        '<article class="candidate">'
        f'<div class="review-top"><span class="pill">{relationship_label}</span></div>'
        f"{title_html}"
        f'<p class="candidate-meta">{snippet}</p>'
        f"{comparison}"
        "</article>"
    )


def render_review(result: Any) -> str:
    """Render a tolerant, escaped HTML view of the triage response."""
    if not isinstance(result, dict):
        return '<div class="error-card">The review service returned an unreadable response. Try again.</div>'
    if result.get("error"):
        error = _safe(result.get("error"), "The review service could not complete the request.")
        details = _string_list(result.get("details"))
        details_html = _render_list(details, "No additional details were provided.")
        return (
            '<div class="error-card"><strong>Could not finish this review.</strong>'
            f'<p>{error}</p>{details_html}</div>'
        )

    status = _text(result.get("status"), "insufficient_information")
    status_label = html.escape(STATUS_LABELS.get(status, "Needs human review"))
    confidence = _text(result.get("confidence"), "low").lower()
    if confidence not in {"low", "medium", "high"}:
        confidence = "low"
    source_key = _text(result.get("analysis_source"), "unreported")
    source = html.escape(SOURCE_LABELS.get(source_key, source_key.replace("_", " ").title()))
    summary = _safe(result.get("summary"), "No summary was returned.")

    parts = result.get("report_parts")
    parts = parts if isinstance(parts, dict) else {}
    part_labels = (
        ("Observed behavior", parts.get("observed_behavior")),
        ("Expected behavior", parts.get("expected_behavior")),
        ("Reproduction steps", parts.get("steps_to_reproduce")),
    )
    part_html = "".join(
        f'<div class="part"><strong>{label}</strong><p>{_safe(value, "Not clearly identified in the report.")}</p></div>'
        for label, value in part_labels
    )

    candidates = result.get("candidates")
    rendered_candidates = []
    if isinstance(candidates, list):
        rendered_candidates = [
            rendered
            for index, candidate in enumerate(candidates, 1)
            if (rendered := _render_candidate(candidate, index))
        ]
    candidate_html = "".join(rendered_candidates) or (
        '<p class="quiet">No useful public candidate surfaced. That does not establish that no duplicate exists.</p>'
    )

    reproducibility = result.get("reproducibility")
    reproducibility = reproducibility if isinstance(reproducibility, dict) else {}
    assessment = _text(reproducibility.get("assessment"), "not provided")
    assessment_labels = {
        "not_ready": "Not ready to reproduce",
        "partial": "Partially reproducible",
        "ready_for_maintainer_review": "Enough detail for a maintainer to try",
    }
    assessment_label = html.escape(assessment_labels.get(assessment, assessment.replace("_", " ").title()))

    missing_info = result.get("missing_information")
    missing_info = missing_info if isinstance(missing_info, list) else []
    gaps = reproducibility.get("gaps")
    gaps = gaps if isinstance(gaps, list) else []
    all_gaps = _unique_gaps([*missing_info, *gaps])
    missing_gaps = [
        item for item in all_gaps if _gap_status(item) in {"missing", "absent", "not_provided"}
    ]
    vague_gaps = [
        item
        for item in all_gaps
        if _gap_status(item) in {"vague", "partial", "unclear", "ambiguous", "present_but_vague"}
    ]
    uncertain_gaps = [
        item
        for item in all_gaps
        if _gap_status(item)
        not in {"missing", "absent", "not_provided", "vague", "partial", "unclear", "ambiguous", "present_but_vague"}
    ]
    missing_html = "".join(_render_gap(item, index) for index, item in enumerate(missing_gaps, 1)) or (
        '<p class="quiet">No required field was explicitly marked missing.</p>'
    )
    vague_html = "".join(_render_gap(item, index) for index, item in enumerate(vague_gaps, 1)) or (
        '<p class="quiet">No present-but-vague field was identified. This does not prove the report is complete.</p>'
    )
    uncertain_html = "".join(_render_gap(item, index) for index, item in enumerate(uncertain_gaps, 1))
    uncertain_section = (
        f'<section class="review-section"><h3>Uncertain assessment</h3><div class="list-grid">{uncertain_html}</div></section>'
        if uncertain_html
        else ""
    )

    evidence_groups = result.get("evidence_groups")
    evidence_groups = evidence_groups if isinstance(evidence_groups, dict) else {}
    reported = evidence_groups.get("reported")
    if not isinstance(reported, list):
        reported = [f"{label}: {_text(value)}" for label, value in part_labels if _text(value)]
    retrieved = evidence_groups.get("retrieved")
    if not isinstance(retrieved, list):
        retrieved = candidates if isinstance(candidates, list) else []
    inferred = evidence_groups.get("inferred")

    next_steps = _render_list(
        _string_list(result.get("suggested_next_steps")),
        "No next step was returned. Review the report and source links manually.",
    )
    limitations = _render_list(
        _string_list(result.get("limitations")),
        "Search and model output can be incomplete. Treat matches as leads, not proof.",
    )

    return (
        '<section class="review-card">'
        f'<div class="review-top"><span class="pill">{status_label}</span>'
        f'<span class="pill pill-neutral">{html.escape(confidence.title())} confidence</span>'
        f'<span class="pill pill-neutral">Analysis: {source}</span></div>'
        f'<p class="review-summary">{summary}</p>'
        '<div class="caution">This is a triage aid, not a verdict that a bug is real. Similar symptoms can have different causes, and no search result does not rule out a duplicate.</div>'
        '<section class="review-section"><h3>Report quality and reproducibility</h3>'
        f'<div class="review-top"><span class="pill pill-neutral">Reproducibility: {assessment_label}</span></div>'
        '<div class="quality-grid">'
        f'<div><h3>Missing fields</h3><div class="list-grid">{missing_html}</div></div>'
        f'<div><h3>Present but vague</h3><div class="list-grid">{vague_html}</div></div>'
        '</div>'
        f'{uncertain_section}'
        '</section>'
        '<section class="review-section"><h3>Report structure · observed / expected / reproduction</h3>'
        f'<div class="part-grid">{part_html}</div></section>'
        '<section class="review-section"><h3>Evidence groups</h3>'
        '<div class="quality-grid">'
        f'<div><h3>Reported evidence</h3>{_render_evidence_group(reported, "No structured reported evidence was returned; use the report fields above.")}</div>'
        f'<div><h3>Retrieved evidence</h3>{_render_evidence_group(retrieved, "No external source was retrieved. That is not evidence that no related report exists.")}</div>'
        '</div>'
        f'<div class="review-section"><h3>Inferred hypotheses · verify before acting</h3>{_render_evidence_group(inferred, "No hypotheses were returned.", inferred=True)}</div>'
        '</section>'
        '<section class="review-section"><h3>Supporting context · related issues</h3>'
        '<p class="quiet">Candidates add context; they do not establish a duplicate. Compare the evidence in common with the evidence that differs before making that call.</p>'
        f'<div class="candidate-grid">{candidate_html}</div></section>'
        '<section class="review-section"><h3>Suggested next steps</h3>'
        f'{next_steps}</section>'
        '<section class="review-section"><h3>Limits and cautions</h3>'
        f'{limitations}</section>'
        '</section>'
    )


def render_error(error: Exception) -> str:
    detail = html.escape(str(error).strip()[:400])
    if not detail:
        detail = "No diagnostic details were returned."
    return (
        '<div class="error-card"><strong>Could not finish this review.</strong>'
        '<p>Try again. If the problem continues, check the server or model configuration.</p>'
        f'<p>{detail}</p></div>'
    )


def build_ui(analyze_issue: AnalysisFunction) -> gr.Blocks:
    """Build the public Gradio interface around an injected analysis function."""

    def run_review(*values: str) -> str:
        payload = dict(zip(FORM_FIELDS, values, strict=False))
        issue_url = payload.get("issue_url", "").strip()
        if issue_url:
            if not _github_issue_url(issue_url):
                return render_error(ValueError("Use a public GitHub issue URL such as https://github.com/owner/repo/issues/123."))
        else:
            if not _github_repo_url(payload.get("repository_url", "")):
                return render_error(ValueError("Enter a public GitHub repository URL or paste a public issue URL."))
            if len(payload.get("title", "").strip()) < 4:
                return render_error(ValueError("Add a clear issue title (at least 4 characters)."))
            if len(payload.get("report", "").strip()) < 20:
                return render_error(ValueError("Add at least 20 characters describing the report."))
        try:
            return render_review(analyze_issue(payload))
        except Exception as error:  # UI boundary: keep the page usable on provider failures.
            return render_error(error)

    sample_values = (
        "",
        "https://github.com/example/widget",
        "Settings dialog freezes after upgrading to 2.4.1",
        "After upgrading from 2.3.8 to 2.4.1 on Windows 11, opening Settings makes the window stop responding for about 20 seconds. It then recovers, but the options panel is blank. This started after the upgrade; I have not found a workaround.",
        "1. Install version 2.4.1 on Windows 11.\n2. Open the application.\n3. Select Settings from the menu.",
        "The settings panel should open and show the available options.",
        "The application freezes briefly and the panel is blank when it recovers.",
        "2.4.1",
        "Windows 11 24H2; x64; upgraded from 2.3.8",
    )

    with gr.Blocks(
        title="IssueLens · Evidence-first issue investigation",
        theme=gr.themes.Soft(primary_hue="emerald", secondary_hue="slate"),
        css=CSS,
    ) as demo:
        gr.Markdown(
            "# IssueLens\n"
            "## Make a bug report easier to investigate.\n"
            "Assess reproducibility first: what the report says, which critical details are missing or vague, and what to ask next. Related issues are supporting context, not the verdict.\n\n"
            "Free hosted GPU time can be quota-limited or temporarily unavailable. The result shows which provider ran; demo and rules-based fallbacks are labeled explicitly.",
            elem_classes=["hero"],
        )
        with gr.Row(equal_height=False):
            with gr.Column(scale=6, min_width=320):
                with gr.Group(elem_classes=["panel"]):
                    gr.Markdown("### 01 · Issue report\nPaste a public GitHub report or describe the issue you are reviewing.")
                    issue_url = gr.Textbox(
                        label="Public GitHub issue URL (optional)",
                        placeholder="https://github.com/owner/project/issues/123",
                        lines=1,
                        info="When provided, the agent fetches the public issue and uses it to fill blank report fields. You can still edit or add context below.",
                    )
                    repository_url = gr.Textbox(
                        label="Repository URL",
                        placeholder="https://github.com/owner/project",
                        lines=1,
                    )
                    title = gr.Textbox(label="Issue title", placeholder="What happened?", lines=1)
                    report = gr.Textbox(
                        label="Report details",
                        placeholder="Describe the observed behavior and what you tried.",
                        lines=6,
                    )
                    with gr.Row():
                        version = gr.Textbox(label="Project version", placeholder="e.g. 2.4.1")
                        environment = gr.Textbox(label="Environment", placeholder="OS, runtime, relevant dependencies")
                    steps_to_reproduce = gr.Textbox(
                        label="Steps to reproduce",
                        placeholder="Numbered steps, if known",
                        lines=4,
                    )
                    with gr.Row():
                        expected_behavior = gr.Textbox(label="Expected behavior", lines=3)
                        actual_behavior = gr.Textbox(label="Actual behavior", lines=3)
                    gr.Markdown(
                        "The issue URL must be public. Do not include access tokens, private data, or confidential issue text. "
                        "The reviewer does not run submitted code or change GitHub."
                    )
                    with gr.Row():
                        review_button = gr.Button("Fetch and investigate", variant="primary")
                        sample_button = gr.Button("Load demo report", variant="secondary")

            with gr.Column(scale=7, min_width=360):
                with gr.Group(elem_classes=["panel"]):
                    gr.Markdown("### 02 · Evidence review\nThe output is a draft for a maintainer to verify.")
                    review_output = gr.HTML(
                        '<p class="quiet">Submit a report to see related sources, evidence differences, and the next details to request.</p>'
                    )

        inputs = [
            issue_url,
            repository_url,
            title,
            report,
            steps_to_reproduce,
            expected_behavior,
            actual_behavior,
            version,
            environment,
        ]
        review_button.click(run_review, inputs=inputs, outputs=review_output)
        sample_button.click(lambda: sample_values, outputs=inputs)

        gr.Markdown(
            "IssueLens uses public references as leads. A maintainer makes the decision about whether reports describe the same problem.",
            elem_classes=["quiet"],
        )

    return demo
