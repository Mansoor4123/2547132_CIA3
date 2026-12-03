"""DevOps mini project - sample Flask service instrumented with Prometheus metrics."""
import os
import random
import time

from flask import Flask, jsonify, request, Response
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

app = Flask(__name__)

APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
POD_NAME = os.getenv("POD_NAME", "local")

REQUEST_COUNT = Counter(
    "app_requests_total", "Total HTTP requests", ["method", "path", "status"]
)
REQUEST_LATENCY = Histogram(
    "app_request_latency_seconds", "Request latency in seconds", ["path"]
)
ITEMS_GAUGE = Gauge("app_items_total", "Number of items stored")

ITEMS = [{"id": 1, "name": "Docker"}, {"id": 2, "name": "Kubernetes"}, {"id": 3, "name": "Prometheus"}]
ITEMS_GAUGE.set(len(ITEMS))


@app.before_request
def start_timer():
    request._start = time.time()


@app.after_request
def record_metrics(response):
    if request.path != "/metrics":
        REQUEST_LATENCY.labels(request.path).observe(time.time() - request._start)
        REQUEST_COUNT.labels(request.method, request.path, response.status_code).inc()
    return response


@app.route("/")
def index():
    return jsonify(message="Hello from the DevOps mini project!", version=APP_VERSION, pod=POD_NAME)


@app.route("/health")
def health():
    return jsonify(status="ok")


@app.route("/api/items", methods=["GET"])
def list_items():
    return jsonify(ITEMS)


@app.route("/api/items", methods=["POST"])
def add_item():
    data = request.get_json(silent=True) or {}
    if "name" not in data:
        return jsonify(error="name is required"), 400
    item = {"id": len(ITEMS) + 1, "name": data["name"]}
    ITEMS.append(item)
    ITEMS_GAUGE.set(len(ITEMS))
    return jsonify(item), 201


@app.route("/api/slow")
def slow():
    """Simulates variable latency so the Grafana latency panel has something to show."""
    time.sleep(random.uniform(0.05, 0.5))
    return jsonify(status="done")


@app.route("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
