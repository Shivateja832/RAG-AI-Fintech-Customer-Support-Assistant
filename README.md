# FinAssist AI — FinTech Customer Support

FinAssist answers customer questions using the six supplied FinBase financial documents. The app retrieves source passages before answering, shows citations, remembers the current conversation for follow-ups, and abstains when the knowledge base does not support an answer.

**Live application:** [FinAssist AI](https://finassist-ai-up1t.onrender.com)

## Project layout

```text
backend/
  app/
    api/              chat, documents, evaluation, analytics, feedback
    ingestion/        PDF/text loading, preprocessing, section-aware chunking
    embeddings/       local fixed-width embeddings
    vectorstore/      persistent Chroma collection
    retrieval/        vector, BM25, hybrid ranking, reranking, query rewrite
    llm/              answer prompt, provider, answer generation
    services/         RAG orchestration, memory, citations
    database/         SQLite analytics and feedback
frontend/src/         React application, components, pages, context, API
data/raw/             six provided PDF sources
data/evaluation/      evaluation workspace
evaluation/           curated questions, retrieval/answer metrics, runner
tests/                ingestion, chunking, retrieval, chat, API tests
docs/                 architecture, evaluation report, API reference
backend/storage/      persistent Chroma index and SQLite database
```

## Local setup (Windows PowerShell)

Requires Python 3.11+ and Node.js 20+.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
Push-Location frontend
npm ci
npm run build
Pop-Location
Copy-Item .env.example .env
python -m uvicorn backend.app.main:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). OpenAPI docs are at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

For frontend development with hot reload, run the backend command above, then in a second terminal run `npm run dev` from `frontend/` and open the Vite URL it prints. Vite proxies `/api` requests to the local backend.

## Configuration

| Variable | Default | Description |
|---|---|---|
| `OPENAI_API_KEY` | unset | Enables optional OpenAI-compatible LLM generation; unset uses local extractive generation |
| `OPENAI_MODEL` | `gpt-4o-mini` | Chat model name used when an API key is set |
| `OPENAI_BASE_URL` | unset | Optional OpenAI-compatible endpoint |
| `DATA_DIR` | `data/` | Root data directory; source PDFs are read from `DATA_DIR/raw` |
| `STORAGE_DIR` | `backend/storage/` | Persistent vector and SQLite storage directory |
| `CHROMA_DIR` | `STORAGE_DIR/chroma_db` | Chroma persistence location |
| `DATABASE_PATH` | `STORAGE_DIR/finassist.sqlite3` | SQLite analytics/feedback database |
| `RELEVANCE_THRESHOLD` | `0.06` | Minimum hybrid retrieval score before answering |
| `LOG_LEVEL` | `INFO` | Python application log level |

No external embedding service or model download is required. Questions and source excerpts are sent to an external LLM only when `OPENAI_API_KEY` is configured. Provider failures are surfaced instead of silently switching generation modes.

## RAG choices

```text
PDF/TXT/Markdown
  -> PyPDF extraction and text cleanup
  -> page/section-aware chunks (up to 1,200 characters, 160-character overlap)
  -> local word/character hashing embeddings
  -> persistent Chroma cosine vector search + BM25 lexical search
  -> weighted hybrid merge and lexical-overlap reranker
  -> relevance gate and follow-up query rewriting
  -> extractive local answer or optional OpenAI-compatible LLM
  -> document, section, page citations
```

Chroma stores 512-dimensional local hashing vectors (word and character n-grams) without downloading an embedding model. This vectorization indexes the supplied corpus; the project does not fine-tune or train a language model. BM25 complements dense retrieval; reranking prioritizes matching query terms and keeps near-duplicate FAQ chunks from dominating. Local extractive answer generation works without credentials. The optional LLM uses a context-only prompt at temperature zero and must abstain if the cited excerpts do not support the answer.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Readiness and indexed document/chunk counts |
| `POST` | `/api/chat` | Grounded answer with source citations |
| `POST` | `/api/chat/stream` | Server-Sent Events: answer text, then metadata |
| `GET` | `/api/documents` | Indexed document titles, page and chunk counts |
| `GET` | `/api/evaluation` | Curated RAG evaluation metrics and per-question results |
| `GET` | `/api/analytics` | Aggregate latency, confidence, abstention and feedback statistics |
| `POST` | `/api/feedback` | Record a 1–5 answer rating and optional comment |
| `GET` | `/docs` | Interactive OpenAPI documentation |

Chat body: `{"query":"How long is the UPI cooling period after a PIN reset?","history":[]}`. Message history is held in the browser session and sent with follow-up queries; it is not persisted to SQLite. Feedback comments and aggregate request measurements are stored in SQLite.

## Evaluation and tests

`evaluation/test_questions.json` contains 27 source-checked questions across all six PDFs, including multiple policy areas per document and three out-of-scope questions. Metrics include Recall@3, in-scope mean reciprocal rank, exact answer citation-source accuracy, expected-term answer accuracy, groundedness proxy and out-of-scope abstention accuracy.

```powershell
Push-Location frontend
npm test
npm run build
Pop-Location
python -m evaluation.run_evaluation
python -m pytest -q
```

These curated automated checks are regression indicators, not proof of semantic correctness. The expected terms are checked against the supplied PDFs; retrieval and groundedness measures remain proxies. Review high-impact financial answers and citations manually. See [the evaluation report](docs/evaluation_report.md).

## Docker and Render

```powershell
docker compose up --build
```

The multi-stage [Dockerfile](Dockerfile) builds the React UI and serves it with the FastAPI app. It listens on Render's injected `PORT` (defaulting to `8000` for local containers). Chroma and SQLite persist in the mounted `backend/storage/` folder locally.

To deploy:

1. Sign in to Render and select **New + → Blueprint**.
2. Connect `Shivateja832/RAG-AI-Fintech-Customer-Support-Assistant`, select the `main` branch, and apply the `render.yaml` blueprint. It requests the Free web-service plan.
3. Wait for the service deploy to finish, then verify `/api/health` reports `"status":"ok"` and six documents. The OpenAPI page is at `/docs`.
4. If hosted OpenAI generation is wanted, add `OPENAI_API_KEY` under the service's **Environment** settings and redeploy. Enter the secret directly in Render; never commit it or place it in a public issue/chat.

The Free plan may spin down while idle, and its filesystem is ephemeral: Chroma is rebuilt from the six bundled PDFs on startup, but SQLite analytics and feedback do not survive restarts. A persistent disk requires a paid Render plan. Docker builds cannot be validated locally when Docker is unavailable.

## Limitations

- The assistant uses only the supplied corpus; it does not access customer accounts or execute transactions.
- PDF extraction may preserve replacement glyphs/layout artifacts. Ambiguous values are not guessed or silently repaired.
- Chroma and SQLite are local persistent stores suitable for this small assignment corpus; a production deployment needs managed persistent storage and operational access controls.
- Evaluation is intentionally small; production use needs a larger expert-reviewed set and manual review of answer entailment.
