from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi_sso import GoogleSSO
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from starlette.requests import Request

from config import settings
from database import get_db
from models import OAuthAccount, User
from schemas import Token
from services.auth import create_access_token, get_or_create_user_from_sso, create_activation_token

router = APIRouter()

# Создаем экземпляр SSO Google
sso = GoogleSSO(
    client_id=settings.google_client_id,
    client_secret=settings.google_client_secret,
    redirect_uri=settings.google_redirect_uri,
    allow_insecure_http=True,  # Только для разработки (HTTP), в продакшне должно быть False
)


@router.get("/login")
async def google_login():
    """Инициирует процесс входа через Google."""
    async with sso:
        return await sso.get_login_redirect()


@router.get("/callback")
async def google_callback(
        request: Request,
        db: Annotated[AsyncSession, Depends(get_db)]
):
    """Обрабатывает callback от Google и возвращает токен доступа или активации"""
    async with sso:
        google_user = await sso.verify_and_process(request)

    user = await get_or_create_user_from_sso(db, google_user)

    # Проверяем активирован ли аккаунт
    if user.is_active:
        # создаем токен доступа с user_id
        access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
        access_token = create_access_token(
            data={'sub': str(user.id)},
            expires_delta=access_token_expires
        )
        return Token(access_token=access_token, token_type='bearer')
    else:
        # создаем токен для активации и отправляем пользователю
        token = await create_activation_token(user_id=user.id)
        #TODO придумать механизм передачи токена активации пользователю (email)
        return {
            'activation_token': token
        }
