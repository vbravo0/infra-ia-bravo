# `loadtest/` -- Evaluación, Carga (`k6`) y Alertas

Scripts ejecutados dentro del clúster GKE contra `http://model:8081`.

## Archivos

- `eval_llm_1000.py`: Evalúa las 1.000 filas de `data/sample_1000.csv` contra `/predict` (`engine="llm"`) con `ThreadPoolExecutor` y calcula `Accuracy` y `Macro F1`.
- `k6-script.js` y `k6-job.yaml`: Escenario de rampa con HPA activo (hasta 35 VUs) y escenario de VUs constantes (`1, 2, 5, 10`).
- `run-matrix.sh`: Fija réplicas (`1, 3, 5` en `tfidf`; `1, 2, 3` en `llm`) y barre cada nivel de concurrencia (`1, 2, 5, 10` VUs), guardando resultados en `results_<engine>/`.
- `alert_tests.py`: Inyecta casos sobre `/predict` y `/feedback` para disparar las reglas de baja confianza (`< 0.50`), discrepancias de feedback (`> 2` en 2m) y ráfagas `CRITICAL` (`> 15` en 2m) en Grafana.
