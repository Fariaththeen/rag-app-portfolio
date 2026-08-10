from langchain_groq import ChatGroq
from .config import get_settings

def get_llm(temperature: float = 0.2):
    settings = get_settings()
    return ChatGroq(
        groq_api_key=settings.groq_api_key,
        model_name=settings.primary_model,
        temperature=temperature,
        max_tokens=1024,
    )

def get_fallback_llm(temperature: float = 0.2):
    settings = get_settings()
    return ChatGroq(
        groq_api_key=settings.groq_api_key,
        model_name=settings.fallback_model,
        temperature=temperature,
        max_tokens=1024,
    )