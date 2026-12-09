# RECALL

**RECALL** is an AI-powered study assistant built with Retrieval-Augmented Generation (RAG). Upload PDF documents—lecture notes, textbooks, or research papers—and generate summaries, flashcards, key takeaways, or ask targeted questions grounded directly in your material.

**Live Demo:** [Open RECALL](https://skbjlcmoqbux6mjuacjhkk.streamlit.app/)

---

## Motivation

- Transitioning from small predictive ML models toward applied LLM and Retrieval-Augmented Generation (RAG) systems.
- Evolving **RECALL** from a basic PDF parser into an end-to-end interactive study assistant.
- Exploring how retrieval pipelines, memory, and agentic workflows are structured in production.

---

## Features

- **PDF Ingestion & Parsing:** Upload one or multiple PDFs to extract, chunk, and index text automatically.
- **Context-Aware Q&A:** Ask targeted questions and receive answers grounded in retrieved source passages.
- **Study Material Generation:** Summarize dense chapters, extract core concepts, and generate flashcards for active recall.
- **Authentication & Persistence:** User registration and login backed by PostgreSQL, password hashing, and parameterized queries to prevent SQL injection.
- **Retrieval Evaluation:** Dedicated evaluation dataset to measure and validate retrieval quality.
- **Interactive Web Interface:** Clean, responsive UI built with Streamlit.
- **Hybrid Retrieval (Dense + BM25):** Combines semantic vector search with lexical BM25 matching (returning structured result dicts) to improve recall on both conceptual queries and exact terms.
---

## Tech Stack

- **LangChain:** Orchestrates the RAG pipeline—document parsing, prompting, LLM integration, embeddings (via HuggingFace `SentenceTransformers`), and chunking (`RecursiveCharacterTextSplitter`—chosen over semantic chunking after benchmarking showed minimal accuracy gains relative to the added latency and embedding overhead).
- **LLM Provider:** Groq (`openai/gpt-oss-120b`).
- **Vector Database:** ChromaDB for local vector storage and similarity search.
- **Database & Auth:** PostgreSQL for user account persistence with hashed credentials.
- **PDF Parsing:** `pypdf` for text extraction.
- **Frontend:** Streamlit for the chat interface and session state management.
- **Retrieval & Indexing:** Dense embeddings via HuggingFace `SentenceTransformers` + ChromaDB paired with **BM25** lexical search for hybrid retrieval.
---

## Architecture
- to be updated to include new feature later
![RECALL Architecture](imgs/architecture.jpg)

---

## Installation

### 1. Clone the repository
```bash
git clone (https://github.com/zayd-arch/RECALL)
cd RECALL



