# app/services/llm_service.py
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.runnables import Runnable

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")

# Active Groq models (each has its own 100 RPD bucket)
GROQ_MODELS = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
]

# Active Gemini fallback models (2.5-flash is retired for new users)
GEMINI_FALLBACKS = [
    "gemini-3.5-flash-lite",
]


def get_llm(temperature: float = 0.2) -> Runnable:
    """Primary: Groq OSS models. Fallback: Gemini 3.5 Flash Lite."""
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

    if not llms:
        raise RuntimeError("No LLM API keys configured (GROQ_API_KEY / GOOGLE_API_KEY).")

    primary = llms[0]
    if len(llms) > 1:
        # Catch ANY exception (including Groq RateLimitError / APIStatusError)
        primary = primary.with_fallbacks(
            llms[1:],
            exceptions_to_handle=(Exception,),
        )

    return primary