# RAG with Chroma + Grok + Next.js UI

This project ingests local documents, chunks and indexes them in ChromaDB, and answers questions using Retrieval-Augmented Generation (RAG) with Grok (xAI).

## Architecture

- `rag.py`: shared retrieval + prompt + generation service.
- `api_server.py`: FastAPI server exposing `POST /api/ask`.
- `search.py`: CLI query tool using the same `rag.py` flow.
- `web/`: Next.js frontend where users ask questions and see answers/sources.

## Backend setup (Python)

Install dependencies:

```bash
pip install -r requirements.txt
```

Add your Grok key in `.env` (project root):

```bash
echo 'GROK_API_KEY="your_real_grok_api_key"' > .env
```

Optional model override (default is `grok-beta`):

```bash
echo 'GROK_MODEL="grok-2-latest"' >> .env
```

Optional custom xAI base URL (default is `https://api.x.ai/v1`):

```bash
echo 'GROK_BASE_URL="https://api.x.ai/v1"' >> .env
```

Optional backend LLM timeout (seconds):

```bash
echo 'RAG_LLM_TIMEOUT_SECONDS="60"' >> .env
```

## Prepare vector index

After generating/updating `chunks.json`, index chunks into Chroma:

```bash
python index.py
```

## Run backend API

Start the RAG API:

```bash
python -m uvicorn api_server:app --host 127.0.0.1 --port 8000 --reload
```

Optional CORS origins for browser clients:

```bash
echo 'CORS_ORIGINS="http://localhost:3000,http://127.0.0.1:3000"' >> .env
```

Health check endpoint:

- `GET http://127.0.0.1:8000/health`

Ask endpoint:

- `POST http://127.0.0.1:8000/api/ask`

Request body example:

```json
{
  "question": "What are the key points?",
  "top_k": 4
}
```

## Run frontend (Next.js)

Go to frontend folder and install dependencies:

```bash
cd web
npm install
```

Optionally configure backend URL (defaults to `http://127.0.0.1:8000/api/ask`):

```bash
cp .env.local.example .env.local
```

You can also increase frontend bridge timeout in `web/.env.local` when model calls are slow:

```bash
echo 'RAG_API_TIMEOUT_MS="70000"' >> .env.local
```

Run the app:

```bash
npm run dev
```

Open:

- `http://localhost:3000`

## CLI usage (optional)

You can still use terminal Q&A:

```bash
python search.py
```

## Troubleshooting

- If you get model errors, set `GROK_MODEL` in `.env` to a currently available Grok model.
- If Grok returns temporary `UNAVAILABLE`, retry after a few moments.
- If browser shows backend timeout, increase `RAG_API_TIMEOUT_MS` and/or `RAG_LLM_TIMEOUT_SECONDS`.
- If you changed documents, regenerate/reindex your chunks before asking new questions.
