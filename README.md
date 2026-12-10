# AI Tech Consultant

A small, local-first capstone prototype connecting a help-center Knowledge Brain, a human-reviewed inbox assistant, and a meeting-to-scope workflow.

## Run locally (Windows)

Requirements: Python 3.11+, Node.js 20+, and an Anthropic API key.

1. Copy `.env.example` to `.env` and set `ANTHROPIC_API_KEY`. Keep `.env` private.
2. Create the project environment and install the Python requirements and inbox dependencies:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   py -m pip install -r task1\requirements.txt -r task3\requirements.txt
   cd task2; npm install; cd ..
   ```
3. Run `.\start.ps1`. Open http://localhost:8000.
4. Click **Sync help center** once to ingest the public Brilliant Directories sitemap. The sync is sequential and spaces page requests; daily refresh is also enabled.

The UI uses three local services: Knowledge Brain `:8000`, Inbox Agent `:8001`, and Scope Agent `:8002`. SQLite data is stored under each task's `data` directory. Do not expose these demo services to the public internet.

## API contract

All services return JSON. Health checks are `GET /health`. The local UI is served by Task 1 at `/`.

| Service | Method and path | Request | Successful response |
|---|---|---|---|
| Brain | `POST /api/ask` | `{"question":"..."}` | `answer`, `citations:[{title,url}]`, `escalated`, `ticket_id`, `metrics` |
| Brain | `POST /api/sync` | `{}` | Counts: `added`, `updated`, `unchanged`, `failed`, `removed`, `truncated` |
| Brain | `GET /api/tickets` | — | Open and resolved expert tickets |
| Brain | `POST /api/tickets/{id}/resolve` | `{"answer":"..."}` | `{"status":"resolved"}`; adds verified answer to search |
| Inbox | `POST /api/draft` | `{"email":"..."}` | `category`, `needsHuman`, `draft`, `citations`, `autoSendEligible`, `metrics` |
| Inbox | `POST /api/feedback` | `{"category":"how-to","draft":"...","finalReply":"..."}` | `saved`, `unchanged`, `consecutiveUnchanged` |
| Inbox | `GET /api/learning` | — | Feedback count and unchanged streak by category |
| Scope | `POST /api/scope` | `{"transcript":"..."}` | `status`, `discovery`, `product_check`, `estimate`, `proposal`, `metrics` |
| Scope | `POST /api/scope/revise` | `{"previous_scope":{...},"follow_up_transcript":"..."}` | `status`, `changes` (unchanged, changed, new, extra quote candidates, questions), `metrics` |

`metrics` includes the actual model ID, input/output token counts, and request latency in milliseconds (zero tokens when Brain escalates without a model call). Use a dated provider price sheet to compute cost. Requests that fail validation return HTTP 422 (Brain/Scope) or 400 (Inbox). Model, network, and sync errors return a non-success status with an error message. Every Scope response remains `pending_human_approval`. Email feedback categories are `how-to`, `billing`, `complaint`, `project`, `follow-up`, and `other`.

## Try it

- Ask the Brain a product question and inspect article citations.
- Draft an email, edit it, then submit the human-sent reply as feedback.
- Paste a meeting transcript to create a scope, estimate, and proposal. All scope outputs require human approval.
- Use the **Revise scope** action with a follow-up transcript to view changes and out-of-scope requests.

## Tests and limitations

Run Python tests with `py -m unittest discover -s task1\tests` and `py -m unittest discover -s task3\tests`. Run inbox checks with `cd task2; npm test`.

Model calls require a valid API key and incur Anthropic charges. Evals are harnesses, not reported benchmark results; run both configured Claude models and record measured outcomes in `EVALS.md`. The inbox records learning signals but never sends email. Meeting transcripts in the fixtures are labeled synthetic and do not replace the required three real, recorded role-play meetings. See `DESIGN.md` for other gaps and the submission checklist.
