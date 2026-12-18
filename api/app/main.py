from collections import deque
from pathlib import Path
from time import monotonic

from app.db.session import engine
from app.routes.pdf import router as pdf
from app.routes.session import origin, router
from app.routes.work import router as work
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

app = FastAPI(docs_url=None, redoc_url=None)
prefix = "/api/v1"
calls = deque()


@app.middleware("http")
async def guard(request: Request, next_call):
    if request.headers.get("host") != origin.split("://")[1] and request.url.path not in (
        "/api/v1/health",
        "/api/v1/ready",
    ):
        return JSONResponse({"detail": "Unexpected host"}, 403)
    if request.method == "POST":
        if request.headers.get("origin") != origin:
            return JSONResponse({"detail": "Invalid origin"}, 403)
        if (
            "content-length" not in request.headers
            or int(request.headers["content-length"]) > 1048576
        ):
            return JSONResponse({"detail": "Maximum 1 MB"}, 413)
        now = monotonic()
        while calls and calls[0] < now - 60:
            calls.popleft()
        if len(calls) >= 300:
            return JSONResponse({"detail": "Try again in a minute."}, 429)
        calls.append(now)
    response = await next_call(request)
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
        }
    )
    return response


@app.get(prefix + "/health")
def health():
    return {"ok": True}


@app.get(prefix + "/ready")
def ready():
    with engine.connect() as c:
        c.execute(text("select id from sandboxes limit 1"))
    return health()


app.include_router(router, prefix=prefix)

app.include_router(pdf, prefix=prefix)
app.include_router(work, prefix=prefix)
dist = Path(__file__).resolve().parents[2] / "web/dist"
app.mount("/assets", StaticFiles(directory=dist / "assets", check_dir=False))


@app.get("/{path:path}", include_in_schema=False)
def spa(path: str):
    if path.startswith("api/"):
        return JSONResponse({"detail": "Unknown route"}, 404)
    return FileResponse(
        dist / (path if path in ("mark.svg", "preview.png", "report-preview.png") else "index.html")
    )
