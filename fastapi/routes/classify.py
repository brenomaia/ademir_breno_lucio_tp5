from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from models.prediction import MAX_TEXT_LENGTH
from models.user import User
from security.auth_helpers import get_current_user
from services.classifier import classify_text

classify_router = APIRouter()


class ClassifyRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    text: str = Field(min_length=1, max_length=MAX_TEXT_LENGTH)


class ClassifyResponse(BaseModel):
    intent: str
    probability: float = Field(ge=0, le=1)


@classify_router.post(
    '/classify', response_model=ClassifyResponse, tags=['predicoes'],
    summary='Classifica texto com o modelo TP4',
    description=(
        'Exige JWT. Recebe text (1 a 2000 caracteres) e retorna a intenção e a '
        'probabilidade estimada pelo pipeline TF-IDF + regressão logística. '
        'Não grava a classificação no banco.'
    ),
    responses={401: {'description': 'Token ausente, inválido ou expirado'},
               422: {'description': 'Texto inválido ou campos extras'}},
)
def classify(
    body: ClassifyRequest,
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict:
    return classify_text(body.text)
