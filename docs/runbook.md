# Runbook

## Docker Compose (recommended)

From the repository root (copy the template only for a fresh setup; keep your existing `.env` when upgrading):

```bash
[ -f .env ] || cp .env.example .env
docker compose config --quiet
docker compose up --build
```

The services are available at:

- API: `http://localhost:8000`
- Swagger docs: `http://localhost:8000/docs`
- Streamlit UI: `http://localhost:8501`

In another terminal, download the configured Ollama models:

```bash
docker exec -it rag-ollama ollama pull nomic-embed-text
docker exec -it rag-ollama ollama pull gemma4:latest
```

If `gemma4:latest` is not available, set `OLLAMA_CHAT_MODEL=llama3.1` in `.env` and pull that model instead.

Check the API:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/ready
```

Upload a book through the Streamlit sidebar, then ask a question in the chat. The first request may take time while the model loads.

## Storage and existing data

A fresh Docker setup uses two Docker-managed named volumes: `rag_books` at `/data/books` and `rag_chroma` at `/data/chroma`. Uploaded PDFs/EPUBs and the Chroma index persist across container restarts and normal `docker compose down`/`up`. Do not use `docker compose down -v` unless you intend to delete the named volumes (including Ollama's model cache).

**Upgrading an existing Docker installation:** keep your existing `.env`. If it defines absolute `UPLOAD_DIR` and `CHROMA_PERSIST_DIR` paths from the previous setup, Compose continues to mount those folders at the same paths inside the container, preserving existing documents and the index. Do not replace your `.env` with the example or change storage settings before backing up your data. Nothing is migrated automatically.

For a new setup that needs direct access to host folders, create the folders first and optionally set these variables in `.env`:

```dotenv
RAG_BOOKS_STORAGE=./data/books
RAG_CHROMA_STORAGE=./data/chroma
```

These override the **mount sources**; the default container paths remain `/data/books` and `/data/chroma`. Absolute host paths also work. Leave `UPLOAD_DIR` and `CHROMA_PERSIST_DIR` unset for the new Docker defaults. Existing legacy absolute values continue to specify the container path; avoid relative values for those two variables when running Compose. Check `docker compose config` before starting if you have customized storage.

To switch from an existing bind mount to named volumes, first back up both host folders and plan a migration; simply unsetting the legacy variables opens a new empty volume and does not transfer data.

## Local Python

Start Ollama on the host and make sure both models are available:

```bash
ollama serve
ollama pull nomic-embed-text
ollama pull llama3.1
```

Create a local `.env` from the template if needed, then set (run from the repository root):

```dotenv
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_CHAT_MODEL=llama3.1
# Optional: override the application defaults for host-side storage.
# UPLOAD_DIR=data/books
# CHROMA_PERSIST_DIR=data/chroma
```

Local Python uses `data/books` and `data/chroma` by default. Keep those variables unset if you also use the default Docker setup, or use a separate configuration for local-only overrides.

Start the API in one terminal:

```bash
./rag/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Start the UI in another:

```bash
./rag/bin/streamlit run app/ui/streamlit_app.py
```

Open `http://localhost:8501`.

## Troubleshooting

- `env file .env not found`: run `cp .env.example .env`.
- `/ready` reports Ollama unavailable: start Ollama or inspect `OLLAMA_BASE_URL`.
- Model not found: pull the exact model name configured in `.env`.
- Chroma permission errors: inspect the configured storage with `docker compose config`; for a custom bind mount, ensure its host folder exists and is writable.
- Docker cannot see previously uploaded books: check the configured mount sources and whether you are using your original `.env` and Compose project. Do not delete volumes to troubleshoot.
- `/ready` can return HTTP 200 even if dependencies are unavailable; check that the response JSON contains `"status":"ok"`.
