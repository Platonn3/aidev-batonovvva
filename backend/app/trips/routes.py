"""HTTP adapter for B2–B4: Origin, strict JSON and sanitized errors."""

import json

from fastapi import Request
from fastapi.responses import JSONResponse, Response
from starlette.concurrency import run_in_threadpool

from app.auth.errors import AuthError
from app.http_errors import ErrorJSONResponse
from app.invitations.service import InvitationService

from .errors import TripError
from .service import TripService

STATUS = {
    "validation_failed": 400,
    "unauthenticated": 401,
    "csrf_failed": 403,
    "forbidden": 403,
    "not_found": 404,
    "internal_error": 500,
}
MESSAGES = {
    "validation_failed": "Проверьте поля",
    "unauthenticated": "Необходимо войти",
    "csrf_failed": "Запрос отклонён",
    "forbidden": "Нет доступа к этой поездке",
    "not_found": "Нет доступа к этой поездке",
    "internal_error": "Не удалось выполнить запрос",
}


def error_response(error):
    fields = (
        error.fields
        if isinstance(error.fields, dict)
        else {field: "Проверьте поля" for field in error.fields}
    )
    return ErrorJSONResponse(
        {
            "error": {
                "code": error.code,
                "message": MESSAGES[error.code],
                "fields": [
                    {"field": field, "message": message} for field, message in fields.items()
                ],
            }
        },
        status_code=STATUS[error.code],
        headers={"Cache-Control": "no-store"},
    )


def install_trips(app, auth, public_origin):
    service = TripService(auth)
    app.state.trips = service

    def register(path, method, operation, status=200, body=True):
        async def endpoint(request: Request):
            try:
                if method != "GET" and request.headers.get("origin") != public_origin:
                    raise TripError("csrf_failed")
                payload = None
                if method != "GET":
                    raw = await request.body()
                    if body:
                        try:
                            payload = json.loads(raw)
                        except (ValueError, UnicodeDecodeError):
                            raise TripError("validation_failed") from None
                    elif raw:
                        raise TripError("validation_failed")
                result = await run_in_threadpool(
                    operation, request.cookies.get("session"), payload, **request.path_params
                )
                if status == 204:
                    return Response(status_code=204, headers={"Cache-Control": "no-store"})
                return JSONResponse(
                    result, status_code=status, headers={"Cache-Control": "no-store"}
                )
            except (AuthError, TripError) as error:
                return error_response(error)
            except Exception:  # noqa: BLE001 -- never expose SQL or invitation/session tokens
                return error_response(TripError("internal_error"))

        app.add_api_route("/api/v1" + path, endpoint, methods=[method])

    register("/trips", "GET", service.list)
    register("/trips", "POST", service.create, 201)

    register("/trips/{trip_id}", "GET", service.detail)
    register("/trips/{trip_id}/members", "GET", service.members)
    register("/trips/{trip_id}/events", "GET", service.route)
    register("/trips/{trip_id}/events", "POST", service.add_event, 201)

    invitations = InvitationService(auth, public_origin)
    register("/trips/{trip_id}/invitations", "POST", invitations.create, 201, body=False)
    register("/invitations/{invitation_token}", "GET", invitations.preview)
    register("/invitations/{invitation_token}/join", "POST", invitations.join, body=False)

    register("/trips/{trip_id}", "PATCH", service.update)
    register("/trips/{trip_id}", "DELETE", service.delete, 204, body=False)
    register("/trips/{trip_id}/events/{event_id}", "PATCH", service.update_event)
    register("/trips/{trip_id}/events/{event_id}", "DELETE", service.delete_event, 204, body=False)
