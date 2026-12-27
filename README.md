# RECALL

**RECALL** is a RAG-powered PDF Q&A and study app built with Streamlit. Upload PDFs—lecture notes, textbooks, or research papers—and ask grounded questions across your documents with persistent user accounts and chat history.

**Live Demo:** [Open RECALL](https://skbjlcmoqbux6mjuacjhkk.streamlit.app/)

---

## Motivation

- Transitioning from small predictive ML models toward applied LLM and Retrieval-Augmented Generation (RAG) systems.
- Evolving **RECALL** from a basic PDF parser into an end-to-end interactive application with persistent user history.
- Exploring how modern retrieval pipelines, per-user isolation, and database persistence work together in practice.

---

## Features

- **PDF Ingestion & Deduplication:** Extracts text with `pypdf`, splits documents with `RecursiveCharacterTextSplitter` (`chunk_size=1000`, `chunk_overlap=200`, `add_start_index=True`), and assigns deterministic SHA-256-based chunk IDs so re-uploads do not duplicate chunks.
- **Contextual Retrieval:** Prepends a short LLM-generated context (1–2 sentences via Groq `openai/gpt-oss-20b`, batched with `max_concurrency=4`) to each chunk before embedding to improve retrieval accuracy, while storing `original_content` in metadata.
- **Hybrid Retrieval (Dense + BM25):** Combines cosine vector search in ChromaDB (`all-MiniLM-L6-v2`) with lexical BM25 matching via `EnsembleRetriever` (`weights=[0.6, 0.4]`, `k=6` each).
- **Cross-Encoder Reranking:** Reranks hybrid candidates using `BAAI/bge-reranker-base` and keeps the top `3` passages via `ContextualCompressionRetriever`.
- **Query Rewriting & Grounded Q&A:** Rewrites follow-up messages into standalone questions using chat history, then answers grounded in retrieved document context (or chat history for conversation questions) via Groq `openai/gpt-oss-120b`.
- **Per-User Isolation & Caching:** Stores vectors in persistent per-user ChromaDB collections (`user_{id}` under `./chroma_langchain_db`) and caches the embedding model and cross-encoder with `@st.cache_resource`.
- **Authentication & Chat History:** User registration and login backed by PostgreSQL (hosted on [Neon](https://neon.tech)), `bcrypt` password hashing, parameterized `psycopg` queries, and sidebar switching across saved conversations.

---

## Tech Stack

- **Orchestration:** LangChain (`langchain-core`, `langchain-community`, `langchain-chroma`, `langchain-groq`, `langchain-huggingface`, `langchain-text-splitters`)
- **LLMs:** Groq — `openai/gpt-oss-120b` (query rewriting & Q&A) and `openai/gpt-oss-20b` (contextual chunk enrichment)
- **Embeddings & Reranking:** HuggingFace `all-MiniLM-L6-v2` and `BAAI/bge-reranker-base` (`sentence-transformers`)
- **Vector Store:** ChromaDB (persistent local storage in `./chroma_langchain_db`, cosine distance, one collection per user)
- **Lexical Search:** BM25 (`rank-bm25`)
- **Database & Auth:** PostgreSQL (`psycopg`) with `bcrypt` password hashing
- **PDF Parsing:** `pypdf`
- **Frontend:** Streamlit

---

## Architecture

![RECALL Architecture](imgs/mermaid-diagram.png)

---

## Project Structure

- `app.py` — Streamlit UI, session handling, query rewriting, QA chain, and sidebar chat history
- `indexing.py` — PDF extraction, chunking, contextual retrieval (`index_pdf`), and ChromaDB storage
- `querying.py` — Hybrid retrieval (ChromaDB + BM25) and cross-encoder reranking
- `auth.py` — Login page and `bcrypt` credential verification
- `register.py` — User registration page
- `db.py` — PostgreSQL connection helper (`st.secrets` with env fallback)

---

## Installation

### 1. Clone the repository
```bash
git clone https://github.com/zayd-arch/RECALL.git
cd RECALL
```

### 2. Install dependencies
```bash
uv sync
```

### 3. Configure secrets and environment variables

Create `.streamlit/secrets.toml`:
```toml
DATABASE_URL = "postgresql://user:password@host/dbname"
GROQ_API_KEY = "your_groq_api_key"
```

Create `.env` (used by `indexing.py` for contextual retrieval):
```env
context_ret=your_groq_api_key
```

### 4. Set up PostgreSQL tables

Ensure your database contains the following tables:
- `auth` (`id`, `email`, `passwordhash`)
- `conversation` (`id_convo`, `id_usr`, `subject`)
- `messages` (`id_msg`, `id_convo`, `role`, `content`, `model`, `sources`)

### 5. Run the app
```bash
uv run streamlit run app.py
```
