"""Gradio Space entrypoint for the investigation copilot."""

from triage_agent.settings import get_settings

_settings = get_settings()
if _settings.model_provider.casefold() == "zerogpu" and not (
    _settings.nebius_api_key and _settings.nebius_model
):
    # Load weights at Space startup; ZeroGPU recommends module-scope CUDA placement.
    from triage_agent import zerogpu_model  # noqa: F401

from triage_agent.workflow import analyze_issue
from web.ui import CSS, THEME, build_ui


demo = build_ui(analyze_issue)
demo.queue(default_concurrency_limit=2)

if __name__ == "__main__":
    demo.launch(theme=THEME, css=CSS)
