"""
Agente de atendimento ao cliente construído com o OpenAI Agents SDK.

Fluxo:
    1. O usuário envia uma mensagem (ticket de suporte).
    2. O Agent decide chamar a ferramenta `classify_ticket_intent`, que autentica
       na API FastAPI do projeto (POST /auth/token) e chama POST /classify com o
       texto do usuário, usando o token JWT retornado.
    3. O Agent usa a intenção e a probabilidade devolvidas para responder ao
       cliente de forma útil, no tom de um atendimento de suporte.

Pré-requisitos para rodar:
    - A API FastAPI do repositório rodando localmente (por padrão em
      http://127.0.0.1:8000). Na pasta `fastapi/`:
          python sqlite_database.py
          python sqlite_populate.py
          uvicorn main:app --port 8000 --reload
    - Variável de ambiente OPENAI_API_KEY configurada (o Agents SDK chama a API
      da OpenAI para o raciocínio do agente).

Execução:
    
    python customer_support_agent.py
"""

from __future__ import annotations

import argparse
import asyncio
import os
from pathlib import Path

import httpx
from agents import Agent, ModelSettings, Runner, function_tool
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, ValidationError

# --- Configuração da API FastAPI (TP3/TP4) ---------------------------------

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

API_BASE_URL = os.environ.get("CLASSIFY_API_BASE_URL", "http://127.0.0.1:8000")
API_USERNAME = os.environ.get("CLASSIFY_API_USERNAME", "admin")
API_PASSWORD = os.environ.get("CLASSIFY_API_PASSWORD", "admin")

_cached_token: str | None = None


class GetPredictionInput(BaseModel):
    """Identifica uma predição já registrada na API."""

    model_config = ConfigDict(extra="forbid")

    prediction_id: int = Field(strict=True, gt=0, description="ID da predição a consultar")


def _login() -> str:
    """Autentica em POST /auth/token e devolve um JWT novo."""
    response = httpx.post(
        f"{API_BASE_URL}/auth/token",
        data={"username": API_USERNAME, "password": API_PASSWORD},
        timeout=10.0,
    )
    response.raise_for_status()
    return response.json()["access_token"]


def _get_token(force_refresh: bool = False) -> str:
    global _cached_token
    if _cached_token is None or force_refresh:
        _cached_token = _login()
    return _cached_token


@function_tool
def classify_ticket_intent(text: str) -> str:
    """Classifica a intenção de uma mensagem de suporte ao cliente.

    Chama o endpoint POST /classify da API do projeto (protegido por JWT) e
    devolve a intenção prevista e a probabilidade estimada pelo modelo
    (TF-IDF + regressão logística).

    Args:
        text: o texto da mensagem/ticket enviado pelo cliente.
    """
    token = _get_token()
    resp = httpx.post(
        f"{API_BASE_URL}/classify",
        headers={"Authorization": f"Bearer {token}"},
        json={"text": text},
        timeout=10.0,
    )
    # token pode ter expirado entre uma chamada e outra: tenta logar de novo uma vez
    if resp.status_code == 401:
        token = _get_token(force_refresh=True)
        resp = httpx.post(
            f"{API_BASE_URL}/classify",
            headers={"Authorization": f"Bearer {token}"},
            json={"text": text},
            timeout=10.0,
        )
    resp.raise_for_status()
    data = resp.json()
    return f"intent={data['intent']}; probability={data['probability']:.4f}"


def _fetch_prediction(query: GetPredictionInput) -> str:
    """Consulta a API com a mesma lógica usada pela ferramenta e pela CLI."""
    token = _get_token()
    resp = httpx.get(
        f"{API_BASE_URL}/predictions/{query.prediction_id}",
        headers={"Authorization": f"Bearer {token}"},
        timeout=10.0,
    )
    if resp.status_code == 401:
        token = _get_token(force_refresh=True)
        resp = httpx.get(
            f"{API_BASE_URL}/predictions/{query.prediction_id}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10.0,
        )
    if resp.status_code == 404:
        return "Predição não encontrada ou indisponível para o usuário autenticado."
    resp.raise_for_status()
    return resp.text


