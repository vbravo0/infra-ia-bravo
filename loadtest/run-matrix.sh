#!/usr/bin/env bash
set -euo pipefail

# Uso:
#   ./loadtest/run-matrix.sh tfidf   -> replicas: 1 3 5, vus: 1 2 5 10, duration: 30s
#   ./loadtest/run-matrix.sh llm     -> replicas: 1 2 3, vus: 1 2 5 10, duration: 30s

ENGINE="${1:-tfidf}"
DURATION="${DURATION:-30s}"
OUT_DIR="loadtest/results_${ENGINE}"
mkdir -p "$OUT_DIR"

if [ "$ENGINE" = "llm" ]; then
  if [ "$(kubectl exec deploy/ollama -- ollama list 2>/dev/null | wc -l)" -le 1 ]; then
    echo "ERROR: Ollama no tiene ningun modelo cargado. Ejecuta 'kubectl exec deploy/ollama -- ollama pull <modelo>' primero."
    exit 1
  fi
  REPLICAS_LIST=(1 2 3)
else
  REPLICAS_LIST=(1 3 5)
fi
VUS_LIST=(1 2 5 10)

echo "=== Actualizando ConfigMap k6-script ==="
kubectl create configmap k6-script \
  --from-file=k6-script.js=loadtest/k6-script.js \
  --dry-run=client -o yaml | kubectl apply -f -

SUMMARY_FILE="${OUT_DIR}/summary.txt"
: > "$SUMMARY_FILE"

for REP in "${REPLICAS_LIST[@]}"; do
  echo ""
  echo ">>> Fijando HPA y Deployment model a ${REP} replicas..."
  kubectl patch hpa model -p "{\"spec\":{\"minReplicas\":${REP},\"maxReplicas\":${REP}}}"
  kubectl scale deploy/model --replicas="${REP}"
  kubectl rollout status deploy/model --timeout=180s
  sleep 5

  for VUS in "${VUS_LIST[@]}"; do
    JOB_NAME="k6-${ENGINE}-r${REP}-v${VUS}"
    LOG_FILE="${OUT_DIR}/${JOB_NAME}.log"
    echo "--- Corriendo ${JOB_NAME} (engine=${ENGINE}, replicas=${REP}, vus=${VUS}, duration=${DURATION}) ---"

    kubectl delete job "${JOB_NAME}" --ignore-not-found >/dev/null 2>&1 || true

    cat <<EOF | kubectl apply -f - >/dev/null
apiVersion: batch/v1
kind: Job
metadata:
  name: ${JOB_NAME}
spec:
  backoffLimit: 0
  ttlSecondsAfterFinished: 120
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: k6
          image: grafana/k6:latest
          args: ["run", "/scripts/k6-script.js"]
          env:
            - name: ENGINE
              value: "${ENGINE}"
            - name: VUS
              value: "${VUS}"
            - name: DURATION
              value: "${DURATION}"
            - name: MODEL_URL
              value: "http://model:8081"
          volumeMounts:
            - name: script
              mountPath: /scripts
      volumes:
        - name: script
          configMap:
            name: k6-script
EOF

    kubectl wait --for=condition=complete "job/${JOB_NAME}" --timeout=300s || true
    kubectl logs "job/${JOB_NAME}" > "${LOG_FILE}" 2>&1 || true
    kubectl delete job "${JOB_NAME}" --ignore-not-found >/dev/null 2>&1 || true

    {
      echo "=== ${JOB_NAME} ==="
      grep -E "http_req_duration|http_req_failed|http_reqs|checks" "${LOG_FILE}" || true
    } | tee -a "$SUMMARY_FILE"
    sleep 10
  done
done

echo ""
echo "=== Restaurando HPA a min=2, max=8 ==="
kubectl patch hpa model -p '{"spec":{"minReplicas":2,"maxReplicas":8}}'
echo "Listo. Resumen guardado en ${SUMMARY_FILE}"
