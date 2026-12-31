"""Tavily candidate discovery plus deterministic GitHub issue hydration/ranking."""

from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from urllib.parse import urlparse

import requests
from tavily import TavilyClient

from triage_agent.schemas import IssueInput, ReportParts
from triage_agent.settings import Settings


@dataclass
class Candidate:
    candidate_id: str
    title: str
    url: str
    snippet: str
    body: str
    body_fetched: bool
    state: str | None
    score: float

    def prompt_dict(self) -> dict[str, str | float | None]:
        return {
            "candidate_id": self.candidate_id,
            "title": self.title,
            "url": self.url,
            "state": self.state,
            "snippet": self.snippet,
            "issue_body": self.body[:6000],
            "issue_body_fetched": self.body_fetched,
            "retrieval_score": round(self.score, 3),
        }


@dataclass
class RetrievedSource:
    title: str
    url: str
    snippet: str
    source: str


def _repo_slug(repository_url: str) -> tuple[str, str] | None:
    parsed = urlparse(repository_url)
    if parsed.scheme != "https" or parsed.hostname not in {"github.com", "www.github.com"}:
        return None
    parts = [part for part in parsed.path.split("/") if part]
    if len(parts) < 2:
        return None
    owner, repo = parts[:2]
    return owner, repo.removesuffix(".git")


def _issue_ref(url: str) -> tuple[str, str, int] | None:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in {"github.com", "www.github.com"}:
        return None
    parts = [part for part in parsed.path.split("/") if part]
    if len(parts) != 4 or parts[2] != "issues" or not parts[3].isdigit():
        return None
    return parts[0], parts[1], int(parts[3])


def _tokens(text: str) -> set[str]:
    stop = {
        "about", "after", "again", "against", "could", "from", "have", "issue", "issues",
        "into", "more", "other", "same", "should", "their", "there", "these", "those",
        "using", "when", "where", "which", "while", "with", "would", "your",
    }
    return {word for word in re.findall(r"[a-z0-9]+", text.casefold()) if len(word) > 2 and word not in stop}


