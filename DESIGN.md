# Design

## What problem this solves

Small software teams spend time searching documentation, replying to customer emails, and turning meetings into work estimates. These activities share product knowledge but should not share unchecked decisions. The prototype uses one help-center service as the factual source for both downstream tools. The inbox suggests replies for a person to review. The scope workflow creates a draft for a senior to approve.

The default public source is the Brilliant Directories Solution Center sitemap. The sitemap URL is configurable, and pages are restricted to its HTTPS host. A polite sequential crawler checks the sitemap, fetches changed pages, extracts text and image metadata, and optionally asks Claude to describe up to three same-host screenshots per changed page. It persists each page as it goes, so an interrupted run can resume. Removed pages are deleted only after a complete, untruncated sitemap scan. Image descriptions use Claude vision when a key is configured; otherwise only image alt text and URLs are indexed.

## Connected services

```text
                         ┌──────────────────────────┐
Public sitemap ──daily──▶│ Task 1: Knowledge Brain │
                         │ FastAPI + SQLite FTS5    │
                         │ crawl, retrieve, cite,   │
                         │ expert tickets           │
                         └────────────┬─────────────┘
                                      │ POST /api/ask
                  ┌───────────────────┴────────────────────┐
                  ▼                                        ▼
     ┌─────────────────────────┐              ┌────────────────────────┐
     │ Task 2: Inbox Agent     │              │ Task 3: Scope Agent    │
     │ TypeScript + Claude     │              │ Python + Claude        │
     │ draft + human feedback  │              │ discovery/estimate/    │
     │ no email delivery       │              │ proposal + revision    │
     └────────────┬────────────┘              └────────────┬───────────┘
                  └───────────────────┬────────────────────┘
                                      ▼
                           Local demo UI :8000
                    reviewer checks every proposed action
```

The Brain API is the only knowledge retrieval implementation. The Inbox and Scope services call it over HTTP; they do not import its code or duplicate its article store.

## Data flow and API boundaries

The Brain stores each public page with its canonical URL, title, extracted text, image notes, content hash, and sitemap modification time. The FTS table is updated in the same SQLite transaction as the article row. `POST /api/ask` retrieves at most five matching sources and returns only citations the model actually referenced. A no-match result creates a ticket. A resolved ticket becomes a separate `expert://` article, so a later sitemap cleanup does not remove staff knowledge.

The first sync reads the sitemap, supports a sitemap index, then visits matching help-center pages sequentially. The default request spacing is one second and the per-run maximum is 500 pages. `lastmod` values let later syncs skip unchanged pages without fetching their bodies. Pages without a `lastmod` are re-fetched and compared by content hash. Each successful page is committed immediately. A failed page increments the failure count and remains eligible for a later retry. The crawler deletes missing URLs only after it has enumerated the complete sitemap; a truncated run never assumes unvisited pages were removed.

The Inbox receives the email, asks the Brain for grounded facts, and gives that result to Claude with recent human feedback examples. The result is a structured category, draft, and human-review flag. It records the actual draft and final sent text only when a human submits feedback. The comparison trims surrounding whitespace; any substantive edit breaks the unchanged run. Each category is independent. The prototype returns eligibility only after 20 newest category examples are unchanged and the current message is not escalated. It has no provider credentials and cannot send email.

The Scope Agent accepts a transcript, separates needs and unknowns, and queries the Brain once with its requirements before estimating. It returns hours per task with rationale and confidence, plus open commercial terms in the proposal. The revision endpoint compares a prior result with the new transcript and calls out extra-scope candidates. The UI displays raw JSON for reviewers in this iteration. A future release should add editable forms, save approval state, and an audit record for each version.

## Service contracts

Each task has a small HTTP boundary rather than a shared database. Task 1 exposes `POST /api/ask`, `POST /api/sync`, `GET /api/tickets`, and `POST /api/tickets/{id}/resolve`. Task 2 exposes `POST /api/draft`, `POST /api/feedback`, and `GET /api/learning`. Task 3 exposes `POST /api/scope` and `POST /api/scope/revise`. Request bodies are validated with Pydantic or Zod; errors are not converted into successful empty results. The endpoint fields and examples are listed in `README.md`.

SQLite FTS5 was selected because it is available with the standard Python build and is easy to inspect during a live review. Its limitation is lexical matching: a user phrase that shares no words with an article can fail even when the answer exists. We chose not to add a vector database before measuring recall, because an additional service and embedding model create setup and cost without baseline evidence. The eval cases should reveal whether that choice is acceptable.

