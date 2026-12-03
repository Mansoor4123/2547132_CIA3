#!/usr/bin/env bash
# One-shot local setup: kind cluster -> monitoring stack -> build image -> deploy app
set -euo pipefail
cd "$(dirname "$0")/.."

CLUSTER=devops-mini
IMAGE=devops-mini-app:latest

echo "==> 1. Creating kind cluster"
kind get clusters | grep -q "^${CLUSTER}$" || kind create cluster --config kind-config.yaml

echo "==> 2. Installing metrics-server (for kubectl top / HPA)"
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
kubectl -n kube-system patch deployment metrics-server --type=json \
  -p='[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]' || true

echo "==> 3. Installing Prometheus + Grafana (kube-prometheus-stack)"
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts >/dev/null
helm repo update >/dev/null
helm upgrade --install monitoring prometheus-community/kube-prometheus-stack \
  -n monitoring --create-namespace -f monitoring/values.yaml --wait --timeout 10m
kubectl apply -f monitoring/grafana-dashboard.yaml

echo "==> 4. Building and loading app image"
docker build -t "$IMAGE" .
kind load docker-image "$IMAGE" --name "$CLUSTER"

echo "==> 5. Deploying app"
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/
kubectl -n devops-app rollout restart deployment/devops-app
kubectl -n devops-app rollout status deployment/devops-app --timeout=180s

echo
echo "App:        http://localhost:30080"
echo "Prometheus: http://localhost:30090"
echo "Grafana:    http://localhost:30030   (admin / admin123)"