def _overlap(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def _score(issue: IssueInput, parts: ReportParts, title: str, text: str) -> float:
    issue_title = _tokens(issue.title)
    candidate_title = _tokens(title)
    issue_claim = _tokens(" ".join(filter(None, [parts.observed_behavior, parts.expected_behavior, parts.steps_to_reproduce])))
    candidate_claim = _tokens(text)
    title_jaccard = _overlap(issue_title, candidate_title)
    body_jaccard = _overlap(issue_claim, candidate_claim)
    title_ratio = SequenceMatcher(None, issue.title.casefold(), title.casefold()).ratio()
    # Ranking only selects a short review set; this number never determines duplicate status.
    return 0.45 * title_jaccard + 0.40 * body_jaccard + 0.15 * title_ratio


def _fetch_issue_body(owner: str, repo: str, number: int, settings: Settings) -> tuple[str, str | None]:
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"
    try:
        response = requests.get(
            f"https://api.github.com/repos/{owner}/{repo}/issues/{number}",
            headers=headers,
            timeout=12,
        )
        if response.status_code != 200:
            return "", None
        data = response.json()
        if "pull_request" in data:
            return "", None
        return str(data.get("body") or "")[:8000], str(data.get("state") or "unknown")
    except requests.RequestException:
        return "", None


def fetch_seed_issue(issue_url: str, settings: Settings) -> tuple[dict[str, str] | None, str | None]:
    """Fetch one public GitHub issue supplied by URL; never fetch PRs or arbitrary hosts."""
    issue_ref = _issue_ref(issue_url)
    if not issue_ref:
        return None, "Issue URL must be a public GitHub issue URL ending in /issues/<number>."
    owner, repo, number = issue_ref
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"
    try:
        response = requests.get(
            f"https://api.github.com/repos/{owner}/{repo}/issues/{number}",
            headers=headers,
            timeout=12,
        )
        if response.status_code == 404:
            return None, "GitHub could not load this issue. It may be private, deleted, or mistyped."
        if response.status_code == 403:
            return None, "GitHub API rate limit or access policy prevented loading this issue."
        response.raise_for_status()
        data = response.json()
        if "pull_request" in data:
            return None, "The supplied URL is a pull request, not an issue."
        return {
            "repository_url": f"https://github.com/{owner}/{repo}",
            "issue_url": f"https://github.com/{owner}/{repo}/issues/{number}",
            "title": str(data.get("title") or ""),
            "report": str(data.get("body") or ""),
            "state": str(data.get("state") or "unknown"),
        }, None
    except requests.RequestException:
        return None, "GitHub could not be reached to load the supplied issue."


def retrieve_candidates(
    issue: IssueInput,
    parts: ReportParts,
    settings: Settings,
) -> tuple[list[Candidate], list[RetrievedSource], list[str]]:
    warnings: list[str] = []
    slug = _repo_slug(str(issue.repository_url))
    if not slug:
        return [], [], ["Only public HTTPS GitHub repository URLs can be searched."]

    owner, repo = slug
    claim = parts.observed_behavior or issue.report
    claim_words = " ".join(sorted(_tokens(claim))[:12])
    found: dict[str, dict[str, str]] = {}
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"
    safe_title = issue.title[:100].replace('"', " ")
    queries = [f'repo:{owner}/{repo} is:issue "{safe_title}"']
    claim_terms = sorted(_tokens(claim))[:10]
    if claim_terms:
        queries.append(f"repo:{owner}/{repo} is:issue {' '.join(claim_terms)}")
    try:
        for query in queries:
            response = requests.get(
                "https://api.github.com/search/issues",
                params={"q": query, "per_page": 10, "sort": "created", "order": "desc", "search_type": "hybrid"},
                headers=headers,
                timeout=12,
            )
            if response.status_code == 403:
                warnings.append("GitHub issue search was rate-limited; same-repository history may be incomplete.")
                break
            response.raise_for_status()
            for item in response.json().get("items", []):
                url = str(item.get("html_url") or "").split("?", 1)[0].rstrip("/")
                issue_ref = _issue_ref(url)
                if not issue_ref or tuple(part.casefold() for part in issue_ref[:2]) != (owner.casefold(), repo.casefold()):
                    continue
                found.setdefault(
                    url,
                    {
                        "title": str(item.get("title") or url)[:240],
                        "snippet": str(item.get("body") or "")[:1800],
                    },
                )
    except requests.RequestException:
        warnings.append("GitHub issue search failed; same-repository history may be incomplete.")

    context_sources: list[RetrievedSource] = []
    if not settings.tavily_api_key:
        warnings.append("Tavily key is not configured; documentation and release-note search was skipped.")
    else:
        context_queries = [
            f'"{owner}/{repo}" {issue.title} documentation changelog release notes',
            f'"{owner}/{repo}" {claim_words} troubleshooting docs' if claim_words else f'"{owner}/{repo}" {issue.title} docs',
        ]
        seen_context: set[str] = set()
        try:
            client = TavilyClient(api_key=settings.tavily_api_key)
            for query in context_queries:
                result = client.search(query=query[:390], search_depth="basic", max_results=6)
                for item in result.get("results", []):
                    url = str(item.get("url") or "").split("?", 1)[0].rstrip("/")
                    issue_ref = _issue_ref(url)
                    same_repo_issue = issue_ref and tuple(part.casefold() for part in issue_ref[:2]) == (owner.casefold(), repo.casefold())
                    if not url or url in seen_context or same_repo_issue:
                        continue
                    seen_context.add(url)
                    context_sources.append(
                        RetrievedSource(
                            title=str(item.get("title") or url)[:240],
                            url=url,
                            snippet=str(item.get("content") or "")[:1200],
                            source="tavily",
                        )
                    )
        except Exception:
            warnings.append("Tavily documentation search failed or was rate-limited.")

    candidates: list[Candidate] = []
    for url, item in found.items():
        issue_ref = _issue_ref(url)
        if not issue_ref:
            continue
        candidate_owner, candidate_repo, number = issue_ref
        body, state = _fetch_issue_body(candidate_owner, candidate_repo, number, settings)
        text = body or item["snippet"]
        candidates.append(
            Candidate(
                candidate_id=f"{candidate_owner}/{candidate_repo}#{number}",
                title=item["title"],
                url=url,
                snippet=(body or item["snippet"]).strip()[:1200],
                body=text,
                body_fetched=state is not None and bool(body.strip()),
                state=state,
                score=_score(issue, parts, item["title"], text),
            )
        )

    candidates.sort(key=lambda candidate: candidate.score, reverse=True)
    if not candidates:
        warnings.append("GitHub search found no same-repository issue candidates. This does not show that no earlier report exists.")
    if candidates and any(candidate.state is None for candidate in candidates):
        warnings.append("Some candidate issue bodies could not be fetched from GitHub; those comparisons use search snippets only.")
    return candidates[: max(1, min(settings.max_candidates, 8))], context_sources[:8], warnings
