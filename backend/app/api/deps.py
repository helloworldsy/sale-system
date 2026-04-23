"""FastAPI dependencies."""

from typing import Annotated, Optional

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import get_db


async def db_session(session: AsyncSession = Depends(get_db)) -> AsyncSession:
    """Inject async DB session."""

    return session


DbSession = Annotated[AsyncSession, Depends(db_session)]


async def require_admin_token(
    authorization: Annotated[Optional[str], Header()] = None,
    x_admin_token: Annotated[Optional[str], Header(alias="X-Admin-Token")] = None,
) -> None:
    """Validate single-user admin token when configured."""

    settings = get_settings()
    expected = settings.admin_api_token
    if not expected:
        return
    token: Optional[str] = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
    elif x_admin_token:
        token = x_admin_token.strip()
    if token != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": 4011, "message": "Unauthorized"},
        )
