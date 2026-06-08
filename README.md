# SI · Microsserviço de IA (ChatBot)

Microsserviço de IA da **SI - Soluções Imobiliárias**. Expõe um endpoint de chat
que responde dúvidas do corretor sobre seus **leads** e **imóveis**, fundamentado
no contexto enviado pelo backend.

Parte de um sistema de 3 serviços:

| Serviço | Repositório | Stack |
|---|---|---|
| Backend | `si-backend` | NestJS + Prisma + PostgreSQL |
| Frontend | `si-frontend` | Next.js |
| **IA (este)** | `si-ai-service` | FastAPI + Groq |

---

## 🧰 Tecnologias e versões

- **Python** 3.12
- **FastAPI** 0.118
- **Uvicorn** 0.37 (ASGI server)
- **Pydantic** 2
- **Groq** SDK (LLM Llama 3 — `llama-3.3-70b-versatile`)

## 📦 Requisitos

- Python 3.11+ (recomendado 3.12) **ou** Docker
- (Opcional) uma chave da Groq — https://console.groq.com/keys

> Sem `GROQ_API_KEY`, o serviço entra em **modo fallback**: responde com regras
> heurísticas usando o mesmo contexto. A aplicação continua 100% funcional para
> avaliação, sem precisar de credenciais.

---

## ▶️ Como executar localmente

### Opção A — Docker (recomendado)

```bash
docker build -t si-ai .
docker run -p 8000:8000 --env-file .env si-ai
```

### Opção B — Python + venv

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env             # defina GROQ_API_KEY (opcional)
uvicorn app.main:app --reload --port 8000
```

Serviço em **http://localhost:8000** · documentação interativa em
**http://localhost:8000/docs** (Swagger gerado pelo FastAPI).

---

## 🔐 Variáveis de ambiente

| Variável | Descrição | Padrão |
|---|---|---|
| `GROQ_API_KEY` | Chave da Groq. Vazio → modo fallback | _(vazio)_ |
| `GROQ_MODEL` | Modelo do LLM | `llama-3.3-70b-versatile` |
| `ALLOWED_ORIGINS` | Origens liberadas no CORS (separadas por vírgula) | `http://localhost:3000,http://localhost:3001` |
| `PORT` | Porta do serviço | `8000` |

---

## 🌐 Endpoints

### `GET /health`
Healthcheck. Indica se está usando `groq` ou `fallback`.

### `POST /chat`
Recebe a mensagem do usuário, o histórico e o **contexto do CRM**, e retorna a
resposta do assistente.

**Request**
```json
{
  "message": "Quantos leads estão em negociação?",
  "history": [{ "role": "user", "content": "olá" }],
  "context": {
    "user": { "name": "Corretor Demo" },
    "stats": { "total": 9, "won": 1, "conversionRate": 11, "byStatus": [] },
    "leads": [{ "name": "Gabriela", "status": "NEGOTIATION", "budget": 1250000 }],
    "properties": [{ "title": "Apto Batel", "type": "APARTMENT", "purpose": "SALE", "price": 890000, "city": "Curitiba" }]
  }
}
```

**Response**
```json
{ "reply": "Você tem 1 lead em negociação: Gabriela...", "model": "llama-3.3-70b-versatile" }
```

---

## 🔗 Integração entre os serviços

O serviço **não** acessa o banco diretamente. Quem o consome é o **backend**, que:

1. Recebe a mensagem do frontend (`POST /api/chat`);
2. Monta um snapshot do CRM do usuário (estatísticas, leads, imóveis);
3. Encaminha tudo para `POST /chat` deste serviço;
4. Este serviço transforma o contexto em prompt e chama o LLM (Groq), devolvendo
   a resposta.

```
Frontend ──► Backend ──(message + context)──► IA (FastAPI) ──► Groq/Llama 3
```

Esse desenho mantém as credenciais do LLM isoladas e o serviço de IA sem estado
(stateless), recebendo todo o contexto necessário a cada chamada.

---

## 🐳 Rodando os 3 serviços juntos

Veja o `docker-compose.yml` na orquestração (repositório `si-backend`): um único
`docker compose up --build` sobe banco + backend + IA + frontend.
