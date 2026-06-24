class AttendanceAppError(Exception):
    """Base application error."""


class AuthenticationError(AttendanceAppError):
    """Raised when login credentials are invalid."""


class AuthorizationError(AttendanceAppError):
    """Raised when a user tries to access a forbidden resource."""


class ValidationError(AttendanceAppError):
    """Raised when user input breaks a business rule."""


class FaceRecognitionError(AttendanceAppError):
    """Raised when camera or face-recognition work cannot continue."""
