from fastapi import HTTPException, status


class CWSException(HTTPException):
    def __init__(self, status_code: int, message: str, error_code: str = "GENERAL_ERROR"):
        super().__init__(status_code=status_code, detail={"message": message, "error_code": error_code})
        self.message = message
        self.error_code = error_code


class NotFoundException(CWSException):
    def __init__(self, resource: str, identifier: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            message=f"{resource} with identifier '{identifier}' was not found.",
            error_code=f"{resource.upper().replace(' ', '_')}_NOT_FOUND",
        )


class PermissionDeniedException(CWSException):
    def __init__(self, action: str = "perform this action"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            message=f"Insufficient permissions to {action}.",
            error_code="PERMISSION_DENIED",
        )


class UnauthorizedException(CWSException):
    def __init__(self, detail: str = "Authentication credentials were invalid or expired."):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            message=detail,
            error_code="UNAUTHORIZED",
        )


class EmailNotVerifiedException(CWSException):
    def __init__(self, message: str = "Email verification is required before accessing this resource."):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            message=message,
            error_code="EMAIL_NOT_VERIFIED",
        )


class AccountLinkRequiredException(CWSException):
    def __init__(
        self,
        message: str = (
            "An account with this email already exists and is not linked to this Firebase UID. "
            "Contact an administrator to link accounts safely."
        ),
    ):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            message=message,
            error_code="ACCOUNT_LINK_REQUIRED",
        )


class DuplicateResourceException(CWSException):
    def __init__(self, resource: str, field: str, value: str):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            message=f"{resource} with {field} '{value}' already exists.",
            error_code="DUPLICATE_RESOURCE",
        )


class ValidationErrorException(CWSException):
    def __init__(self, message: str):
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            message=message,
            error_code="VALIDATION_ERROR",
        )


class AIProviderConfigurationError(CWSException):
    def __init__(self, message: str):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            message=message,
            error_code="AI_PROVIDER_CONFIGURATION_ERROR",
        )


class AIProviderError(CWSException):
    def __init__(self, message: str, status_code: int = status.HTTP_502_BAD_GATEWAY):
        super().__init__(
            status_code=status_code,
            message=message,
            error_code="AI_PROVIDER_ERROR",
        )
