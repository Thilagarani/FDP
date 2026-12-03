# DocMate — Implementation Plan

DocMate is a small Retrieval-Augmented Generation (RAG) web app where students upload course PDFs and ask questions. Answers are grounded strictly in the uploaded PDFs and cite the source file name and page number for each fact.

## Fixed Technical Stack
- **Python**: 3.13 in `.venv/`
- **PDF parsing**: PyMuPDF (`import pymupdf`), page by page
- **Chunking**: Custom function (~800 characters per chunk, 120-character overlap, breaking at sentence boundaries where possible)
- **Embeddings**: `fastembed` with `BAAI/bge-small-en-v1.5`
- **Vector index**: `faiss-cpu` (`IndexFlatIP` with L2-normalised vectors), persisted in `index/`
- **Keyword search**: `rank-bm25` (`BM25Okapi`)
- **Hybrid retrieval**: Reciprocal Rank Fusion (`k = 60`) combining FAISS and BM25 rankings
- **LLM**: `ollama` (`llama3.2:3b`) or `groq` (`llama-3.1-8b-instant`), selected via `LLM_PROVIDER` in `.env`
- **Web UI**: Streamlit
- **Config & Testing**: `python-dotenv`, `pytest`

---

## Planned Project Structure & File Responsibilities

### Root Files
- **`requirements.txt`**: Pinned/compatible dependencies (`pymupdf`, `fastembed`, `faiss-cpu`, `rank-bm25`, `ollama`, `groq`, `streamlit`, `python-dotenv`, `pytest`).
- **`.env.example`**: Template environment variables (`LLM_PROVIDER=ollama` or `groq`, `GROQ_API_KEY`, `OLLAMA_MODEL`, `GROQ_MODEL`, etc.).
- **`.gitignore`**: Ignores `.venv/`, `.env`, `index/`, `__pycache__/`, `.pytest_cache/`, and uploaded PDFs in `docs/` (keeping `docs/.gitkeep` if needed).
- **`README.md`**: Setup instructions (Python 3.13 `.venv`, installing dependencies, configuring `.env`, running Streamlit and `pytest`).
- **`app.py`**: Streamlit web interface.
  - Main functions/sections: `main()`, sidebar PDF upload & indexing trigger, chat history state, question input, answer display with expandable/inline `[filename, p. X]` citations.

### `rag/` Package
- **`rag/__init__.py`**: Package marker; exposes key interfaces if needed.
- **`rag/config.py`**: Loads `.env` via `python-dotenv` and defines project constants/paths (`DOCS_DIR`, `INDEX_DIR`, `CHUNK_SIZE=800`, `CHUNK_OVERLAP=120`, `EMBEDDING_MODEL="BAAI/bge-small-en-v1.5"`, `RRF_K=60`, `LLM_PROVIDER`, model names, API keys).
  - Main functions: `get_settings()` / module-level config validation.
- **`rag/ingest.py`**: Reads PDFs page by page with `pymupdf` and splits text into overlapping chunks.
  - Main functions:
    - `extract_pages(pdf_path)` — returns list of `(page_number, text)` for a PDF.
    - `chunk_text(text, chunk_size=800, overlap=120)` — splits text at sentence boundaries where possible.
    - `ingest_pdfs(docs_dir)` — processes all PDFs in `docs/` into structured chunk records (`text`, `source`, `page`, `chunk_id`).
- **`rag/indexer.py`**: Embeds chunks with `fastembed`, builds & persists the FAISS `IndexFlatIP` index (L2-normalised) and BM25 corpus/metadata in `index/`.
  - Main functions:
    - `embed_texts(texts)` — generates L2-normalised embeddings using `BAAI/bge-small-en-v1.5`.
    - `build_index(chunks, index_dir)` — creates and saves `faiss.index` and chunk metadata (`chunks.json` / `chunks.pkl`).
    - `load_index(index_dir)` — loads the saved FAISS index, chunk metadata, and constructs `BM25Okapi`.
- **`rag/retriever.py`**: Performs hybrid search (FAISS + BM25) and merges rankings with Reciprocal Rank Fusion (`k = 60`).
  - Main functions:
    - `search_faiss(query, index, chunks, top_k)` — embeds query, L2-normalises, searches `IndexFlatIP`.
    - `search_bm25(query, bm25, chunks, top_k)` — tokenises query and scores with `BM25Okapi`.
    - `reciprocal_rank_fusion(faiss_results, bm25_results, k=60, top_n=5)` — combines rankings and returns top chunks.
    - `retrieve(query, top_n=5)` — end-to-end retrieval helper.
- **`rag/generator.py`**: Builds a strict grounded prompt (answer only from context, cite file name and page number) and calls either Ollama (`llama3.2:3b`) or Groq (`llama-3.1-8b-instant`).
  - Main functions:
    - `build_prompt(query, context_chunks)` — formats system/user prompt with numbered context snippets and source metadata.
    - `generate_answer(query, context_chunks)` — dispatches to `_call_ollama(...)` or `_call_groq(...)` based on `LLM_PROVIDER`.

### Data, Tests, and Evaluation
- **`docs/`**: Folder where uploaded course PDFs are stored.
- **`index/`**: Created by the app to store the persisted FAISS index and chunk metadata.
- **`tests/`**: `pytest` unit tests covering chunking, ingestion, indexing/retrieval, and RRF fusion.
- **`eval/`**: Small evaluation script/dataset to check retrieval accuracy and citation grounding.

---

## Build Order (One File Per Step)

1. **`.gitignore`** — Set up ignores for `.venv/`, `.env`, `index/`, and caches.
2. **`requirements.txt`** — Define all required Python packages.
3. **`.env.example`** — Document environment configuration for Ollama and Groq.
4. **`rag/__init__.py`** — Initialize the `rag` package.
5. **`rag/config.py`** — Centralize settings, paths, and environment loading.
6. **`rag/ingest.py`** — Implement PyMuPDF page extraction and sentence-aware chunking.
7. **`tests/test_ingest.py`** — Unit tests for chunking and PDF ingestion.
8. **`rag/indexer.py`** — Implement FastEmbed embeddings, L2-normalised FAISS `IndexFlatIP`, and index persistence.
9. **`rag/retriever.py`** — Implement FAISS + BM25 search and Reciprocal Rank Fusion (`k = 60`).
10. **`tests/test_retriever.py`** — Unit tests for indexing, BM25/FAISS search, and RRF.
11. **`rag/generator.py`** — Implement grounded prompt construction and Ollama/Groq LLM calls.
12. **`app.py`** — Build the Streamlit UI for PDF upload, indexing, Q&A, and citations.
13. **`eval/`** — Add a lightweight evaluation script/questions for end-to-end verification.
14. **`README.md`** — Write setup, usage, and testing instructions.
