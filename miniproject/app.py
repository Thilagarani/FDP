"""Streamlit web interface for DocMate."""

from pathlib import Path

import streamlit as st

from rag.config import DOCS_DIR, INDEX_DIR, get_settings
from rag.generator import generate_answer
from rag.indexer import build_index, index_exists
from rag.ingest import ingest_pdfs
from rag.retriever import retrieve

st.set_page_config(page_title="DocMate — Course PDF Assistant", page_icon="📚", layout="wide")


def save_uploaded_pdfs(uploaded_files) -> list[str]:
    """Save uploaded PDF files into DOCS_DIR and return their filenames."""
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    saved = []
    for uploaded in uploaded_files:
        dest = DOCS_DIR / Path(uploaded.name).name
        dest.write_bytes(uploaded.getbuffer())
        saved.append(dest.name)
    return saved


def main() -> None:
    st.title("📚 DocMate")
    st.caption("Ask questions about your course PDFs. Answers are strictly grounded with file & page citations.")

    with st.sidebar:
        st.header("Course PDFs")
        uploaded_files = st.file_uploader(
            "Upload PDF files",
            type=["pdf"],
            accept_multiple_files=True,
        )
        if st.button("Process & Index PDFs", type="primary", use_container_width=True):
            if uploaded_files:
                save_uploaded_pdfs(uploaded_files)
            with st.spinner("Reading PDFs and building hybrid index..."):
                chunks = ingest_pdfs(DOCS_DIR)
                if not chunks:
                    st.warning("No PDF text found in docs/. Please upload at least one PDF.")
                else:
                    build_index(chunks, index_dir=INDEX_DIR)
                    st.success(f"Indexed {len(chunks)} chunks from PDFs in docs/.")

        existing_pdfs = sorted(DOCS_DIR.glob("*.pdf")) if DOCS_DIR.exists() else []
        if existing_pdfs:
            st.subheader("Indexed / Stored PDFs")
            for pdf in existing_pdfs:
                st.write(f"- {pdf.name}")

        try:
            cfg = get_settings()
            st.divider()
            st.caption(f"LLM Provider: `{cfg.llm_provider}`")
        except ValueError as exc:
            st.error(str(exc))

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("sources"):
                with st.expander("Sources"):
                    for src in msg["sources"]:
                        st.markdown(f"- **{src['source']}**, p. {src['page']}: {src['text'][:220]}...")

    if prompt := st.chat_input("Ask a question about your course PDFs..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            if not index_exists(INDEX_DIR):
                answer = "Please upload and index at least one PDF in the sidebar first."
                sources = []
                st.warning(answer)
            else:
                with st.spinner("Searching PDFs and generating answer..."):
                    sources = retrieve(prompt, index_dir=INDEX_DIR)
                    answer = generate_answer(prompt, sources)
                st.markdown(answer)
                if sources:
                    with st.expander("Sources"):
                        for src in sources:
                            st.markdown(f"- **{src['source']}**, p. {src['page']}: {src['text'][:220]}...")

        st.session_state.messages.append(
            {"role": "assistant", "content": answer, "sources": sources}
        )


if __name__ == "__main__":
    main()
