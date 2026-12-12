import os
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.auth.routes import install_auth
from app.auth.service import AuthService
from app.db import DEV_URL, make_engine
from app.trips.routes import install_trips


def create_auth_app(engine=None, public_origin="http://localhost:8000", clock=None):
    origin = urlsplit(public_origin)
    if origin.scheme not in {"http", "https"} or not origin.hostname or origin.path:
        raise ValueError("PUBLIC_ORIGIN must be an origin without a path")
    if origin.scheme != "https" and origin.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("HTTP permitted only on localhost")
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    service = AuthService(
        engine if engine is not None else make_engine(os.environ.get("DATABASE_URL", DEV_URL)),
        clock=clock,
    )
    app.state.auth = service
    install_auth(app, service, public_origin, secure_cookie=origin.scheme == "https")
    install_trips(app, service, public_origin)
    dist = Path(__file__).resolve().parents[2] / "frontend/dist"
    if dist.is_dir():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

        def index():
            return FileResponse(dist / "index.html", headers={"Cache-Control": "no-store"})

        for path in ["/", "/login", "/register", "/trips/{trip_id}", "/join/{invitation_token}"]:
            app.add_api_route(path, index, methods=["GET"], include_in_schema=False)
    return app


def create_app() -> FastAPI:
    return create_auth_app(public_origin=os.environ.get("PUBLIC_ORIGIN", "http://localhost:8000"))
