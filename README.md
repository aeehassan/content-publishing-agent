# AI Content Research and Publishing Agent

## How the tables connect

One **content request** has many **sources** and many **article drafts**. Each source is split into **chunks**. Each draft has many **evaluations** (the AI loop) and links to the sources it used. One draft gets selected, and it produces 3 **channel versions**. Each channel version has **revisions** (human edits) and one **publishing queue** entry. **Logs** track everything.

## Tables

**1. `content_requests`** (the form submission)
- `id`, `idea` (required), `target_audience` (required)
- `source_url`, `supporting_notes`: at least one must be filled (CHECK constraint rule)
- `tone` (truly optional)
- `primary_keyword` (AI fills this in during research)
- `selected_draft_id` (set when the human picks an article)
- `status`: submitted, researching, generating, awaiting_selection, preparing_channels, awaiting_review, completed, failed
- `select_resume_url`, `review_resume_url`
- `created_at`, `updated_at`

> **Note: Resume URLs.** Each Wait node has a webhook address. Calling it wakes the paused workflow up. The URL is saved in the DB in a node *before* the Wait node, since the workflow can't save anything once it's paused.
> - `select_resume_url`: rung when the human picks an article.
> - `review_resume_url`: rung when the human approves/rejects/revises channel versions.

> **Note: Status.** Shows where each request is in the pipeline. The frontend uses it to show the right screen, the queue page uses it, and it helps debugging (stuck at `researching` = broke there).

**2. `sources`** (what we collected)
- `id`, `request_id`, `url`, `title`
- `content` (full scraped text, so the human can read the whole source)
- `origin`: user_url, user_notes, search
- `is_relevant`, `relevance_note` (short reason the AI kept or dropped it)
- `scrape_status`: success or failed
- `created_at`


**3. `source_chunks`** (pieces of each source, for vector search)
- `id`, `source_id`, `request_id`
- `chunk_index` (order in the page)
- `content` (piece of text, about 500 to 800 words)
- `embedding` vector(1536)

> **Note: How vectors change the flow.**
> 1. Firecrawl scrapes a page, and we save the full text in `sources`.
> 2. We split the text into chunks and save them in `source_chunks`.
> 3. OpenAI's `text-embedding-3-small` turns each chunk into numbers (the embedding), so we can search by meaning.
> 4. To write an article, we embed the idea/keyword and search for the closest chunks.
> 5. Only those chunks go into the OpenAI prompt, along with their source info. That's how we show which sources were used.
>
> **Short vs long sources:**
> - A short article becomes 1 chunk. A long one becomes many.
> - If all sources fit in one prompt: skip the search and send everything. Nothing is left out.
> - If they're too long: send the best chunk of every relevant source first, then fill the remaining space with the next best chunks overall. No relevant source is left out, short or long.
> - `match_source_chunks` finds the closest chunks to a question. `best_chunk_per_source` returns the best chunk of every relevant source

**4. `article_drafts`** (the article options)
- `id`, `request_id`, `option_number` (1, 2, 3)
- `title`, `body` (always the latest version)
- `primary_keyword`
- `status`: generated, passed, revised, rejected
- `created_at`, `updated_at`

**5. `draft_sources`** (links drafts to sources)
- `draft_id`, `source_id`
- This is how we show "which sources informed this article."

**6. `draft_evaluations`** (AI evaluate-and-revise history)
- `id`, `draft_id`, `round`
- `body_snapshot` (draft text at that round)
- `overall_status`: pass, revise, reject
- `scores` (JSON, a score and note per rubric criterion)
- `unsupported_claims` (JSON list)
- `recommended_changes`
- `created_at`
- Each round is a new row, so nothing is overwritten. That's the preserved review history.

**7. `channel_versions`** (LinkedIn, X, newsletter)
- `id`, `request_id`, `draft_id`
- `channel`: linkedin, x, newsletter
- `subject_line` (newsletter only)
- `content`
- `approval_status`: pending, approved, rejected, revision_requested
- `created_at`, `updated_at`

**8. `channel_revisions`** (human edits)
- `id`, `channel_version_id`
- `action`: approve, reject, revise
- `feedback` (what the human asked to change)
- `content_before` (text before the revision), `content_after` (text after it)
- `created_at`

**9. `publishing_queue`**
- `id`, `channel_version_id`
- `status`: ready, scheduled, published, failed
- `scheduled_time`, `published_at`
- `created_at`
- A row can only be created if the channel version is `approved`. A database rule enforces this so it can't be bypassed.

**10. `logs`** (for debugging)
- `id`, `request_id`
- `step`: research, retrieval, generation, evaluation, approval, publishing, logging
- `level`: info or error
- `message`, `details` (JSON, e.g. the raw error)
- `n8n_execution_id`
- `created_at`

## Extras (not tables)
- **pgvector extension** turned on in Supabase.
- **Search function** in SQL that returns the chunks closest in meaning to a question.
