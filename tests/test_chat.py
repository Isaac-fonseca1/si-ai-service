"""Testes do microsserviço de IA (modo fallback, sem chave Groq)."""
from fastapi.testclient import TestClient

from app.main import app
from app.llm import generate_reply, _format_context
from app.models import ChatRequest, CrmContext, Stats, StatusCount, LeadContext

client = TestClient(app)


def _context() -> CrmContext:
    return CrmContext(
        stats=Stats(
            total=9,
            won=1,
            conversionRate=11,
            byStatus=[StatusCount(status="NEGOTIATION", count=1)],
        ),
        leads=[
            LeadContext(name="Gabriela", status="Negociação", budget=1250000),
            LeadContext(name="Ana", status="Novo", budget=900000),
        ],
    )


def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["llm"] == "fallback"  # sem GROQ_API_KEY nos testes


def test_chat_endpoint_returns_reply():
    res = client.post(
        "/chat",
        json={"message": "quantos leads eu tenho?", "history": [], "context": {}},
    )
    assert res.status_code == 200
    body = res.json()
    assert "reply" in body and body["model"] == "fallback"


def test_fallback_counts_leads_from_context():
    req = ChatRequest(message="quantos leads eu tenho?", context=_context())
    reply, model = generate_reply(req)
    assert model == "fallback"
    assert "9" in reply  # usa o total real do contexto


def test_fallback_prioritizes_negotiation():
    req = ChatRequest(message="quais estão em negociação?", context=_context())
    reply, _ = generate_reply(req)
    assert "Gabriela" in reply


def test_format_context_includes_funnel_numbers():
    text = _format_context(_context())
    assert "9 leads" in text
    assert "Gabriela" in text
