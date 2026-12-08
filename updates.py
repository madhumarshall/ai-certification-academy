from pathlib import Path
from latest_updates import UpdateChecker

SOURCES = (
    {"id":"copilot-docs","title":"GitHub Copilot documentation","url":"https://docs.github.com/en/copilot","why":"Documentation changes can affect supported workflows, policies and exam readiness.","learnNext":"Review agent, prompt, privacy and enterprise-policy guidance relevant to GH-300.","bundledAt":"2026-12-08"},
    {"id":"copilot-cert","title":"GitHub Copilot GH-300 study guide","url":"https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/gh-300","why":"The measured skills and exam objectives are the source of truth for preparation.","learnNext":"Compare the current objective list with the academy track and close gaps deliberately.","bundledAt":"2026-12-08"},
    {"id":"copilot-changelog","title":"GitHub Copilot changelog","url":"https://github.blog/changelog/label/copilot/","why":"Product rollout timing can change which Copilot capabilities are available in practice.","learnNext":"Pick one newly documented workflow and validate it in an authorized repository.","bundledAt":"2026-12-08"},
    {"id":"openai-docs","title":"OpenAI API documentation","url":"https://platform.openai.com/docs/","why":"API contracts, model guidance and safety recommendations can change independently of the academy baseline.","learnNext":"Review current model, Responses API and tool-calling guidance before implementation.","bundledAt":"2026-12-08"},
    {"id":"openai-developer-changelog","title":"OpenAI developer changelog","url":"https://developers.openai.com/changelog/","why":"Released platform capabilities may change evaluation, coding-agent and API learning priorities.","learnNext":"Read the official entry, then verify examples against the pinned project SDK version.","bundledAt":"2026-12-08"},
    {"id":"anthropic-docs","title":"Anthropic Claude documentation","url":"https://docs.anthropic.com/en/docs/overview","why":"Claude model, tool and agent guidance evolves and affects safe application design.","learnNext":"Review tool use, structured outputs and prompt-injection controls for your workload.","bundledAt":"2026-12-08"},
)

def update_checker(root: Path) -> UpdateChecker:
    return UpdateChecker(SOURCES, root / ".data" / "latest-updates.json", user_agent="ai-certification-academy/latest-updates")