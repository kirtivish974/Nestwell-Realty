<div align="center">

# 🏛️ Nestwell Realty — LeadFlow AI

### Luxury Real Estate Website + Autonomous AI Concierge, Lead Qualification & Booking Engine

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangChain](https://img.shields.io/badge/LangChain-LCEL-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)](https://python.langchain.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-StateGraph-FF6B6B?style=for-the-badge)](https://langchain-ai.github.io/langgraph/)
[![Weaviate](https://img.shields.io/badge/Weaviate-1.32.2-00C853?style=for-the-badge&logo=weaviate&logoColor=white)](https://weaviate.io/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![AWS](https://img.shields.io/badge/AWS-EC2_Deployed-FF9900?style=for-the-badge&logo=amazonaws&logoColor=white)](https://aws.amazon.com/ec2/)

**Live Demo:** `http://3.109.202.14:8000/`

</div>

---

## 📖 Overview

**LeadFlow AI** is an end-to-end real-estate automation platform built for **Nestwell Realty**. It combines a luxury obsidian-and-gold customer-facing website with an embedded AI concierge that handles:

- **Grounded RAG Q&A** over real-estate knowledge documents (listings, brokerage policies, NRI desk, fees)
- **Multi-turn Lead Qualification** via a LangGraph state machine (collects intent, property type, location, budget, timeline, name, email, phone)
- **Real-time Appointment Booking** via Google Calendar API free/busy lookup & event creation
- **CRM Synchronization** to Google Sheets with stable session-keyed rows
- **Sales Notifications** via Gmail SMTP App Password
- **Hybrid Persistence** using SQLite for application state + Google APIs for external workflows

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    UI["Website Chat UI (Luxury Static Frontend)"] -->|HTTP POST /api/chat| API["FastAPI Backend"]
    API --> Router{"Intent / Workflow Router"}
    
    Router -->|"FAQ / Property Query"| RAG["RAG Pipeline"]
    Router -->|"Buy / Rent / Booking Intent"| Agent["LangGraph Lead Agent"]
    
    RAG --> Weaviate[("Weaviate Vector Store (MyDocs)")]
    RAG --> LLM["LLM Service (Groq primary + Gemini fallback)"]
    
    Agent --> LLM
    Agent --> SQLite[("SQLite Database (leads, appointments)")]
    
    SQLite --> GCal["Google Calendar API (Availability + Booking)"]
    SQLite --> GSheets["Google Sheets API (Lead CRM Sync)"]
    GSheets --> Gmail["Gmail SMTP (Sales Notifications)"]
```

---

## ⚡ Runtime Workflows

### 1. RAG Question-Answering Workflow
> *Example: "What are the brokerage and service fees?"*

| Step | Operation | Component |
| :--- | :--- | :--- |
| **1. Receive** | FastAPI ingests message, session ID, and history | `app/api/chat.py` |
| **2. Route** | Classifies FAQ/property question vs. lead intent | `app/api/chat.py` |
| **3. Retrieve** | Hybrid BM25 + Vector search (`alpha=0.5`) in Weaviate | `app/rag/retriever.py` |
| **4. Generate** | Grounded, human-style answer via LangChain LCEL | `app/rag/chain.py`, `app/services/llm_service.py` |
| **5. Respond** | Returns natural language answer + source metadata | `app/api/chat.py` |

### 2. Lead Qualification Workflow (LangGraph)
> *Example: "I want to buy a 3 BHK flat in Pune under 1.5 Cr"*

| Step | Operation | Component |
| :--- | :--- | :--- |
| **1. Detect Intent** | Routes to LangGraph state machine | `app/agents/graph.py` |
| **2. Collect Details** | Extracts fields with latest-turn precedence & fallback parsing | `app/agents/nodes.py` |
| **3. Validate** | Pydantic schema checks required fields & formats | `app/schemas/lead.py` |
| **4. Qualify** | Deterministic rules classify lead (`hot` / `warm` / `cold`) | `app/agents/nodes.py` |
| **5. Persist** | Upserts lead + conversation summary into SQLite | `app/database/crud.py` |
| **6. Retrieve & Offer** | Fetches matching listings + live calendar slots | `app/agents/tools.py` |

### 3. Appointment Booking Workflow
> *Example: "yes schedule NW-112 for 10 am"*

1. **Free/Busy Lookup:** Booking service queries Google Calendar for open slots.
2. **Slot Selection:** User selects slot; backend re-validates availability.
3. **Event Creation:** Google Calendar API inserts event → returns real `event_id`.
4. **Persistence:** `event_id` saved to SQLite `appointments` table.
5. **CRM + Alert:** Lead row updated in Google Sheets + Gmail sent to sales team.
6. **Confirmation:** Bot confirms with real Event ID and renders confirmation card in UI.

---

## 🛠️ Tech Stack

| Layer | Technology | Role |
| :--- | :--- | :--- |
| **Frontend** | HTML5, CSS3, Vanilla JS (`frontend/static/index.html`) | Obsidian/Champagne Gold luxury UI + floating AI Concierge widget |
| **API Framework** | FastAPI + Uvicorn | Async REST endpoints, validation, static mounting |
| **Orchestration** | LangGraph + LangChain LCEL | Multi-turn lead state machine & grounded RAG chains |
| **Vector DB** | Weaviate `1.32.2` (Docker) | Stores 41 chunks (9 markdown docs) with 3072-dim Gemini embeddings |
| **Embeddings** | `models/gemini-embedding-001` | Self-provided vectors in Weaviate collection `MyDocs` |
| **LLM Primary** | Groq (`openai/gpt-oss-120b`) | Ultra-low latency extraction & conversational replies |
| **LLM Fallback** | Gemini (`gemini-2.5-flash-lite` / `flash`) | Automatic fallback via `.with_fallbacks()` |
| **App Database** | SQLite + SQLAlchemy | Persistent lead & appointment records (`leadflow.db`) |
| **Booking** | Google Calendar API | Free/busy check + event creation |
| **CRM** | Google Sheets API | Header-mapped lead row upsert/append |
| **Notifications** | Gmail SMTP (App Password) | Instant sales team email alerts |
| **Deployment** | Docker Compose + AWS EC2 | Containerized full-stack deployment |

---

## 📂 Project Structure

```text
Nestwell Realty/
├── app/
│   ├── main.py                     # FastAPI entrypoint, static mount, routers
│   ├── config.py                   # Environment variables + Settings shim
│   ├── api/
│   │   ├── chat.py                 # POST /api/chat (RAG vs lead_agent router)
│   │   ├── leads.py                # Lead CRUD endpoints
│   │   └── appointments.py         # Slot listing & booking endpoints
│   ├── agents/
│   │   ├── state.py                # LeadState TypedDict
│   │   ├── nodes.py                # collect, qualify, retrieve, respond, book nodes
│   │   ├── graph.py                # LangGraph StateGraph + session cache
│   │   └── tools.py                # Calendar slot search & booking helpers
│   ├── rag/
│   │   ├── loader.py               # Loads markdown + JSON datasets
│   │   ├── chunking.py             # Header-aware breadcrumb chunking
│   │   ├── embeddings.py           # Weaviate client + Gemini embeddings
│   │   ├── ingestion.py            # CLI: python -m app.rag.ingestion
│   │   ├── retriever.py            # Hybrid search (BM25 + vector)
│   │   └── chain.py                # Human-style RAG LCEL chain
│   ├── services/
│   │   ├── llm_service.py          # Groq + Gemini fallback runnable
│   │   ├── booking_service.py      # Google Calendar API adapter
│   │   ├── crm_service.py          # Google Sheets header-mapped sync
│   │   └── notification_service.py # Gmail SMTP notifications
│   ├── database/
│   │   ├── connection.py           # SQLAlchemy engine & session
│   │   ├── models.py               # Lead & Appointment tables
│   │   └── crud.py                 # Upsert & appointment operations
│   └── schemas/
│       └── lead.py                 # Pydantic models
├── credentials/
│   └── service-account.json        # Google Service Account key (gitignored)
├── dataset/                        # 9 real-estate markdown knowledge docs
├── frontend/
│   └── static/index.html           # Luxury website + floating chat widget
├── Dockerfile                      # Python 3.11-slim container build
├── docker-compose.yml              # API + Weaviate orchestration
├── requirements.txt                # Python dependencies
└── .env                            # Secrets & configuration (gitignored)
```

---

## 🚀 Quick Start (Local / Docker)

### 1. Clone & Configure Environment

```bash
git clone https://github.com/kirtivish974/Nestwell-Realty.git
cd Nestwell-Realty
cp .env.example .env
```

Populate `.env` with your keys:

```env
# Vector DB
WEAVIATE_URL=http://localhost:8080
WEAVIATE_COLLECTION=MyDocs

# LLM Providers
GROQ_API_KEY=your_groq_key
GOOGLE_API_KEY=your_gemini_key

# Google Service Account (Calendar + Sheets)
GOOGLE_SERVICE_ACCOUNT_FILE=credentials/service-account.json
GOOGLE_CALENDAR_ID=your_email@gmail.com
GOOGLE_SHEETS_ID=your_spreadsheet_id
GOOGLE_SHEETS_TAB=Leads

# Gmail SMTP Notification
GMAIL_SENDER=your_email@gmail.com
SALES_NOTIFICATION_EMAIL=your_email@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
```

### 2. Run Locally (Python)

```bash
# Start Weaviate
docker compose up -d weaviate

# Install dependencies
pip install -r requirements.txt

# Ingest dataset (9 docs → 41 chunks)
python -m app.rag.ingestion

# Start FastAPI server
python -m uvicorn app.main:app --reload
```

Open **`http://127.0.0.1:8000/`** for the website or **`http://127.0.0.1:8000/docs`** for Swagger API.

### 3. Run Full Stack with Docker Compose

```bash
docker compose up -d --build
docker exec -it nestwell-api python -m app.rag.ingestion
```

---

## 🔐 Google Cloud & API Setup

1. **Create a Google Cloud Project** and enable:
   - Google Calendar API
   - Google Sheets API
   - Google Drive API
2. **Create a Service Account**, download the JSON key → save to `credentials/service-account.json`.
3. **Share your Google Calendar** with the service account's `client_email` with **"Make changes to events"** permission.
4. **Share your Google Sheet** with the `client_email` as **Editor**, and ensure a tab named `Leads` exists.
5. **Generate a Gmail App Password**:
   - Enable 2-Step Verification on the sender Gmail account.
   - Visit `myaccount.google.com/apppasswords` → generate 16-character password → set as `GMAIL_APP_PASSWORD`.

---

## ☁️ AWS EC2 Deployment

```bash
# On Ubuntu / Amazon Linux 2023 EC2 instance (t3.micro + 2GB Swap)
sudo dnf install -y docker git docker-compose-plugin
sudo systemctl enable --now docker
sudo usermod -aG docker $USER

# Create 2GB swap for 1GB RAM instances
sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile
sudo mkswap /swapfile && sudo swapon /swapfile

# Clone repository
git clone https://github.com/kirtivish974/Nestwell-Realty.git nestwell
cd nestwell

# Update WEAVIATE_URL inside container network
sed -i 's|WEAVIATE_URL=.*|WEAVIATE_URL=http://weaviate:8080|' .env

# Build & start
docker compose up -d --build

# Run one-time ingestion
docker exec -it nestwell-api python -m app.rag.ingestion
```

Ensure EC2 Security Group allows inbound **TCP 8000** (API/Website) and **TCP 22** (SSH).

---

## 💬 Sample Conversation Flow

```text
User: I want to buy a 3 BHK flat in Pune
Bot:  Got it — you're looking for a 3 BHK flat to buy in Pune. Could you share your budget range?

User: 1.5 Cr
Bot:  Noted your budget of ₹1.5 Cr. What is your preferred timeline for moving in?

User: 1 week
Bot:  Great — here are 2 matching properties: NW-104 (3 BHK, Baner, ₹1.38 Cr)...
      Available slots: 2026-12-22T10:00:00, 2026-12-22T10:30:00...

User: yes schedule NW-104 for 10 am
Bot:  All set! Your site visit for NW-104 is confirmed for 2026-12-22T10:00:00.
      Event ID: ibpaohpekmh1lugprbl4sggc3o. Our team has been notified.
```

---

## 🧠 Key Engineering Rules

- **No hallucinated bookings:** Code never confirms a booking until Google Calendar API returns `status == "confirmed"`.
- **Latest-turn precedence:** Extraction always overwrites stale fields if the user updates a requirement mid-chat.
- **Human-style replies:** RAG and conversational prompts enforce plain-spoken 1–4 sentence answers without Markdown tables or raw chunk dumps.
- **Hybrid persistence:** SQLite holds runtime application truth; Google Sheets acts as the human CRM mirror; Weaviate holds vectorized domain knowledge.
- **Mock fallbacks:** All external integrations degrade gracefully in local dev when credentials aren't present.

---

<div align="center">
  <sub>Built with FastAPI, LangGraph, Weaviate, and Google APIs • Nestwell Realty © 2026</sub>
</div>
