# AI Knowledge Assistant

A production-style RAG (Retrieval-Augmented Generation) backend that lets users upload PDF documents and chat with an AI assistant that answers questions grounded in those documents — with citations, conversation memory, and streaming responses.

## Features

- 🔐 JWT-based authentication (signup/login)
- 📄 PDF upload with background processing (Celery + Redis)
- 🔍 Semantic search over documents using ChromaDB + sentence-transformers
- 💬 Multi-turn chat with conversation memory and query rewriting
- ⚡ Streaming responses (Server-Sent Events)
- 📌 Source citations for every answer
- 🐳 Fully containerized with Docker Compose
- ✅ Automated tests with pytest

## Tech Stack

| Layer | Technology |
|---|---|
| API Framework | FastAPI |
| Database | PostgreSQL + SQLAlchemy + Alembic |
| Vector Store | ChromaDB |
| Background Jobs | Celery + Redis |
| LLM | Anthropic Claude API |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) |
| Auth | JWT |
| Containerization | Docker + Docker Compose |
| Testing | pytest |

## Architecture

[Indexing pipeline: Upload → Background job → Load PDF → Chunk → Embed → Store in ChromaDB]

[Query pipeline: Chat message → Query rewriting → Vector search → Grounded prompt → Streamed answer with citations]

## Getting Started

### Prerequisites
- Docker & Docker Compose installed

### Setup

1. Clone the repo:
   \`\`\`bash
   git clone https://github.com/YOUR-USERNAME/ai-knowledge-assistant.git
   cd ai-knowledge-assistant
   \`\`\`

2. Copy the example environment file and fill in your own values:
   \`\`\`bash
   cp .env.example .env
   \`\`\`
   Add your own `ANTHROPIC_API_KEY` and a random `JWT_SECRET_KEY`.

3. Start everything with Docker Compose:
   \`\`\`bash
   docker-compose up --build
   \`\`\`

4. Run database migrations:
   \`\`\`bash
   docker-compose exec api alembic upgrade head
   \`\`\`

5. The API is now running at `http://localhost:8000` — interactive docs at `http://localhost:8000/docs`


## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/signup` | Create a new account |
| POST | `/auth/login` | Log in, receive a JWT |
| POST | `/documents/upload` | Upload a PDF (auth required) |
| POST | `/chat/` | Chat with your documents (auth required, streams response) |

## Project Structure

\`\`\`
app/
├── api/          # Route handlers
├── models/       # SQLAlchemy database models
├── schemas/      # Pydantic request/response schemas
├── services/     # Business logic (RAG pipeline, auth, LLM calls)
├── db/           # Database + vector store connections
├── workers/      # Celery background tasks
└── core/         # Security, logging
\`\`\`

## Known Limitations

- No rate limiting yet
- Dense vector search only (no hybrid search/reranking)
- Test coverage doesn't yet include the RAG pipeline itself (would require mocking LLM calls)
