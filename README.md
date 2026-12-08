# AI Certification Academy

A no-dependency terminal and browser academy for:

- **GitHub Copilot GH-300 preparation**
- **ChatGPT/OpenAI developer readiness**
- **Claude Certified Architect — Foundations preparation**

The academy organizes current objectives into provider, domain, concept, usage,
scenario, example, exam tip, official source and practice-question views.

## Important certification scope

- GitHub Copilot is presented as official **GH-300** certification preparation.
- Claude is presented using the reviewed **Claude Certified Architect — Foundations**
  guide available in the local AI intelligence knowledge base.
- OpenAI is deliberately labeled **developer readiness, not a verified
  provider-wide certification** unless an official program is published by
  OpenAI.

Certification guides, prices, features and model names can change. Always use
the app's **Latest source status** view and the provider's official guide before
booking an exam or relying on a particular API/model feature.

## Curriculum coverage

### GitHub Copilot

- GH-300 objectives and study strategy
- Plans, model access and premium usage
- Inline suggestions, chat, CLI and sessions
- Agent mode, edits, coding agent and pull requests
- Copilot code review, Spaces and shared instructions
- Responsible AI, validation, bias and accessibility
- Prompting, zero/few-shot, repository context and iteration
- Code generation, testing, debugging and documentation
- Privacy, exclusions, public-code matching and IP handling
- Organization policy, audit, seats and troubleshooting

### ChatGPT / OpenAI readiness

- ChatGPT product versus API versus Codex
- Model selection and routing
- Chats, projects, files and authentication
- Instruction hierarchy and prompt injection
- Responses API, streaming, cancellation and structured outputs
- Tool/function calling, retries, limits and timeouts
- Vision, files and document processing
- Embeddings, vector stores and RAG
- Agents, Codex CLI, MCP and external tools
- Moderation, evaluation, cost, latency, privacy and observability

### Claude / Anthropic

- CCAR-F objective weights and study strategy
- Agent loops, stop reasons and tool-result rounds
- Coordinators, subagents, sessions, forks and decomposition
- Policy gates, hooks and result normalization
- Tool contracts, structured errors and MCP
- Least privilege and file/shell/edit safety
- CLAUDE.md hierarchy, skills, commands and path rules
- Plan mode, iteration, CI and independent review
- Structured output, extraction, retries and batches
- Context preservation, escalation, error propagation and provenance

## Terminal academy

PowerShell:

```powershell
python C:\Agents\aiCertificationAcademy\runManually.py
```

Git Bash:

```bash
python /c/Agents/aiCertificationAcademy/runManually.py
```

Ubuntu/WSL:

```bash
python3 /mnt/c/Agents/aiCertificationAcademy/runManually.py
cd /mnt/c/Agents/aiCertificationAcademy
./runManually.py
./runManuallyUi.sh
# If a copied filesystem lost executable bits:
bash ./runManuallyUi.sh
```

Navigate by provider, domain, topic, understand/example/quiz/studied, Next,
Back and Quit. Search all providers from the main menu.

Direct commands:

```powershell
python C:\Agents\aiCertificationAcademy\runManually.py --list --provider copilot
python C:\Agents\aiCertificationAcademy\runManually.py --provider copilot --topic copilot-gh-300-exam-structure-and-study-strategy --show
python C:\Agents\aiCertificationAcademy\runManually.py --provider chatgpt --topic chatgpt-prompt-injection-and-untrusted-content --quiz
python C:\Agents\aiCertificationAcademy\runManually.py --sources
python C:\Agents\aiCertificationAcademy\runManually.py --refresh-sources
python C:\Agents\aiCertificationAcademy\runManually.py --progress
```

Progress is stored locally in `.data/progress.json` and is intentionally ignored
by Git.

## Browser academy

PowerShell:

```powershell
python C:\Agents\aiCertificationAcademy\runManuallyUi.py
```

Chrome:

```powershell
python C:\Agents\aiCertificationAcademy\runManuallyUi.py --browser chrome
```

Firefox/Mozilla:

```powershell
python C:\Agents\aiCertificationAcademy\runManuallyUi.py --browser firefox
```

Git Bash:

```bash
./runManuallyUi.sh --browser chrome
```

Ubuntu/WSL:

```bash
python3 /mnt/c/Agents/aiCertificationAcademy/runManuallyUi.py --browser firefox
```

Browser features:

- provider and domain filtering
- full topic search
- Previous/Next navigation
- copyable examples
- one-question practice checks
- studied/completion progress
- official source links
- live source reachability/fingerprint refresh with graceful fallback
- Quit

The browser server binds to `127.0.0.1:8766` by default. Use `--port 0` to choose
an available port or `--no-browser` to start without opening a browser.

## Latest-topic policy

The catalog carries a reviewed baseline date and official source URLs. Refresh
checks only bounded public provider pages; failed or blocked URLs do not remove
the cached curriculum. A refresh result is a reachability/fingerprint signal,
not proof that an exam objective changed. The README and UI direct the learner
to the current official source for final exam and feature decisions.

Official anchors:

- GitHub Copilot GH-300:
  `https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/gh-300`
- GitHub Copilot documentation: `https://docs.github.com/en/copilot`
- OpenAI documentation: `https://platform.openai.com/docs/`
- OpenAI Academy: `https://academy.openai.com/`
- Codex CLI: `https://developers.openai.com/codex/cli/`
- Claude certification:
  `https://anthropic-partners.skilljar.com/claude-certified-architect-foundations-certification`
- Claude documentation: `https://docs.anthropic.com/en/docs/overview`
- Claude Code: `https://docs.anthropic.com/en/docs/claude-code/overview`

## Tests

```powershell
python -m unittest discover -s C:\Agents\aiCertificationAcademy\tests -v
```

No third-party Python package is required. Network access is used only when the
user explicitly selects a source refresh.

## Latest Updates capability

Use **Latest Updates** in either launcher, or run `python runManually.py --latest`. The standard-library-only checker visits at most six official HTTPS pages, records the checked-at UTC time, and stores results in ignored `.data/latest-updates.json`. It reports **ONLINE** or **FALLBACK**, an evidence-limited content-fingerprint change signal, why that source matters, and what to learn next. `--latest-cache` never accesses the network.

Official URLs checked:

- https://docs.github.com/en/copilot
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/gh-300
- https://github.blog/changelog/label/copilot/
- https://platform.openai.com/docs/
- https://developers.openai.com/changelog/
- https://docs.anthropic.com/en/docs/overview

The checker deliberately does not scrape or invent a latest release, feature, exam objective, date, price or model name. Fingerprints can show that page content changed but cannot explain the exact change; network/TLS failures show cached or bundled metadata instead. Open each official URL to verify authoritative details before study, exam or deployment decisions.
