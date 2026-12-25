# Notes API

**Student:** Waleed Saleh 

A small notes application made with Python and Flask.

Tools used:

- Docker (packaging)
- GitHub Actions (CI/CD)
- Prometheus and Grafana (monitoring)
- Grafana Loki (logging, optional fourth tool)
- Jaeger with OpenTelemetry (tracing, extra tool)

## How to run

```sh
docker compose up -d --build
python traffic.py
```

`traffic.py` sends normal requests and errors for one minute.

- Application: http://127.0.0.1:5000/health
- Grafana dashboard: http://127.0.0.1:3000/d/notes-api
- Prometheus: http://127.0.0.1:9090/targets
- Jaeger: http://127.0.0.1:16686

To run the tests: `pip install -r requirements.txt`, then `python -m pytest`.

## Endpoints

| Endpoint | What it does |
|---|---|
| `GET /notes` | Lists the notes |
| `POST /notes` | Adds a note |
| `DELETE /notes/<id>` | Deletes a note |
| `GET /demo` | Makes a slow response or an error, for testing |
| `GET /health` | Shows that the app is running |
| `GET /metrics` | Metrics for Prometheus |

## Architecture

```mermaid
flowchart LR
    GitHub[GitHub Actions] -->|builds and tests| App[Notes API]
    Prometheus -->|reads /metrics| App
    Alloy -->|reads logs| App
    Alloy -->|sends logs| Loki
    App -->|sends traces| Jaeger
    Grafana -->|shows metrics| Prometheus
    Grafana -->|shows logs| Loki
```

## Configuration

**Dockerfile**
- `FROM python:3.13-slim` starts from a small image that already has Python.
- `RUN pip install` installs the packages.
- `CMD` starts the app.

**docker-compose.yml**
- Starts the app and all the tools together.
- `STUDENT` is the name that appears in the logs.
- `ports` lets me open each tool in the browser.
- `OTEL_EXPORTER_OTLP_ENDPOINT` is the address where the app sends its traces (Jaeger).
- `docker.sock` lets Alloy read the logs of the app container.

**.github/workflows/ci.yml**
- `on: push` runs the pipeline on every push.
- It has three jobs: `build`, `test` and `package`.
- `needs` makes them run in order. If the tests fail, the Docker image is not built.

**monitoring/prometheus.yml**
- `targets: ["app:5000"]` is the address of the app.
- `scrape_interval: 5s` collects the metrics every 5 seconds.

**monitoring/config.alloy**
- Finds the app container, reads its logs and sends them to Loki.

**monitoring/grafana**
- `datasources.yml` connects Grafana to Prometheus and Loki.
- `dashboards.yml` loads the dashboard file `notes-api.json`.

## Why these tools

- **Docker:** The app and the tools start with one command and run the same way on any computer.
- **GitHub Actions:** The code is already on GitHub, so it only needs one file. Jenkins needs its own server.
- **Prometheus and Grafana:** Prometheus collects the metrics and Grafana shows them as graphs. They work well together and need little setup.
- **Loki:** It is lighter than ELK, and its logs appear in the same Grafana as the metrics.
- **Jaeger with OpenTelemetry:** It shows how long each request took and which part was slow. It is the tracing tool in the list and runs in one container.

## Evidence

Dashboard:

![Grafana dashboard](docs/screenshots/grafana-dashboard.png)

Prometheus:

![Prometheus target](docs/screenshots/prometheus-target.png)

Log search:

![Loki log search](docs/screenshots/loki-log-search.png)

Trace of a slow request:

![Jaeger trace](docs/screenshots/jaeger-trace.png)

Pipeline:

![GitHub Actions pipeline](docs/screenshots/pipeline.jpeg)

## Problems and lessons learned

The traffic script was very slow at first, because every request to `localhost` took 2 seconds on Windows. Using `127.0.0.1` fixed it. Also, every error was logged twice, once by the app and once by Flask. Turning off the Flask logger fixed that. The lesson is to check the numbers in the tools, not only that the tools are running.
