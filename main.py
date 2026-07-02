import json
import time
import uuid
from collections import deque

from fastapi import FastAPI, Query, Request
from fastapi.responses import PlainTextResponse
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST
from starlette.middleware.base import BaseHTTPMiddleware

EMAIL = "23f1000212@ds.study.iitm.ac.in"

app = FastAPI()

START_TIME = time.time()

# Store last 1000 logs
logs = deque(maxlen=1000)

# Prometheus Counter
REQUEST_COUNTER = Counter(
    "http_requests_total",
    "Total HTTP Requests"
)


class LoggingMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next):

        request_id = str(uuid.uuid4())

        REQUEST_COUNTER.inc()

        response = await call_next(request)

        log = {
            "level": "INFO",
            "ts": time.time(),
            "path": request.url.path,
            "request_id": request_id
        }

        logs.append(log)

        response.headers["X-Request-ID"] = request_id

        return response


app.add_middleware(LoggingMiddleware)


@app.get("/")
def root():
    return {
        "message": "Observability API Running"
    }


@app.get("/work")
def work(n: int = Query(...)):
    return {
        "email": EMAIL,
        "done": n
    }


@app.get("/healthz")
def health():

    return {
        "status": "ok",
        "uptime_s": time.time() - START_TIME
    }


@app.get("/metrics")
def metrics():

    return PlainTextResponse(
        generate_latest().decode(),
        media_type=CONTENT_TYPE_LATEST
    )


@app.get("/logs/tail")
def tail(limit: int = 10):

    limit = max(1, min(limit, 100))

    return list(logs)[-limit:]
