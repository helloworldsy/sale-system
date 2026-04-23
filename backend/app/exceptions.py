"""Application exception hierarchy."""

from typing import Any, Optional


class ApplicationException(Exception):
    """Base error with machine code, user message, and optional context."""

    def __init__(
        self,
        code: int,
        message: str,
        detail: Optional[dict[str, Any]] = None,
    ) -> None:
        self.code = code
        self.message = message
        self.detail = detail or {}
        super().__init__(message)


class NotFoundError(ApplicationException):
    """Resource not found."""

    def __init__(
        self,
        message: str = "Resource not found",
        detail: Optional[dict[str, Any]] = None,
    ) -> None:
        super().__init__(4041, message, detail)


class ValidationError(ApplicationException):
    """Input validation failed."""

    def __init__(
        self,
        message: str = "Validation error",
        detail: Optional[dict[str, Any]] = None,
    ) -> None:
        super().__init__(4001, message, detail)


class ConflictError(ApplicationException):
    """Conflict with current state (e.g. duplicate URL)."""

    def __init__(
        self,
        message: str = "Conflict",
        detail: Optional[dict[str, Any]] = None,
    ) -> None:
        super().__init__(4091, message, detail)


class UnauthorizedError(ApplicationException):
    """Missing or invalid credentials."""

    def __init__(
        self,
        message: str = "Unauthorized",
        detail: Optional[dict[str, Any]] = None,
    ) -> None:
        super().__init__(4011, message, detail)
