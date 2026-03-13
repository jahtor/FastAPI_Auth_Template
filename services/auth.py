from datetime import timedelta, datetime, UTC
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from fastapi_sso import OpenID
from itsdangerous import URLSafeTimedSerializer, BadSignature
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from starlette import status

from models import User, OAuthAccount
from config import settings
from database import get_db

password_hash = PasswordHash.recommended()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl='auth/local/token')


def hash_password(password: str) -> str:
    """Хэширует пароль"""
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    """Проверяет хэшированный пароль"""
    return password_hash.verify(password, hashed_password)


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """Создает JWT токен"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(UTC) + expires_delta
    else:
        expire = datetime.now(UTC) + timedelta(
            minutes=settings.access_token_expire_minutes
        )
    to_encode.update({'exp': expire})
    encoded_jwt = jwt.encode(
        payload=to_encode,
        key=settings.secret_key.get_secret_value(),
        algorithm=settings.algorithm
    )
    return encoded_jwt


def verify_access_token(token: str) -> str | None:
    """Проверяет токен и возвращает user_id если верный"""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key.get_secret_value(),
            algorithms=settings.algorithm,
            options={'require': ['exp', 'sub']}
        )
    except jwt.InvalidTokenError:
        return None
    else:
        return payload.get('sub')


async def get_or_create_user_from_sso(
        db: AsyncSession,
        provider_user_data: OpenID
) -> User:
    """Получает или создает пользователя на основе данных sso"""
    provider = provider_user_data.provider
    email = provider_user_data.email
    provider_user_id = provider_user_data.id
    username = provider_user_data.display_name or email.split('@')[0]
    avatar_url = provider_user_data.picture

    # Проверяем, существует ли уже OAuth аккаунт с таким provider_user_id
    result = await db.execute(
        select(OAuthAccount)
        .options(selectinload(OAuthAccount.user))
        .where(OAuthAccount.provider == provider,
               OAuthAccount.provider_user_id == provider_user_id
               )
    )
    oauth_account = result.scalar_one_or_none()

    if oauth_account:
        return oauth_account.user

    # Ищем пользователя по email
    result = await db.execute(
        select(User)
        .where(User.email == email)
    )
    user = result.scalar_one_or_none()

    if user:
        # Привязываем Google аккаунт к существующему пользователю
        oauth_account = OAuthAccount(
            user_id=user.id,
            provider=provider,
            provider_user_id=provider_user_id,
            avatar_url=avatar_url
        )
    else:
        # Создаем нового пользователя
        user = User(
            username=username,
            email=email,
            hashed_password=""  # Пустой пароль для OAuth-пользователей
        )
        db.add(user)
        await db.flush()  # Чтобы получить id пользователя

        # Создаем OAuth аккаунт для нового пользователя
        oauth_account = OAuthAccount(
            user_id=user.id,
            provider=provider,
            provider_user_id=provider_user_id,
            avatar_url=avatar_url
        )
    db.add(oauth_account)
    await db.commit()
    await db.refresh(user)

    return user


async def create_activation_token(user_id: str):
    """Генерирует токен для активации аккаунта"""
    token_serializer = URLSafeTimedSerializer(settings.secret_key.get_secret_value())
    return token_serializer.dumps(user_id)


async def verify_activation_token(token: str):
    """Проверяет токен активации аккаунта"""
    token_serializer = URLSafeTimedSerializer(settings.secret_key.get_secret_value())
    try:
        return token_serializer.loads(token, max_age=3600)
    except BadSignature:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )


async def get_current_user(
        token: Annotated[str, Depends(oauth2_scheme)],
        db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """Проверяет токен и возвращает пользователя"""
    user_id = verify_access_token(token)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    result = await db.execute(
        select(User)
        .where(User.id == user_id),
    )
    user = result.scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
