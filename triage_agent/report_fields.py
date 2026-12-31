"""Deterministic, BEE-inspired extraction of explicit report sections."""

import re

from triage_agent.schemas import IssueInput, MissingInformation, ReportParts


_FIELD_ALIASES = {
    "observed_behavior": {
        "actual behavior",
        "observed behavior",
        "what happened",
        "actual result",
        "observed result",
    },
    "expected_behavior": {"expected behavior", "expected result", "what should happen"},
    "steps_to_reproduce": {
        "steps to reproduce",
        "reproduction steps",
        "how to reproduce",
        "steps",
    },
    "version": {"version", "project version", "release", "commit", "commit hash"},
    "environment": {"environment", "system info", "operating system", "platform", "runtime"},
}
_ALIAS_TO_FIELD = {alias: field for field, aliases in _FIELD_ALIASES.items() for alias in aliases}


def _heading_name(line: str) -> str | None:
    candidate = re.sub(r"^\s{0,3}#{1,6}\s*", "", line).strip()
    candidate = re.sub(r"\s*[:：]\s*$", "", candidate).strip().casefold()
    return _ALIAS_TO_FIELD.get(candidate)


def extract_explicit_sections(text: str) -> dict[str, str]:
    """Return fields stated under recognizable labels; do not infer from free prose."""
    lines = text.splitlines()
    sections: dict[str, list[str]] = {}
    active: str | None = None

    for line in lines:
        inline = re.match(r"^\s*(?:#{1,6}\s*)?([^:：]{2,50})\s*[:：]\s*(.*?)\s*$", line)
        if inline:
            field = _ALIAS_TO_FIELD.get(inline.group(1).strip().casefold())
            if field:
                active = field
                sections.setdefault(field, [])
                if inline.group(2).strip():
                    sections[field].append(inline.group(2).strip())
                continue
            if re.match(r"^\s*#{1,6}\s", line):
                active = None
                continue

        field = _heading_name(line)
        if field:
            active = field
            sections.setdefault(field, [])
            continue
        if re.match(r"^\s*#{1,6}\s", line):
            active = None
            continue

        if active and line.strip():
            sections[active].append(line.strip())

    return {key: "\n".join(value).strip() for key, value in sections.items() if value}


def _present_but_vague(field: str, value: str) -> bool:
    text = " ".join(value.casefold().split())
    words = re.findall(r"[a-z0-9]+", text)
    if field == "observed_behavior":
        generic = (
            "it crashes",
            "it crash",
            "it fails",
            "it does not work",
            "it doesn't work",
            "not working",
            "something went wrong",
            "an error occurs",
        )
        return len(words) < 5 or any(text == phrase for phrase in generic) or ("error" in text and len(words) < 9)
    if field == "steps_to_reproduce":
        step_lines = [line for line in value.splitlines() if line.strip()]
        return len(words) < 7 or (len(step_lines) < 2 and not re.search(r"\b(first|then|after|before|when|while)\b", text))
    if field == "expected_behavior":
        generic = {"it should work", "works as expected", "should work", "it should save"}
        return len(words) < 5 or text in generic
    if field == "version":
        return text in {"latest", "current", "unknown", "n/a", "na", "not sure"}
    if field == "environment":
        generic_os = {"windows", "linux", "mac", "macos", "android", "ios"}
        return text in generic_os
    return False


def _narrative_clue(text: str, field: str) -> str | None:
    segments = [segment.strip(" \t-*•") for segment in re.split(r"(?<=[.!?])\s+|\n+", text) if segment.strip()]
    patterns = {
        "observed_behavior": r"\b(crash(?:es|ed)?|fail(?:s|ed|ure)?|error|exception|hang(?:s|ing)?|freez(?:e|es|ing)|timeout|unexpected|incorrect|shows|returns|prints)\b",
        "expected_behavior": r"\b(expected|should|supposed to|intended|want(?:s|ed)? to)\b",
        "steps_to_reproduce": r"\b(click|open|upload|enter|run|select|install|save|launch|navigate|press|after|then|while|when)\b",
    }
    pattern = patterns.get(field)
    if not pattern:
        return None
    for segment in segments:
        if re.search(pattern, segment, flags=re.IGNORECASE):
            return segment[:500]
    return None


