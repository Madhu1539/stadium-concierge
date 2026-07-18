<div align="center">

# 🏟️ AI Stadium Concierge

### Intelligent Fan Experience Platform for the FIFA World Cup 2026

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev)
[![Gemini](https://img.shields.io/badge/Gemini_AI-3.5_Flash-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://docker.com)
[![License](https://img.shields.io/badge/License-Hackathon-orange?style=for-the-badge)](#license)

A GenAI-powered concierge platform that transforms the stadium experience — helping fans navigate venues, find food, check policies, and access services in **15+ languages**, while equipping operations staff with **real-time crowd intelligence** and **AI-generated safety briefings**.

---

[Features](#-features) · [Architecture](#-architecture) · [Quick Start](#-quick-start) · [API Reference](#-api-reference) · [Project Structure](#-project-structure)

</div>

---

## ✨ Features

### 🤖 Multilingual AI Concierge

| Capability | Description |
|:--|:--|
| **RAG-Grounded Chat** | Answers are sourced exclusively from a curated knowledge base covering stadium maps, policies, food & beverage, transport, accessibility, and match schedules — minimizing hallucination |
| **Streaming Responses** | Token-by-token Server-Sent Events (SSE) streaming for instant, real-time feedback |
| **15+ Languages** | Automatic language detection with full response translation — supports English, Spanish, French, Arabic, Portuguese, German, Japanese, Korean, Chinese (Simplified & Traditional), Hindi, Italian, Dutch, Russian, and Turkish |
| **Voice I/O** | Browser-native speech recognition (STT) and text-to-speech (TTS) for hands-free interaction |
| **Source Citations** | Every answer surfaces the specific knowledge base sections it was derived from for transparency |
| **Conversation Memory** | Multi-turn sessions with persistent chat history for contextual follow-ups |

### 📊 Crowd Density Advisory Dashboard

| Capability | Description |
|:--|:--|
| **Interactive Heatmap** | SVG stadium map with real-time color-coded zone density overlays (green → yellow → red) |
| **Time-Series Forecasting** | Prophet-based (or moving-average fallback) density predictions across 15 / 30 / 60-minute horizons |
| **Sparkline Trends** | Per-zone historical density graphs for at-a-glance trend analysis |
| **Automated Advisories** | Rule-based severity classification (GREEN / YELLOW / RED) with configurable density thresholds |
| **AI Staff Briefings** | Gemini generates plain-English, radio-ready briefings for operations staff with recommended actions |
| **Match-Day Simulation** | Realistic arrival → kickoff → halftime → departure crowd curves for live demos with zone-type–aware modeling |

---

## 🏗️ Architecture

```
┌─────────────────────┐          ┌──────────────────────────────────────────────┐
│                     │          │              FastAPI Backend                 │
│    React 19 + Vite  │  REST /  │                                              │
│    ─────────────── │  SSE     │   ┌───────────┐      ┌──────────────────┐    │
│    • Concierge Chat │◄────────►│   │  Chat API  │      │    Crowd API     │    │
│    • Crowd Dashboard│          │   └─────┬─────┘      └────────┬─────────┘    │
│    • Voice I/O      │          │         │                     │              │
│    • Language Select │          │   ┌─────▼─────┐      ┌───────▼──────────┐   │
│                     │          │   │ Concierge  │      │  Forecast +      │   │
└─────────────────────┘          │   │  Service   │      │  Advisory Svc    │   │
                                 │   └─────┬─────┘      └───────┬──────────┘   │
                                 │         │                     │              │
                                 │   ┌─────▼─────────────────────▼──────────┐   │
                                 │   │        AI Layer (Gemini + RAG)       │   │
                                 │   │  • LLM Client    • Retriever        │   │
                                 │   │  • Embeddings    • Language Detect   │   │
                                 │   │  • Rate Limiter  • Prompt Templates │   │
                                 │   └──────────────────┬──────────────────┘   │
                                 │                      │                      │
                                 │   ┌──────────────────▼──────────────────┐   │
                                 │   │   PostgreSQL + pgvector / SQLite    │   │
                                 │   │  • Documents   • Crowd Readings    │   │
                                 │   │  • Alerts      • Chat Sessions     │   │
                                 │   └─────────────────────────────────────┘   │
                                 └──────────────────────────────────────────────┘
```

---

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
|:------|:-----------|:--------|
| **Frontend** | React 19 + Vite 8 | SPA with SSE streaming, SVG heatmaps, sparklines |
| **Backend** | Python 3.11+ + FastAPI | Async REST API with SSE support |
| **AI / LLM** | Google Gemini 3.5 Flash | Chat generation, advisory briefings, query translation |
| **Embeddings** | Gemini Embedding 001 / sentence-transformers | Vector embeddings for RAG retrieval |
| **Vector Store** | PostgreSQL + pgvector (SQLite fallback) | Document storage with similarity search |
| **Forecasting** | Prophet (Meta) / Moving-average fallback | Time-series crowd density prediction |
| **Streaming** | Server-Sent Events (SSE) | Real-time token streaming to frontend |
| **Infrastructure** | Docker Compose + Nginx | Production-ready containerized deployment |

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.11+** and **Node.js 18+** (for local development)
- **Docker & Docker Compose** (for containerized deployment)
- **Google Gemini API Key** — [Get one free at ai.google.dev](https://ai.google.dev)

### Option A: Docker Compose (Recommended)

```bash
# 1. Clone the repository
git clone https://github.com/your-org/smart-stadiums.git
cd smart-stadiums

# 2. Configure environment
cp .env.example .env
# Edit .env and set your GEMINI_API_KEY

# 3. Start all services
docker-compose up -d
```

This launches:

| Service | Container | Port |
|---------|-----------|------|
| PostgreSQL (pgvector) | `stadium-db` | `5432` |
| FastAPI Backend | `stadium-backend` | `8000` |
| Vite Dev Server | `stadium-frontend` | `5173` |

```bash
# 4. Seed the database and ingest the knowledge base
docker exec -it stadium-backend bash
python -m scripts.seed_db
python -m scripts.ingest_knowledge

# (Optional) Train Prophet forecasting models
python -m app.ml.train
```

### Option B: Local Development (Without Docker)

#### Backend

```bash
cd backend

# Create and activate virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS / Linux

# Install dependencies
pip install -e ".[dev]"

# Start the API server (auto-reloads on code changes)
uvicorn app.main:app --reload --port 8000
```

> **Note:** If PostgreSQL is not available, the backend automatically falls back to a local SQLite database (`stadium.db`).

#### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Open the App

| Page | URL |
|------|-----|
| 🤖 AI Concierge | [http://localhost:5173](http://localhost:5173) |
| 📊 Crowd Dashboard | [http://localhost:5173/crowd](http://localhost:5173/crowd) |
| 📖 API Documentation | [http://localhost:8000/docs](http://localhost:8000/docs) |

---

## ⚙️ Configuration

All configuration is managed via environment variables (`.env` files). The backend reads from both `backend/.env` and the project root `.env`.

| Variable | Default | Description |
|:---------|:--------|:------------|
| `GEMINI_API_KEY` | — | **Required.** Your Google Gemini API key |
| `LLM_MODEL` | `gemini-3.5-flash` | Gemini model for chat and advisory generation |
| `EMBEDDING_MODEL` | `gemini` | Embedding provider: `gemini` or `local` (sentence-transformers) |
| `DATABASE_URL` | `postgresql+asyncpg://...` | Primary database connection string |
| `LOG_LEVEL` | `INFO` | Logging verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| `CORS_ORIGINS` | `http://localhost:5173,...` | Comma-separated list of allowed CORS origins |
| `SIMULATION_SPEED` | `1.0` | Multiplier for crowd simulation speed |

> **Important:** After changing any `.env` variable, you must restart the backend server for changes to take effect.

---

## 📡 API Reference

### Chat Endpoints

| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `POST` | `/api/chat` | Non-streaming chat — returns full response |
| `POST` | `/api/chat/stream` | SSE streaming chat — token-by-token response |
| `GET` | `/api/chat/history/{session_id}` | Retrieve conversation history for a session |

### Crowd Endpoints

| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `GET` | `/api/crowd/density` | Current density reading per zone (heatmap data) |
| `GET` | `/api/crowd/density/{zone_id}/history` | Historical density readings for a zone (sparkline) |
| `GET` | `/api/crowd/forecast` | Density forecast for all zones |
| `GET` | `/api/crowd/advisories` | All currently active advisories |
| `POST` | `/api/crowd/advisories/generate` | Trigger advisory generation *(admin key required)* |
| `POST` | `/api/crowd/simulate/tick` | Advance match-day simulation by one tick *(admin key required)* |

### System Endpoints

| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `GET` | `/api/health` | Health check |
| `GET` | `/` | Service info and documentation links |

> **Swagger UI** is available at [`/docs`](http://localhost:8000/docs) for interactive API exploration.

---

## 📁 Project Structure

```
Smart Stadiums/
├── .env                          # Root environment variables
├── .env.example                  # Environment template
├── docker-compose.yml            # Multi-service orchestration
│
├── backend/
│   ├── .env                      # Backend-specific environment
│   ├── pyproject.toml            # Python dependencies and metadata
│   ├── alembic/                  # Database migration scripts
│   ├── app/
│   │   ├── main.py               # FastAPI application factory
│   │   ├── config.py             # Pydantic settings (env → config)
│   │   ├── ai/
│   │   │   ├── llm_client.py     # Async Gemini API wrapper with retry
│   │   │   ├── embeddings.py     # Gemini / sentence-transformers embeddings
│   │   │   ├── retriever.py      # Vector similarity search (RAG)
│   │   │   ├── language.py       # Language detection and translation
│   │   │   ├── rate_limiter.py   # API rate limiting
│   │   │   └── prompts/          # System prompt templates
│   │   ├── api/
│   │   │   ├── chat.py           # Chat REST + SSE endpoints
│   │   │   ├── crowd.py          # Crowd density + advisory endpoints
│   │   │   └── health.py         # Health check endpoint
│   │   ├── db/
│   │   │   ├── models.py         # SQLAlchemy ORM models (pgvector)
│   │   │   └── session.py        # Async engine + session factory
│   │   ├── ml/
│   │   │   └── predict.py        # Prophet forecasting with JSON serialization
│   │   ├── schemas/              # Pydantic request/response schemas
│   │   └── services/
│   │       ├── concierge.py      # RAG → LLM orchestration pipeline
│   │       ├── crowd_forecast.py # Density forecasting with caching
│   │       └── crowd_advisory.py # Threshold evaluation + AI briefings
│   ├── data/
│   │   └── knowledge_base/       # Curated venue knowledge (6 markdown files)
│   │       ├── stadium_map.md
│   │       ├── food_beverage.md
│   │       ├── policies.md
│   │       ├── accessibility.md
│   │       ├── schedule.md
│   │       └── transport.md
│   ├── scripts/                  # DB seeding and knowledge ingestion
│   └── tests/                    # Pytest test suite
│
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── App.jsx               # React Router setup
│       ├── main.jsx              # Application entry point
│       ├── index.css             # Global styles
│       ├── api/                  # Backend API client functions
│       ├── components/
│       │   ├── ChatWindow.jsx    # Streaming chat interface
│       │   ├── ChatBubble.jsx    # Message rendering with markdown
│       │   ├── StadiumMap.jsx    # Interactive SVG heatmap
│       │   ├── DensityHeatmap.jsx# Density visualization overlay
│       │   ├── TrendSparkline.jsx# Per-zone trend mini-charts
│       │   ├── AdvisoryCard.jsx  # Advisory display cards
│       │   ├── LanguageSelector.jsx # Language picker dropdown
│       │   ├── VoiceButton.jsx   # Speech-to-text toggle
│       │   └── Navbar.jsx        # Navigation bar
│       ├── hooks/                # Custom React hooks
│       ├── pages/
│       │   ├── ConciergePage.jsx # AI chat page
│       │   └── CrowdDashboardPage.jsx # Crowd analytics page
│       └── utils/                # Shared utilities
│
└── infra/
    ├── init-db.sql               # PostgreSQL initialization
    └── nginx.conf                # Reverse proxy configuration
```

---

## 📚 Knowledge Base

The AI Concierge is grounded in a curated knowledge base of **6 domain-specific documents** covering MetLife Stadium:

| Document | Content |
|:---------|:--------|
| `stadium_map.md` | Venue layout, gates, zones, seating sections, and wayfinding |
| `food_beverage.md` | Food vendors, dietary options (halal, kosher, vegan), locations |
| `policies.md` | Entry policies, prohibited items, bag rules, re-entry guidelines |
| `accessibility.md` | Wheelchair access, elevators, ADA services, pregnant/elderly accommodations |
| `schedule.md` | Match schedule, event timings, gate opening times |
| `transport.md` | Parking, public transit, rideshare drop-offs, shuttle services |

These documents are chunked, embedded, and stored in the vector database during the ingestion step. At query time, the retriever performs similarity search to surface the most relevant chunks as context for the LLM.

---

## 🧪 Testing

```bash
cd backend
pip install -e ".[dev]"
pytest
```

---

## 🤝 Contributing

1. **Fork** the repository
2. **Create** a feature branch (`git checkout -b feature/your-feature`)
3. **Commit** your changes (`git commit -m "Add your feature"`)
4. **Push** to the branch (`git push origin feature/your-feature`)
5. **Open** a Pull Request

---

<div align="center">

Made with ❤️ Cricket fans worldwide

**[⬆ Back to Top](#-ai-stadium-concierge)**

</div>
