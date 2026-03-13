from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.params import Param
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from models import User
from config import settings
from database import get_db
from schemas import UserCreate, UserPrivate, Token
from services.auth import hash_password, verify_password, create_access_token, CurrentUser, verify_activation_token

router = APIRouter()


@router.post(
    path='',
    status_code=status.HTTP_201_CREATED
)
async def add_user(
        user: UserCreate,
        db: Annotated[AsyncSession, Depends(get_db)]
):
    """Добавляет пользователя из формы"""
    # check username exists
    result = await db.execute(
        select(User)
        .where(func.lower(User.username) == user.username.lower())
    )
    existing_user = result.scalars().first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Username already exists'
        )
    # check email exists
    result = await db.execute(
        select(User)
        .where(func.lower(User.email) == user.email.lower())
    )
    existing_email = result.scalars().first()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Email already exists'
        )

    new_user = User(
        username=user.username,
        email=user.email.lower(),
        hashed_password=hash_password(user.password)
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user


@router.post(
    path='/token',
    response_model=Token
)
async def login_for_access_token(
        form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
        db: Annotated[AsyncSession, Depends(get_db)]
):
    """Авторизует пользователя и выдает токен"""
    # OAuth2PasswordRequestForm использует username, но мы ищем пользователя по email
    result = await db.execute(
        select(User)
        .where(func.lower(User.email) == form_data.username.lower())
    )
    user = result.scalars().first()

    # проверяем пароль пользователя
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Incorrect email or password',
            headers={'WWW-Authenticate': 'Bearer'}
        )

    # создаем токен с user_id
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data={'sub': str(user.id)},
        expires_delta=access_token_expires
    )
    return Token(access_token=access_token, token_type='bearer')


@router.get(
    path='/me',
    response_model=UserPrivate
)
async def get_current_user(current_user: CurrentUser):
    """Проверяет токен и возвращает пользователя"""
    return current_user


@router.get(
    path='/activate'
)
async def activate_user(
        token: str,
        db: Annotated[AsyncSession, Depends(get_db)]
):
    """Проверяет токен активации и активирует пользователя"""
    user_id = await verify_activation_token(token=token)

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Incorrect token',
        )

    result = await db.execute(
        select(User)
        .where(User.id == user_id)
    )
    user = result.scalars().first()
    user.is_active = True
    await db.commit()
    await db.refresh(user)
    #TODO возвращать только нужные данные
    return user
