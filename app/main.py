"""SI - Soluções Imobiliárias · Microsserviço de IA (FastAPI)."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .llm import generate_reply
from .models import ChatRequest, ChatResponse

app = FastAPI(
    title="SI ChatBot Service",
    description="Microsserviço de IA do CRM imobiliário (FastAPI + Groq).",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    """Healthcheck — usado pelo docker-compose."""
    return {
        "status": "ok",
        "service": "si-ai-service",
        "llm": "groq" if settings.has_groq else "fallback",
        "model": settings.GROQ_MODEL if settings.has_groq else None,
    }


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    """Recebe a mensagem + contexto do CRM e devolve a resposta do assistente."""
    reply, model = generate_reply(req)
    return ChatResponse(reply=reply, model=model)
