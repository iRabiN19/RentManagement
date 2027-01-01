"""One error shape for every failure: {"error": {"code", "params", "message"}}."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.error_codes import ERROR_STATUS
from rentcore.errors import RuleViolation
from rentcore.messages import get_message, normalize_language




def request_language(request: Request) -> str:
    return normalize_language(request.headers.get("accept-language"))


class ApiError(Exception):
    """An expected API failure with a stable code and optional params."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        params: dict | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.params = params or {}


def error_response(
    status_code: int, code: str, message: str, params: dict | None = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "params": params or {}, "message": message}},
    )


async def handle_api_error(request: Request, exc: ApiError) -> JSONResponse:
    lang = request_language(request)
    message = get_message(exc.code, lang, exc.params)
    if message == exc.code and exc.message:
        message = exc.message
    return error_response(exc.status_code, exc.code, message, exc.params)


async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    if isinstance(exc.detail, dict):
        code = str(exc.detail.get("code", "HTTP_ERROR"))
        params = exc.detail.get("params", {})
        message = str(exc.detail.get("message", code))
    else:
        code = "HTTP_ERROR"
        params = {}
        message = str(exc.detail)
    lang = request_language(request)
    translated = get_message(code, lang, params)
    if translated != code:
        message = translated
    return error_response(exc.status_code, code, message, params)


async def handle_validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    fields = sorted({str(error["loc"][-1]) for error in exc.errors() if error.get("loc")})
    lang = request_language(request)
    message = get_message("VALIDATION_ERROR", lang, {"fields": fields})
    return error_response(
        422, "VALIDATION_ERROR", message, {"fields": fields}
    )


RENTCORE_CODE_MAP = {
    "new_reading_lower": "NEW_READING_LOWER",
    "allocation_not_positive": "ALLOCATION_NOT_POSITIVE",
    "allocation_exceeds_balance": "ALLOCATION_EXCEEDS_BALANCE",
    "negative_balance": "INTERNAL_ERROR",
}


async def handle_rule_violation(request: Request, exc: RuleViolation) -> JSONResponse:
    code = RENTCORE_CODE_MAP.get(exc.code, exc.code.upper())
    status = ERROR_STATUS.get(code, 500)
    if status == 500:
        code = "INTERNAL_ERROR"
    lang = request_language(request)
    message = get_message(code, lang, exc.params)
    if message == code and str(exc):
        message = str(exc)
    return error_response(status, code, message, exc.params)


async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    lang = request_language(request)
    return error_response(500, "INTERNAL_ERROR", get_message("INTERNAL_ERROR", lang))


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, handle_api_error)
    app.add_exception_handler(StarletteHTTPException, handle_http_exception)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(RuleViolation, handle_rule_violation)
    app.add_exception_handler(Exception, handle_unexpected_error)
