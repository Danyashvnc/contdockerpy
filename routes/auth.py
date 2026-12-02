import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordRequestForm
from kombu.exceptions import OperationalError
from redis.exceptions import RedisError
from sqlalchemy import select

from database import DbSession, insert_unique
from limiter import limiter
from models import User
from schemas import UserRegister
from security import create_token, hash_password, verify_password
from tasks import prepare_welcome

router = APIRouter(prefix="/auth")
logger = logging.getLogger(__name__)

@router.post("/register")
def register(data: UserRegister, session: DbSession):
    user = User(
        name=data.name,
        email=data.email.lower(),
        hashed_password=hash_password(data.password)
    )

    insert_unique(session, user, "Email уже занят")
    try:
        task_id = prepare_welcome.delay(user.id).id
    except (OperationalError, RedisError, OSError):
        logger.exception("Не удалось поставить приветственное письмо в очередь")
        task_id = None
    return {"id": user.id, "email": user.email, "task_id": task_id}

@router.post("/login")
@limiter.limit("5/minute")
def login(request: Request, session: DbSession, form_data: OAuth2PasswordRequestForm = Depends()):
    email = form_data.username.strip().lower()
    user = session.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Неверный email или пароль")

    return {"access_token": create_token(user.id), "token_type": "bearer"}
