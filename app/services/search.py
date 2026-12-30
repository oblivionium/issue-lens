import requests
from tavily import TavilyClient

from app.config import Settings
from app.schemas import IssueReport, SearchReference


def find_related_sources(report: IssueReport, settings: Settings) -> list[SearchReference]:
    repo = str(report.repository_url).rstrip("/")
    repo_path = repo.removeprefix("https://github.com/").removeprefix("http://github.com/")
    issue_text = (report.actual_behavior or report.report).replace("\n", " ").strip()
    queries = [
        f'site:github.com/{repo_path}/issues "{report.title}"'[:390],
        f'site:github.com "{report.title}" {issue_text[:150]}'[:390],
    ]

    references: list[SearchReference] = []
    seen_urls: set[str] = set()
    for query in queries:
        search_body = {
            "query": query,
            "search_depth": "basic",
            "max_results": 5,
            "include_domains": ["github.com"],
        }
        if settings.tavily_api_key:
            response = TavilyClient(api_key=settings.tavily_api_key).search(**search_body)
        else:
            response = requests.post(
                "https://api.tavily.com/search",
                headers={"X-Tavily-Access-Mode": "keyless"},
                json=search_body,
                timeout=20,
            )
            response.raise_for_status()
            response = response.json()
        for item in response.get("results", []):
            url = item.get("url")
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            references.append(
                SearchReference(
                    title=item.get("title") or url,
                    url=url,
                    snippet=(item.get("content") or "")[:1200],
                )
            )

    return references[:8]
