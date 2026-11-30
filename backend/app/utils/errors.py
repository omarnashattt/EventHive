"""Domain exceptions raised by services and converted to JSON by routes."""


class ApiError(Exception):
    status = 400

    def __init__(self, message, errors=None, status=None):
        super().__init__(message)
        self.message = message
        self.errors = errors
        if status is not None:
            self.status = status


class ValidationError(ApiError):
    status = 422


class NotFound(ApiError):
    status = 404


class Forbidden(ApiError):
    status = 403


class Conflict(ApiError):
    status = 409
