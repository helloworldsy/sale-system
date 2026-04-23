"""Unified API response envelopes."""

from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ResponseMeta(BaseModel):
    """Pagination / list metadata."""

    page: int = 1
    page_size: int = 20
    total: int = 0


class ApiSuccess(BaseModel, Generic[T]):
    """Standard success payload."""

    code: int = 200
    message: str = "success"
    data: T
    meta: Optional[ResponseMeta] = None


class ApiErrorDetail(BaseModel):
    """Structured error detail."""

    model_config = {"extra": "allow"}


class ApiError(BaseModel):
    """Standard error payload."""

    code: int
    message: str
    detail: dict[str, Any] = {}
