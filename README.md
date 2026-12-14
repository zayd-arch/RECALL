# RECALL

**RECALL** is a RAG-powered document Q&A and study app built with Streamlit. Upload PDF documents—lecture notes, textbooks, or research papers—and generate summaries, flashcards, key takeaways, or ask targeted questions grounded directly in your material.

**Live Demo:** [Open RECALL](https://skbjlcmoqbux6mjuacjhkk.streamlit.app/)

---

## Motivation

- Transitioning from small predictive ML models toward applied LLM and Retrieval-Augmented Generation (RAG) systems.
- Evolving **RECALL** from a basic PDF parser into an end-to-end interactive application with persistent user history.
- Exploring how retrieval pipelines, session isolation, and database persistence work together in practice.

---

## Features

- **PDF Ingestion & Parsing:** Upload one or multiple PDFs to extract, chunk, and index text automatically.
- **Context-Aware Q&A:** Ask targeted questions and receive answers grounded in retrieved source passages.
- **Study Material Generation:** Summarize dense chapters, extract core concepts, and generate flashcards for active recall.
- **Authentication & Persistence:** User registration and login backed by PostgreSQL, `bcrypt` password hashing, and parameterized queries via `psycopg` to prevent SQL injection, plus indexes on `conversation` (`id_usr`) and `messages` (`id_convo`) for faster history lookups.
- **Retrieval Evaluation:** Evaluation script (`eval.py`) to test synthetic Q/A generation, critiquing, and retrieval quality.
- **Interactive Web Interface:** Chat UI built with Streamlit.
- **Hybrid Retrieval (Dense + BM25):** Combines semantic vector search with lexical BM25 matching to improve recall on both conceptual queries and exact terms.
- **Sidebar Chat History:** Switch between past conversations or start a new chat, with conversation subjects and messages persisted in PostgreSQL.

---

## Tech Stack

- **LangChain:** Orchestrates the RAG pipeline—prompting, LLM calls, embeddings (via HuggingFace `SentenceTransformers`), and chunking (`RecursiveCharacterTextSplitter`, chosen over semantic chunking after benchmarking showed minimal accuracy gains relative to added latency and embedding overhead).
- **LLM Provider:** Groq (`openai/gpt-oss-120b`).
- **Vector Store:** ChromaDB (in-memory collection per session to keep uploaded PDF context isolated).
- **Database & Auth:** PostgreSQL (`auth`, `conversation`, and `messages` tables) for user credentials (`bcrypt`), conversation subjects, and message history.
- **PDF Parsing:** `pypdf` for text extraction.
- **Frontend:** Streamlit for the chat interface, sidebar history, and session state management.
- **Retrieval & Indexing:** Dense embeddings via HuggingFace `SentenceTransformers` + ChromaDB paired with **BM25** lexical search for hybrid retrieval.

---

## Architecture

- *To be updated with the latest auth, persistence, and sidebar flow.*

![RECALL Architecture](imgs/archi_last.jpeg)

---

## Installation

### 1. Clone the repository
```bash
git clone [https://github.com/zayd-arch/RECALL](https://github.com/zayd-arch/RECALL)
cd RECALL
