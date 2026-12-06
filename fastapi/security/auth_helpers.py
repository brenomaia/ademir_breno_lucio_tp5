from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from passlib.context import CryptContext
from sqlmodel import Session, select

from database import get_session
from models.user import User

# auth context
SECRET_KEY = "LOCAL_TEST_KEY_IN_PROD_USE_ENV_VAR"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRATION_IN_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")

credentials_exception = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Invalid credentials",
    headers={"WWW-Authenticate": "Bearer"},
)


def generate_token(username: str, password: str, session: Session) -> str:
    db_user = session.exec(select(User).where(User.username == username)).first()

    if not db_user or not pwd_context.verify(password, db_user.hashed_password):
        raise credentials_exception

    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRATION_IN_MINUTES)
    return jwt.encode({"sub": username, "exp": expire}, SECRET_KEY, ALGORITHM)


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    session: Annotated[Session, Depends(get_session)],
) -> User:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        raise credentials_exception

    username = payload.get("sub")
    db_user = session.exec(select(User).where(User.username == username)).first()
    if db_user is None:
        raise credentials_exception

    return db_user
