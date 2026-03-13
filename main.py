from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import engine, Base, get_db
from models import User
from routers import auth_google, auth_yandex, auth_local


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Startup
    # создаем таблицы если их нет
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown
    await engine.dispose()


# регистрируем приложение
app = FastAPI(lifespan=lifespan)
# подключаем роутеры
app.include_router(auth_local.router, prefix="/auth/local", tags=["Local"])
app.include_router(auth_google.router, prefix="/auth/google", tags=["Google"])
app.include_router(auth_yandex.router, prefix="/auth/yandex", tags=["Yandex"])