@function_tool
def get_prediction(query: GetPredictionInput) -> str:
    """Busca uma predição existente pelo ID, usando o usuário configurado na API.

    Args:
        query: identificador da predição que o cliente deseja consultar.
    """
    return _fetch_prediction(query)


# --- Agent -------------------------------------------------------------

SYSTEM_PROMPT = """\
Você é um agente de atendimento ao cliente de uma plataforma de e-commerce.

Quando o cliente pedir para consultar uma predição já realizada, use \
`get_prediction` com o ID informado. Se ele não informar o ID, solicite-o. \
Responda com os dados retornados pela ferramenta, sem criar uma nova classificação.

Sempre que o cliente enviar uma mensagem relatando um problema, dúvida ou \
pedido relacionado a um ticket de suporte, use a ferramenta \
`classify_ticket_intent` para identificar a intenção por trás da mensagem \
antes de responder.

Depois de obter a intenção e a probabilidade:
- Se a probabilidade for razoavelmente alta, responda ao cliente de forma \
empática, confirmando que entendeu o tipo de solicitação (ex.: reembolso, \
problema técnico, cancelamento, rastreio de pedido) e explique o próximo \
passo que será tomado.
- Se a probabilidade for baixa ou o resultado parecer incerto, ainda assim \
responda com base na melhor hipótese disponível, mas peça mais detalhes ao \
cliente para confirmar o problema.
- Nunca invente uma intenção sem antes chamar a ferramenta.
- Seja objetivo, cordial e use no máximo 3 frases por resposta.
"""

support_agent = Agent(
    name="Customer Support Agent",
    instructions=SYSTEM_PROMPT,
    tools=[classify_ticket_intent, get_prediction],
    model_settings=ModelSettings(tool_choice="auto"),
    tool_use_behavior="stop_on_first_tool",
)


async def run_demo() -> None:
    """Demonstra uma conversa de pelo menos 3 turnos usando Runner.run."""

    turns = [
        "Meu notebook parou de ligar depois da última atualização, o que eu faço?",
        "Além disso, fui cobrado duas vezes pelo mesmo pedido. Pode verificar?",
        "Na verdade, prefiro só cancelar minha assinatura mesmo.",
    ]

    conversation_input: str | list = turns[0]
    for i, user_message in enumerate(turns, start=1):
        if i > 1:
            # encadeia o histórico da conversa anterior com a nova mensagem do usuário
            conversation_input = result.to_input_list() + [
                {"role": "user", "content": user_message}
            ]

        print(f"\n--- Turno {i} ---")
        print(f"Usuário: {user_message}")

        result = await Runner.run(support_agent, conversation_input)

        print(f"Agente: {result.final_output}")


def main() -> None:
    """Executa uma consulta direta, uma mensagem ao agente ou a demonstração."""
    parser = argparse.ArgumentParser(description="Agente de atendimento ao cliente")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("message", nargs="?", help="Mensagem enviada ao agente (requer OPENAI_API_KEY)")
    mode.add_argument(
        "--prediction-id", type=int, metavar="ID",
        help="Consulta uma predição na API local, sem chamar o modelo da OpenAI",
    )
    args = parser.parse_args()

    try:
        if args.prediction_id is not None:
            query = GetPredictionInput(prediction_id=args.prediction_id)
            print(_fetch_prediction(query))
        elif args.message is not None:
            result = asyncio.run(Runner.run(support_agent, args.message))
            print(result.final_output)
        else:
            asyncio.run(run_demo())
    except ValidationError as exc:
        parser.error(str(exc))
    except httpx.HTTPError as exc:
        parser.exit(1, f"Erro ao acessar a API local: {exc}\n")


if __name__ == "__main__":
    main()
