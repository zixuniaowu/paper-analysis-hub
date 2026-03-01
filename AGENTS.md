# Repository Guidelines

## Project Structure & Module Organization
- Core APIs live in `paper_api_server.py`, using `paper_collector.py` (data ingestion) and `paper_analyzer.py` (GitHub/report generation). `papers_data.json` is the working datastore; backup before bulk edits.
- Web assets (`paper_research_hub.html`, `debug_*.html`, CSS/JS inline) sit in the repo root for static hosting via `http.server`.
- Generated summaries and visual assets reside in `analysis_reports/`, `paper_videos/`, and `analysis_management.html`; keep generated files out of reviews unless they illustrate a change.
- AgentScope experiments are isolated under `agentscope_project/`; Python demos depend on the editable `agentscope/` package created by `start.sh`.
- UI automation and regression coverage lives under `tests/`, using Playwright fixtures configured in `tests/conftest.py`.

## Build, Test, and Development Commands
- `python3 -m venv .venv && source .venv/bin/activate`: create an isolated environment before installing requirements.
- `pip install -r requirements.txt`: installs Flask, Playwright, `black`, `flake8`, and helper tooling.
- `python paper_api_server.py`: starts the API on `localhost:5002`; run this before UI tests.
- `python3 -m http.server 8080`: serves the HTML dashboard from the repo root for manual or automated checks.
- `pytest`: executes the Playwright-enabled suite; expect an HTML report at `tests/test_report.html`.
- `./start.sh interface` spins up the AgentScope interface if you need to validate cross-agent workflows.

## Coding Style & Naming Conventions
- Python modules use 4-space indentation, descriptive snake_case, and module-level docstrings; run `black .` and `flake8` before pushing.
- Prefer explicit function names that mirror API endpoints (e.g., `update_paper_status`), and preserve existing logging format.
- Front-end scripts embedded in HTML follow ES6 syntax; keep IDs/classes kebab-case to match current markup and CSS.

## Testing Guidelines
- Tests assume the API (port 5002) and static server (port 8080) are running; launch both before `pytest` to avoid timeouts.
- Tag new tests with `@pytest.mark.smoke` or `@pytest.mark.regression` to integrate with existing `pytest.ini` markers.
- Maintain deterministic fixtures in `tests/conftest.py`; update `expected_counts` when the dataset baseline changes and document the rationale in the PR.

## Commit & Pull Request Guidelines
- Follow the historical style: concise, Mandarin summaries in the indicative mood (e.g., `修復收藏功能並完成Hugging Face資源搜索`); keep subject lines < 60 characters.
- Each PR should outline scope, test evidence (`pytest` output or manual steps), impacted HTML assets, and link tracking issues when available.
- Attach screenshots or GIFs when UI changes affect `paper_research_hub.html` so reviewers can validate layout, and call out any regenerated analytics files.
