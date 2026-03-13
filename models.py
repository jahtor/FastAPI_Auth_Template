import uuid
from datetime import datetime, UTC

from sqlalchemy import String, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship, Mapped, mapped_column

from database import Base


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    username: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)

    # Связь с OAuth аккаунтами
    oauth_accounts = relationship("OAuthAccount", back_populates="user", cascade='all, delete-orphan')

class OAuthAccount(Base):
    __tablename__ = "oauth_accounts"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"))

    # Провайдер: Яндекс, Гугл...
    provider: Mapped[str] = mapped_column(String)
    provider_user_id: Mapped[str] = mapped_column(String)
    avatar_url: Mapped[str] = mapped_column(String)

    user = relationship("User", back_populates="oauth_accounts")