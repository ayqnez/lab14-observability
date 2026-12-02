"""Local order service for the observability exercise."""
import json
import logging
import math
import os
import random
import socket
import sys
import time
import uuid
from datetime import datetime, timezone
from threading import Lock

import flask.cli
from flask import Flask, Response, g, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

app = Flask(__name__)
version = os.environ.get("APP_VERSION", "dev")
requests_total = Counter("http_requests_total", "Completed HTTP requests", ["method", "route", "status"])
latency = Histogram("http_request_duration_seconds", "Request duration in seconds", ["method", "route"],
                    buckets=(0.025, 0.05, 0.1, 0.25, 0.5, 0.75, 1, 2.5, 5))
settings_lock = Lock()
settings = {"error_rate": float(os.environ.get("ERROR_RATE", 0)), "slow_ms": int(os.environ.get("SLOW_MS", 0))}


class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({"ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                           "level": record.levelname, "msg": record.getMessage(),
                           **getattr(record, "fields", {})})


handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
logger = logging.getLogger("orders")
logger.addHandler(handler)
logger.setLevel(logging.INFO)
logging.getLogger("werkzeug").disabled = True
flask.cli.show_server_banner = lambda *args: None


@app.before_request
def start_request():
    g.started = time.perf_counter()
    g.request_id = (request.headers.get("X-Request-ID") or uuid.uuid4().hex[:16])[:128]


@app.after_request
def observe(response):
    response.headers["X-Request-ID"] = g.request_id
    route = request.url_rule.rule if request.url_rule else "unmatched"
    if route != "/metrics":
        elapsed = time.perf_counter() - g.started
        requests_total.labels(request.method, route, str(response.status_code)).inc()
        latency.labels(request.method, route).observe(elapsed)
        level = logging.ERROR if response.status_code >= 500 else logging.INFO
        logger.log(level, "request", extra={"fields": {"request_id": g.request_id, "method": request.method,
                                                      "path": request.path, "status": response.status_code,
                                                      "duration_ms": round(elapsed * 1000, 1)}})
    return response


@app.get("/healthz")
def health():
    return {"status": "ok"}


@app.get("/version")
def version_info():
    return {"version": version, "host": socket.gethostname()}


@app.get("/api/orders")
def orders():
    with settings_lock:
        rate, delay = settings["error_rate"], settings["slow_ms"]
    time.sleep(random.uniform(0.01, 0.06) + delay / 1000)
    if random.random() < rate:
        logger.error("database timeout", extra={"fields": {"request_id": g.request_id}})
        return {"error": "database timeout"}, 503
    return {"orders": [{"id": i, "total": 1000 * i} for i in range(1, 4)]}


@app.post("/chaos")
def update_settings():
    with settings_lock:
        try:
            rate = float(request.args.get("error_rate", settings["error_rate"]))
            delay = int(request.args.get("slow_ms", settings["slow_ms"]))
        except ValueError:
            return {"error": "Use a numeric error_rate and integer slow_ms"}, 400
        if not math.isfinite(rate) or not 0 <= rate <= 1 or not 0 <= delay <= 2000:
            return {"error": "error_rate must be 0..1 and slow_ms must be 0..2000"}, 400
        settings.update(error_rate=rate, slow_ms=delay)
        current = dict(settings)
    logger.warning("chaos changed", extra={"fields": {"request_id": g.request_id, **current}})
    return current


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, threaded=True)
