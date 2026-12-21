# app/main.py
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.api.chat import router as chat_router
from app.api.leads import router as leads_router
from app.api.appointments import router as appointments_router
from app.rag.embeddings import get_client
from app.database import init_db

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "frontend" / "static"

app = FastAPI(title="LeadFlow AI — Nestwell Realty")


@app.on_event("startup")
def startup():
    init_db()
    try:
        get_client()
        print("Weaviate client ready.")
    except Exception as e:
        print(f"Weaviate warm-up failed: {e}")


@app.get("/")
def root():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.include_router(chat_router, prefix="/api")
app.include_router(leads_router, prefix="/api")
app.include_router(appointments_router, prefix="/api")