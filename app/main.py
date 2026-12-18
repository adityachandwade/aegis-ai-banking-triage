from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.routes import router

MAX_BODY_BYTES = 16 * 1024

app = FastAPI(title="AEGIS AI Banking Triage Agent", version="1.0.0")


@app.middleware("http")
async def limit_request_size(request: Request, call_next):
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > MAX_BODY_BYTES:
        return JSONResponse(status_code=413, content={"detail": "Request body too large."})
    return await call_next(request)


app.include_router(router)