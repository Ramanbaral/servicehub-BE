class AppException(Exception):
    """Base application exception mapped to HTTP responses at the API boundary."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class EmailAlreadyExistsError(AppException):
    """Raised when registering an email address that already exists."""

    def __init__(self, message: str = "Email is already registered") -> None:
        super().__init__(message=message, status_code=400)


class InvalidCredentialsError(AppException):
    """Raised when login credentials fail verification."""

    def __init__(self, message: str = "Invalid email or password") -> None:
        super().__init__(message=message, status_code=401)


class TokenValidationError(AppException):
    """Raised when a JWT token is missing, expired, malformed, or fails validation."""

    def __init__(
        self, message: str = "Invalid or expired authentication token"
    ) -> None:
        super().__init__(message=message, status_code=401)
