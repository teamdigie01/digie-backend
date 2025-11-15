# Correct exceptions.py (core/exceptions.py or app/exceptions.py)
class BaseAPIException(Exception):
    def __init__(self, message: str, error_code: str = None, details: dict = None):
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)

class UserAuthenticationError(BaseAPIException):
    def __init__(self, message="Authentication failed", error_code="AUTH_FAILED", details=None):
        super().__init__(message, error_code, details)

class UserAuthorizationError(BaseAPIException):
    def __init__(self, message="Access denied", error_code="ACCESS_DENIED", details=None):
        super().__init__(message, error_code, details)

class UserValidationError(BaseAPIException):
    def __init__(self, message="Validation failed", error_code="VALIDATION_ERROR", details=None):
        super().__init__(message, error_code, details)

class UserTokenError(UserAuthenticationError):
    def __init__(self, message="Token error", error_code="TOKEN_ERROR", details=None):
        super().__init__(message, error_code, details)

class UserRateLimitError(BaseAPIException):
    def __init__(self, message="Rate limit exceeded", error_code="RATE_LIMIT", details=None):
        super().__init__(message, error_code, details)