def structure_report(issue: IssueInput) -> tuple[ReportParts, list[MissingInformation], str]:
    sections = extract_explicit_sections(issue.report)
    narrative_fields: set[str] = set()
    section_values = {
        "observed_behavior": issue.actual_behavior.strip() or sections.get("observed_behavior"),
        "expected_behavior": issue.expected_behavior.strip() or sections.get("expected_behavior"),
        "steps_to_reproduce": issue.steps_to_reproduce.strip() or sections.get("steps_to_reproduce"),
    }
    for field, value in list(section_values.items()):
        if not value:
            clue = _narrative_clue(issue.report, field)
            if clue:
                section_values[field] = clue
                narrative_fields.add(field)
    parts = ReportParts(
        observed_behavior=section_values["observed_behavior"],
        expected_behavior=section_values["expected_behavior"],
        steps_to_reproduce=section_values["steps_to_reproduce"],
        version=issue.version.strip() or sections.get("version"),
        environment=issue.environment.strip() or sections.get("environment"),
    )

    prompts = [
        (
            "observed_behavior",
            parts.observed_behavior,
            "What did you observe, including the exact output or error?",
            "The form field and recognized report headings did not provide the observed result.",
        ),
        (
            "expected_behavior",
            parts.expected_behavior,
            "What did you expect to happen?",
            "The form field and recognized report headings did not provide expected behavior.",
        ),
        (
            "steps_to_reproduce",
            parts.steps_to_reproduce,
            "Can you list the shortest steps that reproduce this behavior?",
            "No explicit reproduction steps were provided in the form or recognized headings.",
        ),
        (
            "version",
            parts.version.strip() or None if parts.version else None,
            "Which project version or commit did you test?",
            "The version field is empty.",
        ),
        (
            "environment",
            parts.environment.strip() or None if parts.environment else None,
            "Which operating system, runtime, and relevant dependency versions are involved?",
            "The environment field is empty.",
        ),
    ]
    gaps: list[MissingInformation] = []
    for field, value, question, reason in prompts:
        if field in narrative_fields:
            explanation = "A sentence in the freeform narrative may describe this field, but it is not separated or detailed enough to rely on as structured reproduction evidence."
            gaps.append(
                MissingInformation(
                    field=field,
                    status="present_but_vague",
                    explanation=explanation,
                    question=question,
                )
            )
        elif not value and issue.report.strip():
            gaps.append(
                MissingInformation(
                    field=field,
                    status="not_structured",
                    explanation="The report contains narrative text, but no explicit field or recognizable heading for this detail was identified. The detail may be present in the prose.",
                    question=f"Could you call out {field.replace('_', ' ')} explicitly so a maintainer can compare it?",
                )
            )
        elif not value:
            gaps.append(
                MissingInformation(
                    field=field,
                    status="missing",
                    explanation=reason,
                    question=question,
                )
            )
        elif _present_but_vague(field, value):
            explanation = (
                "The field is present, but it is too general to guide reproduction without more concrete detail."
            )
            if field == "observed_behavior":
                question = "What exact output, error text, or visible state did you observe?"
            elif field == "steps_to_reproduce":
                question = "What initial state or input is needed, and what happens at each step?"
            elif field == "expected_behavior":
                question = "What specific result should the project produce for this input?"
            elif field == "version":
                question = "Can you provide the exact version or commit hash?"
            elif field == "environment":
                question = "Can you include OS version, runtime version, and relevant dependency versions?"
            gaps.append(
                MissingInformation(
                    field=field,
                    status="present_but_vague",
                    explanation=explanation,
                    question=question,
                )
            )

    core_gaps = {"observed_behavior", "steps_to_reproduce"}
    core_ready = not any(item.field in core_gaps for item in gaps)
    assessment = "ready_for_maintainer_review" if core_ready and not gaps else "partial" if core_ready else "not_ready"
    return parts, gaps, assessment
