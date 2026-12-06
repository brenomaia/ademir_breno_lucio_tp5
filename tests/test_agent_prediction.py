"""Consulta pela ferramenta do SDK contra a API com banco temporário."""

import asyncio
import json
import sys
from pathlib import Path

import pytest
from agents.tool_context import ToolContext
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent import customer_support_agent as support


@pytest.fixture
def agent_api(client, monkeypatch):
    monkeypatch.setattr(support, "_cached_token", None)
    monkeypatch.setattr(support.httpx, "post", client.post)
    monkeypatch.setattr(support.httpx, "get", client.get)


def invoke(prediction_id):
    arguments = json.dumps({"query": {"prediction_id": prediction_id}})
    return asyncio.run(
        support.get_prediction.on_invoke_tool(
            ToolContext(
                context=None, tool_name="get_prediction",
                tool_call_id="test", tool_arguments=arguments,
            ),
            arguments,
        )
    )


def test_get_prediction_with_expired_token(agent_api, monkeypatch):
    monkeypatch.setattr(support, "_cached_token", "expired-token")
    result = json.loads(invoke(1))
    assert result["id"] == 1
    assert {"text", "intent", "created_at"} <= result.keys()
    assert support._cached_token != "expired-token"
    assert support.get_prediction in support.support_agent.tools


@pytest.mark.parametrize("prediction_id", [3, 99999])
def test_get_prediction_not_found_or_owned_by_another_user(agent_api, prediction_id):
    assert invoke(prediction_id) == (
        "Predição não encontrada ou indisponível para o usuário autenticado."
    )


@pytest.mark.parametrize("prediction_id", [0, -1, "1", True, 1.5])
def test_prediction_input_rejects_invalid_ids(prediction_id):
    with pytest.raises(ValidationError):
        support.GetPredictionInput(prediction_id=prediction_id)


def test_prediction_input_rejects_extra_fields():
    with pytest.raises(ValidationError):
        support.GetPredictionInput(prediction_id=1, owner_id=2)


def test_cli_prediction_without_openai_key(agent_api, monkeypatch, capsys):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(sys, "argv", ["customer_support_agent.py", "--prediction-id", "1"])
    support.main()
    assert json.loads(capsys.readouterr().out)["id"] == 1


def test_cli_invalid_prediction_id(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["customer_support_agent.py", "--prediction-id", "0"])
    with pytest.raises(SystemExit) as exc:
        support.main()
    assert exc.value.code == 2
    assert "prediction_id" in capsys.readouterr().err


def test_cli_message_runs_agent(monkeypatch, capsys):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    run = AsyncMock(return_value=SimpleNamespace(final_output="Resposta do agente"))
    monkeypatch.setattr(support.Runner, "run", run)
    monkeypatch.setattr(sys, "argv", ["customer_support_agent.py", "Consulte a predição de ID 1"])
    support.main()
    run.assert_awaited_once_with(support.support_agent, "Consulte a predição de ID 1")
    assert capsys.readouterr().out.strip() == "Resposta do agente"
