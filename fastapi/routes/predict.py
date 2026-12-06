from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from database import get_session
from models.prediction import Prediction, PredictionResponse, PredictRequest
from models.user import User
from security.auth_helpers import get_current_user

predict_router = APIRouter()

# o modelo de ML entra no TP3, por enquanto a intencao e fixa
MOCK_INTENT = "Technical issue"


@predict_router.post(
    "/predict",
    response_model=PredictionResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["predicoes"],
    summary="Classifica a intencao de uma mensagem",
    description=(
        "Exige token. Recebe `text` (1 a 2000 caracteres) e grava a predicao no nome do "
        "usuario logado. Campos extras no corpo sao rejeitados."
    ),
    responses={
        401: {"description": "Token ausente, invalido ou expirado"},
        422: {"description": "Corpo invalido (texto vazio, muito longo ou campo extra)"},
    },
)
async def predict(
    body: PredictRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
):
    prediction = Prediction(
        owner_id=current_user.id,
        text=body.text,
        intent=MOCK_INTENT,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    session.add(prediction)
    session.commit()
    session.refresh(prediction)
    return prediction


@predict_router.get(
    "/predictions",
    response_model=list[PredictionResponse],
    tags=["predicoes"],
    summary="Lista as predicoes do usuario logado",
    description="Exige token. Devolve so as predicoes do proprio usuario.",
    responses={401: {"description": "Token ausente, invalido ou expirado"}},
)
async def list_predictions(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
):
    return session.exec(select(Prediction).where(Prediction.owner_id == current_user.id)).all()


@predict_router.get(
    "/predictions/{prediction_id}",
    response_model=PredictionResponse,
    tags=["predicoes"],
    summary="Busca uma predicao pelo id",
    description=(
        "Exige token. Devolve 404 se a predicao nao existir ou for de outro usuario "
        "(protecao contra BOLA)."
    ),
    responses={
        401: {"description": "Token ausente, invalido ou expirado"},
        404: {"description": "Predicao inexistente ou de outro usuario"},
    },
)
async def get_prediction(
    prediction_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
):
    prediction = session.get(Prediction, prediction_id)

    # BOLA: so retorna se a prediction for do usuario
    if prediction is None or prediction.owner_id != current_user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Prediction not found")

    return prediction
