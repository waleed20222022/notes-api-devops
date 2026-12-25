import json
import logging
import os
import sys
import time

from flask import Flask, g, jsonify, request
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from prometheus_client import Counter, Summary, generate_latest

STUDENT = os.getenv("STUDENT", "unknown")


class JsonFormatter(logging.Formatter):
    def format(self, record):
        entry = {
            "time": self.formatTime(record),
            "level": record.levelname.lower(),
            "message": record.getMessage(),
            "student": STUDENT,
        }
        if record.exc_info:
            entry["error"] = self.formatException(record.exc_info)
        return json.dumps(entry)


handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
log = logging.getLogger("notes")
log.setLevel(logging.INFO)
log.addHandler(handler)

app = Flask(__name__)
# Stop Flask from logging every error a second time
app.logger.disabled = True

# Send traces to Jaeger (the address is set in docker-compose.yml)
if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
    provider = TracerProvider()
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)
    FlaskInstrumentor().instrument_app(app, excluded_urls="metrics")
tracer = trace.get_tracer("notes")

# Metrics for Prometheus
REQUESTS = Counter("http_requests_total", "Number of requests", ["method", "status"])
DURATION = Summary("http_request_duration_seconds", "Response time")

# Notes are kept in memory, so they are lost when the app restarts
notes = {}
next_id = 1


@app.before_request
def start_timer():
    g.start = time.time()


@app.after_request
def record_metrics(response):
    if request.path != "/metrics":
        REQUESTS.labels(request.method, response.status_code).inc()
        DURATION.observe(time.time() - g.start)
    return response


@app.get("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": "text/plain"}


@app.get("/health")
def health():
    return jsonify(status="ok", notes=len(notes))


@app.get("/notes")
def list_notes():
    log.info("listed %d notes", len(notes))
    return jsonify(list(notes.values()))


@app.post("/notes")
def add_note():
    global next_id
    data = request.get_json(silent=True)
    text = data.get("text") if isinstance(data, dict) else None
    if not isinstance(text, str) or not text.strip():
        log.warning("rejected a note without text")
        return jsonify(error="text is required"), 400

    note = {"id": next_id, "text": text}
    notes[next_id] = note
    next_id += 1
    log.info("created note %d", note["id"])
    return jsonify(note), 201


@app.delete("/notes/<int:note_id>")
def delete_note(note_id):
    if note_id not in notes:
        log.warning("note %d not found", note_id)
        return jsonify(error="note not found"), 404
    del notes[note_id]
    log.info("deleted note %d", note_id)
    return "", 204


# Demo endpoint: /demo?type=slow or /demo?type=error
@app.get("/demo")
def demo():
    if request.args.get("type") == "error":
        raise RuntimeError("demo error")
    with tracer.start_as_current_span("slow work"):
        time.sleep(1)
    return jsonify(message="slow response")


@app.errorhandler(500)
def server_error(e):
    log.error("request to %s failed", request.path, exc_info=e.original_exception)
    return jsonify(error="internal server error"), 500


if __name__ == "__main__":
    log.info("notes api starting")
    app.run(host="0.0.0.0", port=5000)
