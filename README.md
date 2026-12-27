# FinBase Customer Support RAG

A customer-support application grounded in the six supplied FinBase financial PDFs. It retrieves passages before answering, shows the source document, section, and page, and abstains when a question is outside the knowledge base.

## Run locally

Requires Python 3.11 or newer.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Interactive API documentation is available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

The app ships with all six provided PDFs under `data/documents` and builds its searchable index at startup. No API key is required to try it: by default, answers are composed from retrieved source sentences. To enable LLM synthesis, set `OPENAI_API_KEY` in `.env`; `OPENAI_MODEL` defaults to `gpt-4o-mini`. Optionally set `OPENAI_BASE_URL` for an OpenAI-compatible endpoint. The app does not send questions or document excerpts to an external service unless this key is configured. Model/network failures return an API error rather than silently switching modes.

## Configuration

| Variable | Default | Description |
|---|---|---|
| `OPENAI_API_KEY` | unset | Enables hosted LLM answer synthesis; unset means local extractive generation |
| `OPENAI_MODEL` | `gpt-4o-mini` | Chat-completion model when an API key is configured |
| `OPENAI_BASE_URL` | unset | Optional OpenAI-compatible API endpoint |
| `DOCUMENTS_DIR` | `data/documents` | Folder containing PDF, TXT, and Markdown knowledge-base documents |
| `LOG_LEVEL` | `INFO` | Application log level |

## RAG architecture and choices

```text
PDF/TXT/Markdown files
  -> PyPDF text extraction / UTF-8 read
  -> whitespace + table-of-contents cleanup
  -> page- and section-aware chunks (up to 1,200 characters)
  -> TF-IDF word (1-2 grams) and character (3-5 grams) vectors
  -> hybrid cosine retrieval + lexical-overlap reranking
  -> confidence gate
  -> local extractive answer or optional OpenAI-compatible LLM
  -> cited answer + document / section / page references
```

The provided corpus is small and mostly text-based, so scikit-learn sparse TF-IDF vectors provide a deterministic local embedding and in-memory vector index without requiring model downloads or a hosted vector database. Word vectors capture topic and phrase similarity; character n-grams help with spelling variation and extracted text quirks. Retrieval blends both scores and reranks with query-term coverage. The index is built on startup; the bounded in-memory answer cache reduces repeated-query work.

When configured, `gpt-4o-mini` is used at temperature 0 with a context-only prompt, source markers, and instructions to abstain rather than fill gaps. Without configuration, a deterministic extractive generator surfaces matching sentences from retrieved passages. The same relevance gate prevents unsupported answers in either mode. Source glyphs in the PDFs that extract as `■` are retained rather than guessed or silently corrected.

Conversation history is retained in the browser for the current page session; short follow-ups use the preceding user question for query rewriting. The chat transport streams the generated answer in short text events and then sends source/confidence metadata. Retrieval and answer generation complete before the stream begins. Evaluation is available in the UI and at `GET /api/evaluation`.

## API

- `GET /api/health` — readiness, indexed document/chunk counts, and LLM configuration status.
- `POST /api/chat` — JSON body `{"query":"...","history":[{"role":"user","content":"..."}]}`; returns `answer`, `sources`, `confidence`, latency, model, and cache status.
- `POST /api/chat/stream` — same body, Server-Sent Events with answer text followed by response metadata.
- `GET /api/evaluation` — curated-set retrieval/answer metrics and per-question results.
- `GET /docs` — interactive OpenAPI specification.

Example:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/chat `
  -ContentType 'application/json' `
  -Body '{"query":"How long is the UPI cooling period after a PIN reset?"}'
```

## Evaluation

The 12-question regression set in `app/evaluation.py` includes questions across all six supplied PDFs and one out-of-scope question. Run it with:

```powershell
python -m app.evaluate
pytest -q
```

Metrics: retrieval Recall@3, mean reciprocal rank, source accuracy, expected-term answer accuracy, and groundedness proxy. Groundedness and keyword checks are automated proxies, not proof of semantic correctness; review high-impact financial answers and cited passages manually.

## Docker

```powershell
docker build -t finbase-support .
docker run --rm -p 8000:8000 finbase-support
```

Set `OPENAI_API_KEY` on the container only when hosted LLM generation is desired. For a public deployment, deploy the container to a hosting provider and configure the environment there; this repository does not include hosting credentials or an externally hosted URL.

## Deploy on Render

The included `render.yaml` defines a free Python web service, the Uvicorn start command, Python 3.11, and `/api/health` as its health check. To publish:

1. Push this project to a GitHub repository you control.
2. In Render, choose **New → Blueprint**, connect that repository, and apply the `render.yaml` service.
3. Wait for the first build and health check; Render will display the generated public `onrender.com` URL.

The app runs without secrets in local extractive mode. Add `OPENAI_API_KEY` in the Render service's environment settings only if you want hosted LLM generation. The app is FastAPI with a static HTML/JavaScript interface; Streamlit is not needed for this deployment. The GitHub repository is [Shivateja832/RAG-AI-Fintech-Customer-Support-Assistant](https://github.com/Shivateja832/RAG-AI-Fintech-Customer-Support-Assistant). A public Render URL is not available until the Blueprint is applied in a Render account.

## Limitations

- The corpus is the only source of policy information. The assistant does not access customer accounts or perform transactions.
- PDF text extraction may preserve replacement glyphs or layout artifacts; unclear numeric values are not repaired by the application.
- Search is in-memory and rebuilds on process start, which is appropriate for this provided dataset but not a large or frequently changing production corpus.
- The evaluation set is intentionally small and should be expanded with expert-reviewed expected answers before production use.
