# AI Tech Consultant

Three connected local services: a help-center Knowledge Brain, a human-reviewed Inbox Agent, and a meeting-to-scope workflow. Task 2 and Task 3 use the Brain HTTP API; they do not duplicate its knowledge store.

## Run (Windows)

Requires Python 3.11+, Node.js 20+, and an Anthropic API key.

1. Copy `.env.example` to `.env`; set `ANTHROPIC_API_KEY` locally. Never commit or share the key.
2. Install dependencies:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   py -m pip install -r task1\requirements.txt -r task3\requirements.txt
   cd task2; npm install; cd ..
   ```
3. Run `.\start.ps1`, open http://localhost:8000, and choose **Sync help center**.

The UI connects to the Brain (`:8000`), Inbox (`:8001`), and Scope (`:8002`). The initial crawl is sequential and rate-limited; later sitemap checks run daily. SQLite runtime data is local and excluded from Git. Do not expose this unauthenticated demo publicly.

## API at a glance

All endpoints use JSON; each service has `GET /health`. Brain: `POST /api/ask` (grounded answer, citations, escalation and metrics), `POST /api/sync`, `GET /api/tickets`, and `POST /api/tickets/{id}/resolve`. Inbox: `POST /api/draft`, `POST /api/feedback`, and `GET /api/learning`. Scope: `POST /api/scope` and `POST /api/scope/revise`. Model/network failures return errors, not fallback answers. Scope output always requires human approval. Inbox never sends email. `metrics` reports actual model ID, token counts, and latency; calculate cost using a dated provider price sheet.

## Verify and try

Run Python tests with `py -m unittest discover -s task1\tests` and `py -m unittest discover -s task3\tests`; run inbox checks with `cd task2; npm test` and `npm run build`.

Ask a question and inspect citations; draft and edit an email before recording human feedback; paste a meeting transcript for a draft scope and compare a follow-up. `task2/data/customer_emails.json` contains 50 synthetic emails. `task3/data/transcripts.json` contains synthetic fixtures only—they do not replace the required three real, recorded role-play meetings. Model benchmarks are not yet run; see `EVALS.md`. Replace the placeholders in `AI_LOG.md` with your actual allowed-tool prompts and a real rejected-answer example before submitting. `DESIGN.md` covers architecture, decisions, limitations, and the release/demo checklist.
