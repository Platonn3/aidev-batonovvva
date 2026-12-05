from fastapi import FastAPI


def create_app() -> FastAPI:
    return FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def create_auth_app(**kwargs):
    from app.auth.service import AuthService

    app = FastAPI()
    app.state.auth = AuthService(kwargs["engine"], clock=kwargs.get("clock"))

    def missing():
        raise NotImplementedError("T-006 HTTP adapter")

    for path, methods in [
        ("register", ["POST"]),
        ("login", ["POST"]),
        ("logout", ["POST"]),
        ("me", ["GET"]),
    ]:
        app.add_api_route("/api/v1/auth/" + path, missing, methods=methods)
    return app
