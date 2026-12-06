from typing import Optional

from pydantic import BaseModel, ConfigDict, Field as PydanticField
from sqlmodel import Field, SQLModel


MAX_TEXT_LENGTH = 2000


class Prediction(SQLModel, table=True):
    __tablename__ = "predictions"

    id: Optional[int] = Field(default=None, primary_key=True)
    owner_id: int = Field(foreign_key="users.id")
    text: str
    intent: str
    created_at: str


class PredictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # texto vazio nao tem o que classificar e texto sem limite permite
    # gravar payloads enormes no banco (abuso de recurso)
    text: str = PydanticField(min_length=1, max_length=MAX_TEXT_LENGTH)


class PredictionResponse(BaseModel):
    id: int
    text: str
    intent: str
    created_at: str
