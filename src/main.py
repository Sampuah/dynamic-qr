from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.database import engine
from src.models import Base
from src.routers import api_qr, auth, pages, redirect


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=engine)
    yield


def create_app() -> FastAPI:
    application = FastAPI(
        title="Dynamic QR Code Generator",
        version="0.1.0",
        lifespan=lifespan,
    )
    application.include_router(auth.router)
    application.include_router(api_qr.router)
    application.include_router(redirect.router)
    application.include_router(pages.router)
    return application


app = create_app()
