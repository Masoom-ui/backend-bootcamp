"""
exceptions.py — Custom Exception Hierarchy for FastAPI Applications

A structured exception hierarchy that:
- Carries HTTP status code and machine-readable error code
- Enables global exception handlers to produce consistent error responses
- Separates domain errors from infrastructure errors
- Makes exception handling expressive and self-documenting

Usage:
    # Raise from service/repository layer
    raise UserNotFoundError(user_id=123)
    raise DuplicateEmailError(email="alice@example.com")
    raise InsufficientPermissionError(required_permission="admin:delete")

    # In error_handlers.py, catch AppError and format consistently
"""

from __future__ import annotations

from typing import Any


# ---------------------------------------------------------------------------
# Base Exception
# ---------------------------------------------------------------------------


class AppError(Exception):
    """
    Base exception for all application-defined errors.

    Carries the HTTP status code and a machine-readable error code alongside
    the human-readable message. The global exception handler converts these
    directly into structured HTTP responses.

    Attributes:
        status_code:  HTTP status code to return to the client.
        error_code:   Machine-readable error identifier (SCREAMING_SNAKE_CASE).
        message:      Human-readable error message. May be shown to end users.
        details:      Optional dict of additional context (e.g., field name for validation errors).
        log_level:    How severely to log this error ("error", "warning", "info").
    """

    status_code: int = 500
    error_code: str = "INTERNAL_SERVER_ERROR"
    log_level: str = "error"

    def __init__(
        self,
        message: str = "An unexpected error occurred",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        """Serialize to a dict suitable for JSON error responses."""
        result: dict[str, Any] = {
            "code": self.error_code,
            "message": self.message,
        }
        if self.details:
            result["details"] = self.details
        return result

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(message={self.message!r}, code={self.error_code!r})"


# ---------------------------------------------------------------------------
# 400 Bad Request
# ---------------------------------------------------------------------------


class BadRequestError(AppError):
    """
    The request is malformed or contains invalid data.

    HTTP 400. Use for business logic validation failures that are not
    field-level validation errors (those should use RequestValidationError,
    which FastAPI raises automatically for Pydantic errors).

    Examples:
        - Trying to apply a coupon that has already been used
        - Trying to cancel an order that is already shipped
        - A start date that is after the end date
    """

    status_code = 400
    error_code = "BAD_REQUEST"
    log_level = "warning"


class InvalidOperationError(BadRequestError):
    """
    An operation was requested that is not valid in the current state.

    Use when a request is technically valid but makes no sense given current
    business state (state machine violations).

    Example:
        raise InvalidOperationError(
            "Cannot cancel a completed order",
            details={"order_id": 456, "current_status": "completed"},
        )
    """

    error_code = "INVALID_OPERATION"


class InvalidTokenError(BadRequestError):
    """Token is malformed, expired, or already used (for non-auth tokens)."""

    error_code = "INVALID_TOKEN"

    def __init__(self, reason: str = "Token is invalid or expired") -> None:
        super().__init__(reason)


class FileValidationError(BadRequestError):
    """Uploaded file fails validation (wrong type, too large, etc.)."""

    error_code = "FILE_VALIDATION_ERROR"

    def __init__(
        self,
        message: str,
        filename: str | None = None,
        allowed_types: list[str] | None = None,
    ) -> None:
        details: dict[str, Any] = {}
        if filename:
            details["filename"] = filename
        if allowed_types:
            details["allowed_types"] = allowed_types
        super().__init__(message, details=details)


# ---------------------------------------------------------------------------
# 401 Unauthorized
# ---------------------------------------------------------------------------


class AuthenticationError(AppError):
    """
    The request requires authentication but none was provided or it is invalid.

    HTTP 401. The client should authenticate and retry.

    Note the HTTP spec naming confusion: "401 Unauthorized" actually means
    "not authenticated." "403 Forbidden" means "authenticated but not authorized."
    """

    status_code = 401
    error_code = "UNAUTHORIZED"
    log_level = "warning"

    def __init__(self, message: str = "Authentication required") -> None:
        super().__init__(message)


class InvalidCredentialsError(AuthenticationError):
    """Username or password is incorrect during login."""

    error_code = "INVALID_CREDENTIALS"

    def __init__(self) -> None:
        # Generic message — do not tell the attacker which part was wrong
        super().__init__("Invalid email or password")


class TokenExpiredError(AuthenticationError):
    """JWT access token has expired. Client should use refresh token."""

    error_code = "TOKEN_EXPIRED"

    def __init__(self) -> None:
        super().__init__("Access token has expired. Please refresh.")


class TokenInvalidError(AuthenticationError):
    """JWT token signature is invalid or malformed."""

    error_code = "TOKEN_INVALID"

    def __init__(self) -> None:
        super().__init__("Token is invalid")


class AccountDisabledError(AuthenticationError):
    """User account has been disabled by an administrator."""

    error_code = "ACCOUNT_DISABLED"

    def __init__(self) -> None:
        super().__init__("Your account has been disabled. Contact support.")


# ---------------------------------------------------------------------------
# 403 Forbidden
# ---------------------------------------------------------------------------


class AuthorizationError(AppError):
    """
    The authenticated user does not have permission to perform this action.

    HTTP 403. The client is identified (authenticated) but lacks the required
    permission.
    """

    status_code = 403
    error_code = "FORBIDDEN"
    log_level = "warning"

    def __init__(
        self,
        message: str = "You do not have permission to perform this action",
        required_permission: str | None = None,
    ) -> None:
        details: dict[str, Any] = {}
        if required_permission:
            details["required_permission"] = required_permission
        super().__init__(message, details=details)


class InsufficientPermissionError(AuthorizationError):
    """User lacks a specific required permission."""

    error_code = "INSUFFICIENT_PERMISSION"

    def __init__(self, required_permission: str) -> None:
        super().__init__(
            f"Permission required: {required_permission}",
            required_permission=required_permission,
        )


class ResourceOwnershipError(AuthorizationError):
    """User is attempting to access a resource they do not own (IDOR prevention)."""

    error_code = "RESOURCE_OWNERSHIP_VIOLATION"

    def __init__(self, resource_type: str, resource_id: int | str) -> None:
        super().__init__(
            f"You do not own {resource_type} {resource_id}",
        )
        self.details.update({"resource_type": resource_type, "resource_id": resource_id})


# ---------------------------------------------------------------------------
# 404 Not Found
# ---------------------------------------------------------------------------


class NotFoundError(AppError):
    """
    The requested resource does not exist.

    HTTP 404.
    """

    status_code = 404
    error_code = "NOT_FOUND"
    log_level = "info"

    def __init__(
        self,
        resource_type: str = "Resource",
        identifier: Any = None,
        message: str | None = None,
    ) -> None:
        if message is None:
            if identifier is not None:
                message = f"{resource_type} with id {identifier!r} not found"
            else:
                message = f"{resource_type} not found"
        super().__init__(message, details={"resource_type": resource_type})
        if identifier is not None:
            self.details["id"] = identifier


class UserNotFoundError(NotFoundError):
    """A user with the specified ID or email does not exist."""

    def __init__(self, user_id: int | None = None, email: str | None = None) -> None:
        identifier = user_id or email
        super().__init__(resource_type="User", identifier=identifier)
        self.error_code = "USER_NOT_FOUND"


class OrderNotFoundError(NotFoundError):
    """An order with the specified ID does not exist."""

    def __init__(self, order_id: int) -> None:
        super().__init__(resource_type="Order", identifier=order_id)
        self.error_code = "ORDER_NOT_FOUND"


# ---------------------------------------------------------------------------
# 409 Conflict
# ---------------------------------------------------------------------------


class ConflictError(AppError):
    """
    The request conflicts with the current state of the server.

    HTTP 409. Use when a resource already exists or a business rule
    prevents the operation.
    """

    status_code = 409
    error_code = "CONFLICT"
    log_level = "warning"


class DuplicateEmailError(ConflictError):
    """An account with this email address already exists."""

    error_code = "DUPLICATE_EMAIL"

    def __init__(self, email: str) -> None:
        super().__init__(
            f"An account with email {email!r} already exists",
            details={"field": "email", "value": email},
        )


class DuplicateResourceError(ConflictError):
    """A resource with this unique identifier already exists."""

    error_code = "DUPLICATE_RESOURCE"

    def __init__(self, resource_type: str, field: str, value: Any) -> None:
        super().__init__(
            f"{resource_type} with {field}={value!r} already exists",
            details={"resource_type": resource_type, "field": field, "value": value},
        )


# ---------------------------------------------------------------------------
# 422 Unprocessable Entity
# ---------------------------------------------------------------------------

# Note: FastAPI automatically raises RequestValidationError for Pydantic
# validation failures, which becomes a 422. You rarely need to raise 422
# manually. Use BadRequestError (400) for business logic failures.


# ---------------------------------------------------------------------------
# 429 Too Many Requests
# ---------------------------------------------------------------------------


class RateLimitError(AppError):
    """
    The client has exceeded the allowed request rate.

    HTTP 429. Include Retry-After header in the response.
    """

    status_code = 429
    error_code = "RATE_LIMITED"
    log_level = "warning"

    def __init__(self, retry_after_seconds: int = 60) -> None:
        super().__init__(
            f"Too many requests. Please retry after {retry_after_seconds} seconds.",
            details={"retry_after_seconds": retry_after_seconds},
        )
        self.retry_after = retry_after_seconds


# ---------------------------------------------------------------------------
# 500 Internal Server Error
# ---------------------------------------------------------------------------


class InternalError(AppError):
    """
    An unexpected server error occurred.

    HTTP 500. Log the full exception; return a generic message to the client
    (do not leak internal details).
    """

    status_code = 500
    error_code = "INTERNAL_SERVER_ERROR"
    log_level = "error"

    def __init__(self, message: str = "An unexpected error occurred") -> None:
        super().__init__(message)


# ---------------------------------------------------------------------------
# 502/503 Service Unavailable
# ---------------------------------------------------------------------------


class ExternalServiceError(AppError):
    """
    A dependency (payment service, email service, etc.) is unavailable or
    returned an unexpected error.

    HTTP 502 Bad Gateway (dependency error) or 503 Service Unavailable.
    The issue is external — the client can retry later.
    """

    status_code = 502
    error_code = "EXTERNAL_SERVICE_ERROR"
    log_level = "error"

    def __init__(self, service_name: str, reason: str = "Service unavailable") -> None:
        super().__init__(
            f"Dependency error: {service_name} is currently unavailable",
            details={"service": service_name, "reason": reason},
        )
        self.service_name = service_name


class ServiceUnavailableError(AppError):
    """
    The application itself is temporarily unavailable (maintenance, overload).

    HTTP 503.
    """

    status_code = 503
    error_code = "SERVICE_UNAVAILABLE"
    log_level = "warning"

    def __init__(self, message: str = "Service temporarily unavailable") -> None:
        super().__init__(message)


class StorageError(AppError):
    """File storage operation failed (upload, download, delete)."""

    status_code = 502
    error_code = "STORAGE_ERROR"
    log_level = "error"

    def __init__(self, operation: str, reason: str) -> None:
        super().__init__(
            f"Storage {operation} failed: {reason}",
            details={"operation": operation},
        )


# ---------------------------------------------------------------------------
# Domain-Specific: Business Logic Errors
# ---------------------------------------------------------------------------


class InsufficientStockError(BadRequestError):
    """Cannot complete an order because an item is out of stock."""

    error_code = "INSUFFICIENT_STOCK"

    def __init__(self, product_id: int, requested: int, available: int) -> None:
        super().__init__(
            f"Insufficient stock for product {product_id}: requested {requested}, available {available}",
            details={
                "product_id": product_id,
                "requested_quantity": requested,
                "available_quantity": available,
            },
        )


class PaymentFailedError(AppError):
    """Payment processing failed."""

    status_code = 402  # Payment Required
    error_code = "PAYMENT_FAILED"
    log_level = "warning"

    def __init__(self, reason: str = "Payment declined") -> None:
        # Generic message to avoid leaking payment processor details
        super().__init__("Payment could not be processed. Please check your payment details.")
        self.details["internal_reason"] = reason  # Logged but not returned to client


class OrderCancellationError(InvalidOperationError):
    """An order cannot be cancelled in its current state."""

    error_code = "ORDER_CANCELLATION_NOT_ALLOWED"

    def __init__(self, order_id: int, current_status: str) -> None:
        super().__init__(
            f"Order {order_id} cannot be cancelled (current status: {current_status})",
            details={"order_id": order_id, "current_status": current_status},
        )


class SubscriptionRequiredError(AuthorizationError):
    """The feature requires an active subscription."""

    error_code = "SUBSCRIPTION_REQUIRED"

    def __init__(self, feature: str) -> None:
        super().__init__(
            f"An active subscription is required to use {feature}",
        )
        self.details["feature"] = feature


# ---------------------------------------------------------------------------
# Exception Registry (for documentation purposes)
# ---------------------------------------------------------------------------

ALL_APP_ERRORS: dict[str, type[AppError]] = {
    cls.error_code: cls
    for name, cls in globals().items()
    if isinstance(cls, type) and issubclass(cls, AppError) and cls is not AppError
}

# ---------------------------------------------------------------------------
# Example usage in service layer:
#
# async def get_user(db: AsyncSession, user_id: int) -> User:
#     user = await db.get(User, user_id)
#     if user is None:
#         raise UserNotFoundError(user_id=user_id)
#     return user
#
# async def create_user(db: AsyncSession, data: UserCreate) -> User:
#     existing = await db.scalar(select(User).where(User.email == data.email))
#     if existing:
#         raise DuplicateEmailError(email=data.email)
#     ...
#
# async def update_order(db: AsyncSession, order_id: int, user_id: int, ...) -> Order:
#     order = await db.get(Order, order_id)
#     if order is None:
#         raise OrderNotFoundError(order_id)
#     if order.user_id != user_id:
#         raise ResourceOwnershipError("Order", order_id)
#     if order.status == "completed":
#         raise OrderCancellationError(order_id, order.status)
#     ...
# ---------------------------------------------------------------------------
