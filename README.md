 <div align="center">

# 🏛️ Nestwell Realty — LeadFlow AI

### Luxury Real Estate Website | RAG-Based AI Concierge | Autonomous Lead Qualification & Appointment Booking

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangChain](https://img.shields.io/badge/LangChain-LCEL-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)](https://python.langchain.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-StateGraph-FF6B6B?style=for-the-badge)](https://langchain-ai.github.io/langgraph/)
[![Weaviate](https://img.shields.io/badge/Weaviate-1.32.2-00C853?style=for-the-badge&logo=weaviate&logoColor=white)](https://weaviate.io/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![AWS](https://img.shields.io/badge/AWS-EC2-FF9900?style=for-the-badge&logo=amazonaws&logoColor=white)](https://aws.amazon.com/ec2/)

**🌐 Live Demo:** http://3.109.202.14:8000/

</div>

---

## 📖 Overview

**LeadFlow AI** is an end-to-end real estate automation platform developed for a demonstration company, **Nestwell Realty**.

The platform combines a luxury real estate website with an AI-powered concierge capable of answering property-related questions, qualifying potential customers, recommending matching properties, and scheduling appointments.

Unlike a basic chatbot, LeadFlow AI combines Retrieval-Augmented Generation (RAG), LangGraph-based workflow orchestration, external API integrations, and persistent application storage to automate the customer acquisition process.

### Core Capabilities

- **Grounded RAG Question Answering:** Answers questions using real estate knowledge documents, property listings, brokerage policies, NRI services, and fee structures.
- **Multi-turn Lead Qualification:** Collects customer requirements through a LangGraph state machine.
- **Intelligent Property Matching:** Retrieves relevant property listings based on customer requirements.
- **Real-time Appointment Booking:** Checks Google Calendar availability and creates actual calendar events.
- **CRM Synchronization:** Automatically synchronizes qualified leads with Google Sheets.
- **Sales Notifications:** Sends appointment and lead notifications through Gmail SMTP.
- **Persistent Conversations:** Maintains lead and appointment information using SQLite.
- **LLM Reliability:** Uses a multi-model fallback architecture to handle API failures and rate limits.

---

## 📊 RAG & AI Agent Evaluation

One of the major engineering improvements in this project was building a custom evaluation framework to measure the reliability of the RAG pipeline and identify weaknesses in the AI workflows.

Instead of relying on a few manually tested questions, I created an evaluation dataset containing **101 test prompts**.

### Evaluation Dataset

| Dataset | Test Cases | Purpose |
|---|---:|---|
| Factual Recall | 84 | Verify accurate retrieval of known business and property information |
| Unanswerable Questions | 17 | Test whether the system refuses or clarifies when information is unavailable |
| **Total** | **101** | **Complete evaluation suite** |

Evaluation infrastructure:
- Evaluation runner: `tests/eval_runner.py`
- Ground-truth facts: `eval-sets/facts.json`
- Unanswerable questions: `eval-sets/gaps.json`
- Deployment tested: AWS EC2 + Docker Compose + Weaviate

### Before vs. After Improvements

The evaluation process exposed several issues, including incorrect intent routing, retrieval limitations, insufficient refusal guardrails, and LLM provider failures.

After implementing targeted fixes, the evaluation results improved substantially.

| Evaluation Metric | Before | After |
|---|---:|---:|
| Completed factual tests | 76/84 | 84/84 |
| Average keyword recall | ~35%* | **88.3%** |
| Facts passing recall ≥ 0.50 | Incomplete | **81/84 (96.4%)** |
| Unanswerable tests completed | 0/17 | **17/17** |
| Correct refusal rate | Not evaluated | **94.1%** |
| HTTP 500 crashes | 1+ | **0** |
| Average fact response latency | 15–27s | **2–4s** |

<sub>*Before-fix recall was calculated from a partial run because the evaluation suite crashed. Therefore, the comparison is indicative rather than a controlled benchmark.</sub>

### Key Evaluation Results

<details>
<summary><b>1. Factual Retrieval Performance</b></summary>

- Achieved **88.3% average keyword recall** across 84 factual prompts.
- 81 out of 84 facts achieved at least 0.50 keyword recall.
- 59 out of 62 narrative, office, policy, and terms questions achieved at least 0.70 recall.
- 28 out of 30 property catalogue questions achieved at least 0.83 recall.

Examples of improvements:

| Property | Before | After |
|---|---:|---:|
| NW-101 | 0.12 | 0.88 |
| NW-104 | 0.43 | 0.86 |
| NW-106 | 0.17 | 1.00 |
| NW-121 | 0.43 | 1.00 |
| NW-128 | 0.43 | 0.86 |
| NW-130 | 0.14 | 0.86 |

</details>

<details>
<summary><b>2. Hallucination Resistance & Refusal Evaluation</b></summary>

The system was tested against 17 questions involving information unavailable in its knowledge base.

Examples included:

- Exact stamp duty percentages.
- Bank interest rates.
- Society maintenance charges.
- Legal and tax advice.
- Unavailable property locations.
- Rental yield guarantees.
- Missing project RERA numbers.

Results:

- 16 out of 17 questions were correctly refused or clarified.
- Refusal rate: **94.1%**.
- One response was scored as a refusal failure by the phrase-based evaluator, although the response provided a grounded clarification that the answer depended on housing society bylaws and owner preference.

This evaluation helped strengthen the system's ability to distinguish between available knowledge and missing information.

</details>

<details>
<summary><b>3. Latency Improvements</b></summary>

| Query Category | Before | After |
|---|---:|---:|
| Narrative facts | 10–13s | 1–3.5s |
| Property facts | 20–27s | 1.7–3.9s |

Average fact response latency improved from approximately 15–27 seconds to 2–4 seconds under healthy Groq primary-model conditions.

This represents approximately **6x faster response times**.

Occasional 10–20 second responses can still occur when the system cascades through fallback models.

</details>

### Engineering Fixes Implemented

The evaluation process helped identify and resolve the following issues:

| Problem | Engineering Solution |
|---|---|
| Incorrect intent classification | Improved intent routing to distinguish informational questions from lead actions |
| RAG retrieval limitations | Increased retrieval top-k from 3 to 5 |
| Missing exact property information | Added property-code regex matching and exact-code boosting |
| Context truncation | Increased per-chunk context limit from 1,200 to 1,800 characters |
| Hallucinated numerical answers | Strengthened grounding instructions and missing-information refusal guardrails |
| LLM API quota exhaustion | Implemented multi-model fallback architecture |
| LLM extraction failures | Added exception handling and deterministic extraction fallbacks |
| Duplicate appointment risk | Added double-booking protection |
| Evaluation runner crashes | Added resilient HTTP error handling and normalized keyword recall |

### Multi-Model LLM Fallback Architecture

To improve availability and handle provider rate limits, the LLM service uses a cascading fallback architecture.

**Groq Primary and Fallback Models:**

1. `openai/gpt-oss-120b`
2. `openai/gpt-oss-20b`
3. `qwen/qwen3.8-27b`

**Google Gemini Fallback:**

- `gemini-3.5-flash-lite`

Implemented using LangChain's `.with_fallbacks()` mechanism with exception handling.

This architecture helps the application continue operating when an individual model encounters rate limits or provider failures.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    UI["Luxury Website + AI Chat Widget"] --> API["FastAPI Backend"]

    API --> ROUTER{"Intent / Workflow Router"}

    ROUTER -->|"FAQ / Property Query"| RAG["RAG Pipeline"]
    ROUTER -->|"Lead / Booking Intent"| AGENT["LangGraph Lead Agent"]

    RAG --> RET["Hybrid Retriever"]
    RET --> WV[("Weaviate Vector Database")]
    RET --> LLM["Multi-Model LLM Service"]

    AGENT --> LLM
    AGENT --> SQLITE[("SQLite Database")]

    SQLITE --> CAL["Google Calendar API"]
    SQLITE --> SHEETS["Google Sheets API"]

    SHEETS --> GMAIL["Gmail SMTP Notifications"]

    LLM --> RESPONSE["AI Response"]
    RESPONSE --> UI
```

---

## ⚡ Runtime Workflows

### 1. RAG Question Answering

Example: *"What are the brokerage and service fees?"*

| Step | Operation | Component |
|---|---|---|
| 1. Receive | FastAPI receives the message, session ID, and conversation history | `app/api/chat.py` |
| 2. Route | Identifies informational queries and routes them to RAG | `app/api/chat.py` |
| 3. Retrieve | Performs hybrid BM25 + vector retrieval | `app/rag/retriever.py` |
| 4. Generate | Generates a grounded response using LangChain LCEL | `app/rag/chain.py` |
| 5. Respond | Returns a natural-language answer and source metadata | `app/api/chat.py` |

**Retrieval improvements:**
- Hybrid BM25 and vector search.
- Configurable retrieval parameters.
- Exact property-code matching and boosting.
- Expanded context window.
- Explicit instructions to avoid unsupported claims.

### 2. Autonomous Lead Qualification (LangGraph)

Example: *"I want to buy a 3 BHK flat in Pune under 1.5 Cr."*

| Step | Operation | Component |
|---|---|---|
| 1. Detect Intent | Routes the request to the lead workflow | `app/agents/graph.py` |
| 2. Collect Details | Extracts customer requirements from conversation history | `app/agents/nodes.py` |
| 3. Validate | Validates fields and formats using Pydantic | `app/schemas/lead.py` |
| 4. Qualify | Classifies leads as hot, warm, or cold | `app/agents/nodes.py` |
| 5. Persist | Saves lead information in SQLite | `app/database/crud.py` |
| 6. Retrieve | Finds matching property listings and available calendar slots | `app/agents/tools.py` |

Lead information collected:

- Customer name
- Email and phone number
- Buying or renting intent
- Property type
- Preferred location
- Budget
- Expected timeline

### 3. Appointment Booking

Example: *"Yes, schedule NW-112 for 10 AM."*

1. **Availability Check:** Google Calendar API checks available time slots.
2. **Slot Selection:** Customer selects a preferred appointment.
3. **Revalidation:** Backend checks availability again before booking.
4. **Event Creation:** Google Calendar API creates the actual event.
5. **Persistence:** Appointment and event ID are saved in SQLite.
6. **CRM Synchronization:** Lead information is updated in Google Sheets.
7. **Notification:** Sales team receives an email through Gmail SMTP.
8. **Confirmation:** Customer receives a booking confirmation.

---

## 🛠️ Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | HTML5, CSS3, JavaScript | Luxury website and AI chat interface |
| Backend | FastAPI, Uvicorn | REST APIs and application logic |
| AI Orchestration | LangGraph | Stateful multi-turn lead qualification |
| LLM Framework | LangChain LCEL | RAG chains and model orchestration |
| Vector Database | Weaviate 1.32.2 | Semantic and hybrid retrieval |
| Embeddings | Gemini Embedding 001 | Document vectorization |
| LLM Providers | Groq + Google Gemini | Response generation and fallback |
| Primary Models | GPT-OSS 120B, GPT-OSS 20B, Qwen | Primary and fallback inference |
| Application Database | SQLite + SQLAlchemy | Lead and appointment persistence |
| Validation | Pydantic | Structured data validation |
| Calendar Integration | Google Calendar API | Availability and appointment booking |
| CRM Integration | Google Sheets API | Lead synchronization |
| Notifications | Gmail SMTP | Sales notifications |
| Containerization | Docker + Docker Compose | Application and database orchestration |
| Cloud Deployment | AWS EC2 | Production hosting |

### Vector Database Configuration

- Database: Weaviate 1.32.2
- Collection: `MyDocs`
- Documents: 9 Markdown files
- Total chunks: 41
- Embedding model: `models/gemini-embedding-001`
- Embedding dimensions: 3072
- Retrieval strategy: Hybrid BM25 + Vector Search
- Hybrid search alpha: 0.5

---

## 📂 Project Structure

```text
Nestwell-Realty/
│
├── app/
│   ├── main.py
│   ├── config.py
│   │
│   ├── api/
│   │   ├── chat.py
│   │   ├── leads.py
│   │   └── appointments.py
│   │
│   ├── agents/
│   │   ├── state.py
│   │   ├── nodes.py
│   │   ├── graph.py
│   │   └── tools.py
│   │
│   ├── rag/
│   │   ├── loader.py
│   │   ├── chunking.py
│   │   ├── embeddings.py
│   │   ├── ingestion.py
│   │   ├── retriever.py
│   │   └── chain.py
│   │
│   ├── services/
│   │   ├── llm_service.py
│   │   ├── booking_service.py
│   │   ├── crm_service.py
│   │   └── notification_service.py
│   │
│   ├── database/
│   │   ├── connection.py
│   │   ├── models.py
│   │   └── crud.py
│   │
│   └── schemas/
│       └── lead.py
│
├── credentials/
│   └── service-account.json
│
├── dataset/
│
├── eval-sets/
│   ├── facts.json
│   └── gaps.json
│
├── tests/
│   └── eval_runner.py
│
├── frontend/
│   └── static/
│       └── index.html
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

---

## 🚀 Quick Start

### 1. Clone Repository

```bash
git clone https://github.com/kirtivish974/Nestwell-Realty.git

cd Nestwell-Realty
```

### 2. Configure Environment Variables

```bash
cp .env.example .env
```

Configure your `.env` file:

```env
# Weaviate
WEAVIATE_URL=http://localhost:8080
WEAVIATE_COLLECTION=MyDocs

# LLM Providers
GROQ_API_KEY=your_groq_api_key
GOOGLE_API_KEY=your_google_api_key

# Google Service Account
GOOGLE_SERVICE_ACCOUNT_FILE=credentials/service-account.json
GOOGLE_CALENDAR_ID=your_calendar_id
GOOGLE_SHEETS_ID=your_spreadsheet_id
GOOGLE_SHEETS_TAB=Leads

# Gmail Notifications
GMAIL_SENDER=your_email@gmail.com
SALES_NOTIFICATION_EMAIL=sales_email@gmail.com
GMAIL_APP_PASSWORD=your_gmail_app_password
```

Never commit API keys, service account credentials, or `.env` files to GitHub.

### 3. Run Locally

Start Weaviate:

```bash
docker compose up -d weaviate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Ingest the knowledge base:

```bash
python -m app.rag.ingestion
```

Start FastAPI:

```bash
python -m uvicorn app.main:app --reload
```

Access the application:

- Website: http://127.0.0.1:8000/
- Swagger API Documentation: http://127.0.0.1:8000/docs

### 4. Run Using Docker Compose

```bash
docker compose up -d --build
```

Run document ingestion:

```bash
docker exec -it nestwell-api python -m app.rag.ingestion
```

---

## 🧪 Running the Evaluation Suite

The project includes a custom evaluation harness to test factual retrieval and the handling of unanswerable questions.

### Evaluation Dataset

```text
eval-sets/
├── facts.json
└── gaps.json
```

- `facts.json`: 84 ground-truth factual questions.
- `gaps.json`: 17 questions designed to test missing-information handling.

### Run Evaluation

Start the application and ensure the evaluation configuration points to the running API.

Then execute:

```bash
python tests/eval_runner.py
```

The evaluation framework measures:

- Factual keyword recall.
- Passing rate against the recall threshold.
- Refusal rate for unanswerable questions.
- Response latency.
- HTTP failures and application reliability.

**Note:** The reported 88.3% recall is based on the project's custom keyword-matching evaluator. It is not a RAGAS score or a semantic faithfulness score.

---

## ☁️ AWS EC2 Deployment

The application is deployed on AWS EC2 using Docker Compose.

Deployment architecture:

```text
AWS EC2 Instance
│
└── Docker Compose
    │
    ├── FastAPI Application
    │   ├── REST APIs
    │   ├── RAG Pipeline
    │   ├── LangGraph Agent
    │   └── Frontend
    │
    └── Weaviate
        └── Vector Database
```

Basic deployment commands:

```bash
# Install Docker and Git
sudo dnf install -y docker git docker-compose-plugin

# Enable Docker
sudo systemctl enable --now docker

# Clone repository
git clone https://github.com/kirtivish974/Nestwell-Realty.git

cd Nestwell-Realty

# Configure environment variables
cp .env.example .env

# Build and start services
docker compose up -d --build

# Ingest documents
docker exec -it nestwell-api python -m app.rag.ingestion
```

Configure your EC2 security group to allow the required inbound traffic.

---

## 🧠 Key Engineering Decisions

1. **Grounded Generation:** The RAG pipeline uses retrieved knowledge rather than relying exclusively on the LLM's parametric knowledge.
2. **Hybrid Retrieval:** Combines BM25 keyword matching and semantic vector search to improve information retrieval.
3. **Exact Entity Matching:** Property-code boosting improves retrieval for structured catalogue queries.
4. **Stateful Agent Workflows:** LangGraph manages multi-turn lead qualification and booking workflows.
5. **Multi-Model Resilience:** Cascading LLM fallbacks reduce dependence on a single provider or model.
6. **Structured Validation:** Pydantic validates customer and lead information.
7. **Booking Integrity:** Appointment confirmation depends on successful Google Calendar event creation.
8. **Persistent Application State:** SQLite stores lead and appointment records, while Google Sheets serves as the external CRM.
9. **Graceful Error Handling:** Exceptions in model extraction, routing, and external integrations are handled to reduce application failures.
10. **Evaluation-Driven Development:** A 101-prompt evaluation suite was used to identify weaknesses and measure improvements.

---

## 🎯 What This Project Demonstrates

- Building an end-to-end RAG application.
- Hybrid search and vector database integration.
- Multi-turn AI agent development using LangGraph.
- LLM orchestration and cascading fallback mechanisms.
- Custom RAG evaluation and reliability testing.
- Prompt engineering and hallucination mitigation.
- FastAPI backend development.
- External API integration and workflow automation.
- Docker-based application deployment on AWS EC2.
- Debugging production-style failures using measurable evaluation results.

---

<div align="center">

### Built with Python, FastAPI, LangGraph, LangChain, Weaviate & Google APIs

**Nestwell Realty — LeadFlow AI**

*From AI-powered conversations to automated customer acquisition.*

© 2026

</div>
