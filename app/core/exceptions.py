from fastapi import FastAPI, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class AppException(Exception):
    """Base application exception mapped to HTTP responses at the API boundary."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        error_code: str = "app_error",
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(message)


class EmailAlreadyExistsError(AppException):
    """Raised when registering an email address that already exists."""

    def __init__(self, message: str = "Email is already registered") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="email_already_exists",
        )


class InvalidCredentialsError(AppException):
    """Raised when login credentials fail verification."""

    def __init__(self, message: str = "Invalid email or password") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="invalid_credentials",
        )


class TokenValidationError(AppException):
    """Raised when a JWT token is missing, expired, malformed, or fails validation."""

    def __init__(
        self, message: str = "Invalid or expired authentication token"
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="token_validation_error",
        )


class ServiceNotFoundError(AppException):
    """Raised when a requested service does not exist or is not visible to the caller."""

    def __init__(self, message: str = "Service not found") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="service_not_found",
        )


class ServiceAlreadyExistsError(AppException):
    """Raised when creating or renaming a service conflicts with an existing service."""

    def __init__(
        self, message: str = "A service with this name already exists"
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            error_code="service_already_exists",
        )


class ServiceInUseError(AppException):
    """Raised when deleting a service that is referenced by existing bookings."""

    def __init__(
        self,
        message: str = "Cannot delete service with existing bookings; deactivate it instead",
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            error_code="service_in_use",
        )


class BookingNotFoundError(AppException):
    """Raised when a requested booking does not exist."""

    def __init__(self, message: str = "Booking not found") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="booking_not_found",
        )


class ServiceUnavailableError(AppException):
    """Raised when attempting to book an inactive or unavailable service."""

    def __init__(
        self,
        message: str = "Selected service is currently unavailable for booking",
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="service_unavailable",
        )


class InvalidBookingTransitionError(AppException):
    """Raised when a booking status transition violates the state machine."""

    def __init__(
        self,
        message: str = "Invalid booking status transition",
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            error_code="invalid_booking_transition",
        )


class BookingAccessDeniedError(AppException):
    """Raised when a customer attempts to access or modify another user's booking."""

    def __init__(
        self,
        message: str = "You do not have permission to access this booking",
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
            error_code="booking_access_denied",
        )


async def app_exception_handler(
    _request: Request, exc: AppException
) -> JSONResponse:
    """Serialize domain AppException instances into consistent JSON responses."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message, "error_code": exc.error_code},
    )


async def http_exception_handler(
    _request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """Serialize FastAPI/Starlette HTTPException instances with an error_code."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail,
            "error_code": f"http_{exc.status_code}",
        },
        headers=exc.headers,
    )


async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Serialize Pydantic/FastAPI request validation errors consistently."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "detail": jsonable_encoder(exc.errors()),
            "error_code": "validation_error",
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register centralized exception handlers on the FastAPI application."""
    app.add_exception_handler(AppException, app_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(HTTPException, http_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, validation_exception_handler)  # type: ignore[arg-type]
