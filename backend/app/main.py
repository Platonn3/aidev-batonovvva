from fastapi import FastAPI


def create_app() -> FastAPI:
    return FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
