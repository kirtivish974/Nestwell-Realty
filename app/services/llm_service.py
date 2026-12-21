# app/services/llm_service.py
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.runnables import Runnable

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")

# Active Groq models from your key
GROQ_MODELS = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
]

GEMINI_FALLBACKS = [
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash",
]


def get_llm(temperature: float = 0.2) -> Runnable:
    """Primary: Groq ultra-fast OSS models. Fallback: Gemini."""
    llms = []

    if GROQ_API_KEY:
        for m in GROQ_MODELS:
            llms.append(
                ChatGroq(
                    model=m,
                    groq_api_key=GROQ_API_KEY,
                    temperature=temperature,
                    max_tokens=1024,
                )
            )

    if GOOGLE_API_KEY:
        for m in GEMINI_FALLBACKS:
            llms.append(
                ChatGoogleGenerativeAI(
                    model=m,
                    google_api_key=GOOGLE_API_KEY,
                    temperature=temperature,
                )
            )

    primary = llms[0]
    for fb in llms[1:]:
        primary = primary.with_fallbacks([fb])

    return primary