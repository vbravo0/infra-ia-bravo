import http from "k6/http";
import { check, sleep } from "k6";
import { Trend } from "k6/metrics";

const latencyTfidf = new Trend("latency_tfidf", true);

const SLEEP = Number(__ENV.SLEEP || 0.02);
const PEAK_VUS = Number(__ENV.PEAK_VUS || 35);
const MODEL_URL = __ENV.MODEL_URL || "http://model:8081";

export const options = {
  scenarios: {
    ramp: {
      executor: "ramping-vus",
      startVUs: 2,
      stages: [
        { duration: "20s", target: 15 },
        { duration: "1m", target: PEAK_VUS }, // Carga sostenida para reventar el 60% CPU
        { duration: "20s", target: 0 },
      ],
    },
  },
  thresholds: {
    http_req_failed: ["rate<0.05"],
  },
};

const payload = JSON.stringify([
  {
    cve_id: "CVE-2024-HPA-TEST",
    description: "Buffer overflow vulnerability in authentication handler allows remote command execution and privilege escalation.",
    engine: "tfidf"
  }
]);

export default function () {
  const start = new Date();
  const res = http.post(`${MODEL_URL}/predict`, payload, {
    headers: { "Content-Type": "application/json" },
    timeout: "10s",
  });
  const duration = new Date() - start;
  latencyTfidf.add(duration);

  check(res, {
    "status 200": (r) => r.status === 200,
  });

  sleep(SLEEP);
}
