# DocMate

DocMate is a small Retrieval-Augmented Generation (RAG) web app for students to upload course PDFs and ask questions. Every answer is grounded strictly in the uploaded PDFs and cites `[filename, p. X]`.

## Setup

1. Create and activate the virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Configure environment variables:
   ```powershell
   Copy-Item .env.example .env
   ```
   Edit `.env` to set `LLM_PROVIDER=ollama` (with `llama3.2:3b` pulled locally) or `LLM_PROVIDER=groq` (with your `GROQ_API_KEY` for `llama-3.1-8b-instant`).

## Run the App

```powershell
streamlit run app.py
```

## Run Tests

```powershell
pytest
```
