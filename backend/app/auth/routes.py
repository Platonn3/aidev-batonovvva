"""HTTP adapter: parse before running blocking service work in a thread."""

import json
from functools import partial

from anyio import CapacityLimiter
from anyio.to_thread import run_sync
from fastapi import Request
from fastapi.responses import JSONResponse, Response
from starlette.concurrency import run_in_threadpool

from app.http_errors import ErrorJSONResponse

from .errors import AuthError
from .validation import credentials

STATUS = {
    "validation_failed": 400,
    "unauthenticated": 401,
    "invalid_credentials": 401,
    "csrf_failed": 403,
    "email_taken": 409,
    "internal_error": 500,
}
MESSAGES = {
    "validation_failed": "Проверьте поля",
    "unauthenticated": "Необходимо войти",
    "invalid_credentials": "Неверная почта или пароль",
    "csrf_failed": "Запрос отклонён",
    "email_taken": "Пользователь с такой почтой уже зарегистрирован",
    "internal_error": "Не удалось выполнить запрос",
}


def error_response(error: AuthError) -> JSONResponse:
    return ErrorJSONResponse(
        {
            "error": {
                "code": error.code,
                "message": MESSAGES[error.code],
                "fields": [{"field": field, "message": "Проверьте поля"} for field in error.fields],
            }
        },
        status_code=STATUS[error.code],
        headers={"Cache-Control": "no-store"},
    )


def install_auth(app, service, public_origin, secure_cookie):
    # DB waits must not occupy all four Argon2 admission slots.
    # Passwords still bounds expensive hash/verify work to four operations.
    auth_limiter = CapacityLimiter(16)

    @app.middleware("http")
    async def guard(request, call_next):
        auth_path = request.url.path.startswith("/api/v1/auth/")
        if (
            auth_path
            and request.method in {"POST", "PUT", "PATCH", "DELETE"}
            and request.headers.get("origin") != public_origin
        ):
            return error_response(AuthError("csrf_failed"))
        response = await call_next(request)
        if auth_path:
            response.headers["Cache-Control"] = "no-store"
        return response

    async def authenticate(request, operation):
        try:
            try:
                payload = json.loads(await request.body())
            except (ValueError, UnicodeDecodeError):
                raise AuthError("validation_failed") from None
            email, password = credentials(payload)
            user, token = await run_sync(
                partial(operation, email, password, request.cookies.get("session")),
                limiter=auth_limiter,
            )
            response = JSONResponse(
                {"user": user}, status_code=201 if request.url.path.endswith("register") else 200
            )
            response.set_cookie(
                "session", token, httponly=True, secure=secure_cookie, samesite="lax", path="/"
            )
            return response
        except AuthError as error:
            return error_response(error)
        except Exception:  # noqa: BLE001 -- sanitize all failures at the HTTP security boundary
            return error_response(AuthError("internal_error"))

    @app.post("/api/v1/auth/register")
    async def register(request: Request):
        return await authenticate(request, service.register)

    @app.post("/api/v1/auth/login")
    async def login(request: Request):
        return await authenticate(request, service.login)

    @app.get("/api/v1/auth/me")
    async def me(request: Request):
        try:
            return {
                "user": await run_in_threadpool(service.current, request.cookies.get("session"))
            }
        except AuthError as error:
            return error_response(error)
        except Exception:  # noqa: BLE001 -- sanitize all failures at the HTTP security boundary
            return error_response(AuthError("internal_error"))

    @app.post("/api/v1/auth/logout")
    async def logout(request: Request):
        try:
            if await request.body():
                raise AuthError("validation_failed")
            await run_in_threadpool(service.logout, request.cookies.get("session"))
            response = Response(status_code=204)
            response.delete_cookie(
                "session", path="/", httponly=True, secure=secure_cookie, samesite="lax"
            )
            return response
        except AuthError as error:
            return error_response(error)
        except Exception:  # noqa: BLE001 -- sanitize all failures at the HTTP security boundary
            return error_response(AuthError("internal_error"))
