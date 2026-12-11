from pathlib import Path

from fastapi import APIRouter, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates

from src.config import settings
from src.dependencies import OptionalUser

BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

router = APIRouter(tags=["pages"])


@router.get("/", response_model=None)
def home_page(request: Request, current_user: OptionalUser) -> Response:
    if current_user is not None:
        return RedirectResponse(url="/dashboard", status_code=status.HTTP_302_FOUND)
    return templates.TemplateResponse(request=request, name="login.html")


@router.get("/dashboard", response_model=None)
def dashboard_page(request: Request, current_user: OptionalUser) -> Response:
    if current_user is None:
        return RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "user": current_user,
            "base_url": settings.base_url.rstrip("/"),
        },
    )


@router.get("/inactive", response_class=HTMLResponse)
def inactive_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request=request, name="inactive.html")