## Why these features

- **Incremental, rate-limited crawl:** sequential requests with a one-second default delay, sitemap `lastmod` checks, per-article commits, a configurable page cap, and conservative deletion protect the public source and preserve progress.
- **Search with citations:** SQLite FTS5 offers a small, zero-service-dependency retrieval layer. The answer prompt is restricted to retrieved article text and image notes. A response without a usable citation is treated as unknown and creates an expert ticket.
- **Expert correction:** a resolved ticket is saved as searchable verified knowledge. It is local and auditable in SQLite.
- **Inbox learning:** the agent gets facts through the Brain API. A person records the sent reply; edits reset the unchanged streak for that category. Up to five recent, length-limited feedback examples guide later drafts. At 20 unchanged examples the API exposes an eligibility signal, but this prototype deliberately does not send email.
- **Scope workflow:** a discovery pass separates requirements, assumptions, questions, and exclusions. A product-fit check calls the Brain API before estimates. A structured estimate and client proposal follow; a separate revision identifies changes and extra-quote candidates. No output is client-approved automatically.
- **Long transcripts:** large transcripts are split into bounded segments, summarized, and synthesized before estimating. This is a practical baseline, not a guarantee of perfect recall.
- **Simple screens:** one local page exposes the three workflows and the expert ticket queue without needing a separate frontend build.

## What is not included yet

- FTS is lexical retrieval, not semantic embeddings. Paraphrases and misspellings can be missed. Add a measured embedding index after collecting a representative test set.
- The crawler currently caps each sync at 500 pages and does not persist per-page retry scheduling or a full audit log. A large/unstable sitemap needs a durable job queue and retry backoff.
- The demo has no authentication, tenant isolation, secrets manager, email provider, CRM, or deployment hardening. Bindings are local-only; do not expose it publicly.
- There is no automatic customer email sending. An unchanged streak is not proof of quality, and the 20-message rule needs policy, risk categories, rollback, sampling, and monitoring before any send integration.
- Estimates are model-generated planning aids, not commitments. Human review must confirm scope, hours, pricing, dates, and legal/commercial terms.
- The transcript fixtures are synthetic test data. They do not satisfy the required three real, recorded role-play meetings. Record three with a friend, including a real follow-up, and get consent before sharing recordings.

## Model choices and evaluation plan

Claude is used for answers, image descriptions, email drafts, discovery, estimates, proposals, and revisions. The default is the configured Haiku model for cost-sensitive calls. The comparison model is configurable to a Sonnet model. Model aliases and prices change; pin the actual model IDs and current provider prices when running the benchmark. We do not claim a winner without measured results. `EVALS.md` defines the paired test set, metrics, and report table.

## Failure handling and next steps

HTTP/model failures return explicit errors. A missing Brain match creates a ticket rather than an invented answer. Invalid model structure fails the request. The scope API returns `pending_human_approval`. Daily sync errors are logged and retried at the next scheduled cycle; rerunning is safe because pages are upserted.

Next: run and measure the full evals with both Claude models; improve semantic retrieval from measured misses; add crawl run history and retry queues; add authenticated tenant-scoped storage; then integrate an email provider behind an explicit human-approved policy.

## Demo and release checklist

Before a real release, a maintainer should:

1. Create a private environment file locally and configure an active Claude API key. Never commit it or share it in chat.
2. Run the tests and both model comparisons. Store the exact model IDs, provider prices, token counts, elapsed time, pass/fail judgments, and failure cases.
3. Perform the required three role-play meetings with a friend, including a follow-up that changes the first meeting. Get consent to record and include only transcripts that participants agree can be shared.
4. Run the sitemap sync against the public help center at its configured request pace. Review failed-page counts and inspect a selection of extracted screenshot descriptions.
5. Record a demo with the student's face visible for the first 30 seconds. Show a Brain answer with sources, an inbox draft and an edited reply, a generated scope and changed follow-up, and at least one failure that correctly escalates.
6. Publish only after adding service authentication, HTTPS, rate limits, privacy notices, tenant isolation, and secret management. The current localhost-only prototype is not a production deployment.

The biggest product risk is false confidence: an answer can sound authoritative while retrieval missed a page, or an estimate can appear precise despite an unresolved assumption. The UI and APIs therefore keep citations, questions, confidence, failures, and approval state visible. The next iteration should test for these failure modes, not optimize for fluent output alone.
