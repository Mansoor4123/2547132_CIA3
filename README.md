# End-to-End DevOps Mini Project — CI/CD + Kubernetes + Monitoring

A Python Flask REST service is **tested and containerised by a CI pipeline**, **deployed to Kubernetes by a CD pipeline**, and **monitored with Prometheus + Grafana**, with alert rules.

## Architecture

```
 Developer ──git push──▶ GitHub ──▶ GitHub Actions
                                      │
             ┌────────────────────────┼─────────────────────────────┐
             │ 1. CI: flake8 + pytest │ 2. CI: docker build & push  │ 3. CD: deploy to kind cluster
             │                        │    → ghcr.io                │    kubectl apply / rollout / smoke test
             └────────────────────────┴─────────────────────────────┘
                                                                    ▼
        ┌──────────────────────── Kubernetes cluster (kind) ────────────────────────┐
        │  ns devops-app:  Deployment (3 replicas, probes, limits) → Service :30080   │
        │                  HPA (3–6 pods @70% CPU)                                    │
        │                  ServiceMonitor ──scrapes /metrics──┐                       │
        │                  PrometheusRule (alerts)            ▼                       │
        │  ns monitoring:  Prometheus :30090 ──▶ Grafana :30030  + Alertmanager       │
        └────────────────────────────────────────────────────────────────────────────┘
```

| Layer | Tool | Files |
|---|---|---|
| Application | Python 3.11, Flask, prometheus-client, gunicorn | `app/app.py` |
| Testing / lint | pytest, flake8 | `app/test_app.py` |
| Containerisation | Docker (non-root, healthcheck) | `Dockerfile`, `.dockerignore` |
| CI/CD | GitHub Actions, GHCR | `.github/workflows/ci-cd.yml` |
| Orchestration | Kubernetes (kind), HPA, rolling updates | `kind-config.yaml`, `k8s/*.yaml` |
| Monitoring | kube-prometheus-stack (Prometheus, Grafana, Alertmanager) | `monitoring/values.yaml`, `monitoring/grafana-dashboard.yaml`, `k8s/servicemonitor.yaml`, `k8s/prometheusrule.yaml` |

### App endpoints
| Endpoint | Purpose |
|---|---|
| `GET /` | Hello message, version and pod name (shows load-balancing across pods) |
| `GET /health` | Liveness/readiness probe |
| `GET/POST /api/items` | Simple CRUD API |
| `GET /api/slow` | Random 50–500 ms latency (for latency graphs) |
| `GET /metrics` | Prometheus metrics: `app_requests_total`, `app_request_latency_seconds`, `app_items_total` |

## Prerequisites
Docker Desktop (running), `kind`, `kubectl`, `helm`, `git`, Python 3.11.
On a Mac: `brew install kind kubectl helm`

## Step-by-step

### Step 1: Run the tests locally (CI stage)
```bash
python3 -m venv .venv
.venv/bin/pip install -r app/requirements.txt
.venv/bin/flake8 app --max-line-length=120
cd app && ../.venv/bin/pytest -v && cd ..
```
📸 `screenshots/01-pytest.png`

### Step 2: Bring up the cluster, monitoring and app (one command)
```bash
./scripts/setup.sh
```
What it does:
1. Creates a kind cluster `devops-mini` with NodePorts 30080/30090/30030 mapped to localhost
2. Installs metrics-server (for `kubectl top` and the HPA)
3. Installs Prometheus + Grafana + Alertmanager via Helm (`kube-prometheus-stack`)
4. Builds the Docker image and loads it into kind
5. Applies `k8s/` (namespace, deployment, service, HPA, ServiceMonitor, PrometheusRule) and waits for the rollout

📸 `03-docker-kind.png`, `04-k8s-resources.png`, `05-monitoring-stack.png`

### Step 3: Verify the app
```bash
curl localhost:30080/            # run it a few times: the pod name changes (load balancing)
curl localhost:30080/api/items
curl localhost:30080/metrics
kubectl top pods -n devops-app
```
📸 `06-app-endpoints.png`, `07-top.png`, `08-app-browser.png`, `09-app-api-items.png`

### Step 4: Generate traffic for the dashboards
```bash
./scripts/load-test.sh 300      # 5 minutes of mixed 200/201/400/404 traffic
```

### Step 5: Monitoring
| UI | URL | Login |
|---|---|---|
| App | http://localhost:30080 | – |
| Prometheus | http://localhost:30090 | – |
| Grafana | http://localhost:30030 | admin / admin123 |

- Prometheus → **Status → Target health**: the 3 `devops-app` pods are `UP` 📸 `10-prometheus-targets.png`
- Prometheus → **Query**: `sum(rate(app_requests_total[1m])) by (path)` 📸 `11-prometheus-query.png`
- Prometheus → **Alerts**: the custom rules `DevopsAppDown`, `DevopsAppHighErrorRate` and `DevopsAppHighLatency` 📸 `12-prometheus-alerts.png`
- Grafana → **Dashboards → DevOps Mini Project - App Dashboard** (provisioned automatically from a ConfigMap) 📸 `13-grafana-app-dashboard.png`
- Grafana → built-in Kubernetes dashboards 📸 `14-…`, `15-grafana-k8s-namespace.png`

### Step 6: Rolling update (CD on the cluster)
Change something (e.g. the message in `app/app.py`), then:
```bash
docker build -t devops-mini-app:latest .
kind load docker-image devops-mini-app:latest --name devops-mini
kubectl -n devops-app rollout restart deploy/devops-app
kubectl -n devops-app rollout status deploy/devops-app
kubectl -n devops-app rollout history deploy/devops-app
```
`maxUnavailable: 0` means there is no downtime. 📸 `16-rolling-update.png`
To roll back: `kubectl -n devops-app rollout undo deploy/devops-app`

### Step 7: CI/CD on GitHub Actions
1. Create an **empty public repo** on GitHub (e.g. `devops-mini-project`).
2. Push this folder:
   ```bash
   git remote add origin https://github.com/<your-username>/devops-mini-project.git
   git branch -M main
   git push -u origin main
   ```
3. Open the repo's **Actions** tab and watch **CI/CD Pipeline**:
   - `Lint & Test`: flake8 + pytest
   - `Build & Push Image`: builds the image and pushes it to `ghcr.io/<you>/devops-mini-app:<sha>` (uses the built-in `GITHUB_TOKEN`, so no secrets to set up)
   - `Deploy to Kubernetes`: creates a kind cluster on the runner, deploys the new image, waits for the rollout and smoke-tests `/health`, `/` and `/metrics`
4. Take screenshots: the workflow graph (all 3 jobs green), the log of each job, and the package under your profile → **Packages**.
5. Demo: change something, commit, push, and the pipeline runs again automatically.

> If the push to GHCR fails with `permission_denied`, go to repo **Settings → Actions → General → Workflow permissions** and select **Read and write permissions**.

### Step 8: Cleanup
```bash
./scripts/teardown.sh
```

## Retaking screenshots
With the stack running and the load test running for a couple of minutes:
```bash
.venv/bin/pip install playwright
.venv/bin/python scripts/take_screenshots.py
```
