# Production-Ready RAG Portfolio Chatbot

This repository contains a production-grade, secure, and observable Retrieval-Augmented Generation (RAG) conversational chatbot designed to act as an interactive portfolio assistant. It answers questions about projects, experience, and skills using local documents (Markdown, TXT, PDF) as its source of truth.

The project wraps a robust LangChain RAG pipeline inside a production FastAPI shell equipped with enterprise-ready security, caching, rate limiting, and monitoring features.

---

## 🚀 Key Features

### 1. Advanced RAG & Memory
- **Auto-Chunking Strategy**: Detects file types dynamically and uses optimized text splitters (including `MarkdownHeaderTextSplitter` for header-aware splitting).
- **Conversational Memory**: Rewrites follow-up questions into standalone queries based on chat history.
- **Source Citation**: Automatically tracks and displays source document references with responses.
- **Local Embeddings**: Uses `sentence-transformers/all-MiniLM-L6-v2` locally for zero-cost, private text embeddings.

### 2. Enterprise Security Shell
- **Prompt Injection Defense**: Evaluates incoming queries against regex patterns to block jailbreaks, role-hijacking, and instructions override.
- **PII Masking**: Automatically detects and redacts sensitive information (emails, phone numbers, SSNs, credit cards) on both incoming user queries and outgoing LLM responses.
- **Output Sanitization**: Blocks responses containing potentially harmful content or key leaks.

### 3. Production Infrastructure
- **Response Caching**: An in-memory TTL (Time-to-Live) cache using SHA-256 normalized query keys to eliminate duplicate LLM calls and reduce API costs.
- **Observability**: JSON structured logging for ELK/Datadog ingestion, request timing, and metrics endpoints (`/metrics`, `/health`, `/cache/stats`).
- **Rate Limiting**: Endpoint protection via `slowapi` to mitigate spam.
- **Dockerized Architecture**: Fully containerized multi-container setup (`docker-compose`) running on Python 3.12-slim with container health checks and non-root users (`appuser`) for security best practices.

---

## 🛠️ Tech Stack

- **Backend**: FastAPI, Uvicorn, Python 3.12
- **Frontend**: Streamlit
- **LLM Orchestration**: LangChain, LangChain-Chroma, LangChain-Groq (LLaMA models)
- **Vector DB**: ChromaDB (SQLite storage)
- **Deployment**: Docker, Docker Compose
