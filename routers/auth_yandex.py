from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi_sso.sso.yandex import YandexSSO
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

# Создаем экземпляр SSO Yandex
sso = YandexSSO(
    client_id=settings.yandex_client_id,
    client_secret=settings.yandex_client_secret,
    redirect_uri=settings.yandex_redirect_uri,
    allow_insecure_http=True,  # Только для разработки (HTTP), в продакшне должно быть False
)


@router.get("/login")
async def yandex_login():
    """Инициирует процесс входа через Yandex."""
    async with sso:
        return await sso.get_login_redirect()


@router.get("/callback")
async def yandex_callback(
        request: Request,
        db: Annotated[AsyncSession, Depends(get_db)]
):
    """Обрабатывает callback от Yandex и возвращает токен."""
    async with sso:
        yandex_user = await sso.verify_and_process(request)

    user = await get_or_create_user_from_sso(db, yandex_user)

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
        # TODO придумать механизм передачи токена активации пользователю (email)
        return {
            'activation_token': token
        }