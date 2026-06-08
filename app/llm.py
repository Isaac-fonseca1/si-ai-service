"""
Núcleo do ChatBot.

Estratégia:
- Com GROQ_API_KEY definido → usa o LLM da Groq (Llama 3) fundamentado no
  contexto do CRM (RAG simples: o backend injeta os dados, aqui viram prompt).
- Sem chave → cai em um respondedor heurístico que ainda consulta o contexto,
  garantindo que a demo funcione end-to-end sem credenciais.
"""
from __future__ import annotations

from .config import settings
from .models import ChatRequest, CrmContext

SYSTEM_PROMPT = """Você é o assistente virtual da SI - Soluções Imobiliárias, \
integrado ao CRM de um corretor. Seu papel é ajudar a gerenciar leads (clientes) \
e imóveis.

Regras:
- Responda SEMPRE em português brasileiro, de forma objetiva e cordial.
- Use exclusivamente os dados do CONTEXTO abaixo para falar de leads, números do \
funil e imóveis. Não invente nomes, valores ou quantidades.
- Quando perguntarem sobre métricas (quantos leads, taxa de conversão, etc.), \
baseie-se nas estatísticas fornecidas.
- Quando fizer sentido, sugira o próximo passo comercial (ex.: priorizar um lead \
em negociação, retomar contato).
- Se a informação não estiver no contexto, diga que não tem esse dado no momento.
"""


def _format_context(ctx: CrmContext) -> str:
    """Serializa o snapshot do CRM em texto para o prompt."""
    s = ctx.stats
    lines: list[str] = []
    lines.append(f"Corretor: {ctx.user.name}")
    lines.append(
        f"Funil: {s.total} leads no total | {s.won} ganhos | "
        f"conversão {s.conversionRate}%"
    )
    if s.byStatus:
        por_status = ", ".join(
            f"{b.status}={b.count}" for b in s.byStatus if b.count
        )
        lines.append(f"Por estágio: {por_status or 'sem leads'}")

    if ctx.leads:
        lines.append("\nLeads:")
        for l in ctx.leads:
            budget = f"R${l.budget:,.0f}" if l.budget else "sem orçamento"
            prop = f" — interesse: {l.property}" if l.property else ""
            lines.append(f"- {l.name} [{l.status}] ({budget}){prop}")

    if ctx.properties:
        lines.append("\nImóveis disponíveis:")
        for p in ctx.properties:
            quartos = f"{p.bedrooms}q " if p.bedrooms else ""
            lines.append(
                f"- {p.title} | {p.type}/{p.purpose} | {quartos}"
                f"R${p.price:,.0f} | {p.neighborhood or ''}, {p.city}"
            )

    return "\n".join(lines)


def _build_messages(req: ChatRequest) -> list[dict]:
    context_text = _format_context(req.context)
    messages: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "system", "content": f"CONTEXTO ATUAL DO CRM:\n{context_text}"},
    ]
    for m in req.history[-10:]:
        messages.append({"role": m.role, "content": m.content})
    messages.append({"role": "user", "content": req.message})
    return messages


def _groq_reply(req: ChatRequest) -> str:
    from groq import Groq

    client = Groq(api_key=settings.GROQ_API_KEY)
    completion = client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=_build_messages(req),
        temperature=0.4,
        max_tokens=600,
    )
    return completion.choices[0].message.content or ""


def _fallback_reply(req: ChatRequest) -> str:
    """Respondedor heurístico (sem LLM) que ainda usa o contexto real."""
    msg = req.message.lower()
    ctx = req.context
    s = ctx.stats

    if any(w in msg for w in ["quantos", "total", "número", "numero"]):
        return (
            f"Você tem {s.total} leads no funil, sendo {s.won} já ganhos "
            f"(taxa de conversão de {s.conversionRate}%)."
        )

    if any(w in msg for w in ["negocia", "fechar", "prioridade", "priorizar"]):
        em_neg = [l for l in ctx.leads if "negocia" in (l.status or "").lower()]
        if em_neg:
            nomes = ", ".join(l.name for l in em_neg)
            return f"Leads em negociação para priorizar: {nomes}."
        return "Nenhum lead em negociação no momento."

    if any(w in msg for w in ["imóv", "imov", "apartamento", "casa", "terreno"]):
        if ctx.properties:
            top = ctx.properties[:3]
            itens = "; ".join(
                f"{p.title} (R${p.price:,.0f})" for p in top
            )
            return f"Alguns imóveis disponíveis: {itens}."
        return "Não há imóveis cadastrados no momento."

    if any(w in msg for w in ["oi", "olá", "ola", "bom dia", "boa tarde"]):
        return (
            f"Olá, {ctx.user.name}! Sou o assistente da SI. Posso te ajudar a "
            f"acompanhar seus {s.total} leads e os imóveis do portfólio. "
            "O que você precisa?"
        )

    return (
        "Posso ajudar com seus leads e imóveis. Experimente perguntar "
        "'quantos leads eu tenho?', 'quais estão em negociação?' ou "
        "'mostre imóveis disponíveis'. "
        "(Defina GROQ_API_KEY para respostas com IA generativa.)"
    )


def generate_reply(req: ChatRequest) -> tuple[str, str]:
    """Retorna (resposta, modelo)."""
    if settings.has_groq:
        try:
            return _groq_reply(req), settings.GROQ_MODEL
        except Exception as exc:  # falha de rede/cota → degrada para heurística
            return (
                _fallback_reply(req) + f"\n\n_(IA indisponível: {exc})_",
                "fallback",
            )
    return _fallback_reply(req), "fallback"
