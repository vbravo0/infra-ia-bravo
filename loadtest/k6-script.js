import http from "k6/http";
import { check, sleep } from "k6";
import { Trend } from "k6/metrics";

const latencyTfidf = new Trend("latency_tfidf", true);
const latencyLlm = new Trend("latency_llm", true);

const ENGINE = __ENV.ENGINE || "tfidf"; // "tfidf" o "llm"
const SLEEP = Number(__ENV.SLEEP || 0);
const VUS = __ENV.VUS ? Number(__ENV.VUS) : null;
const PEAK_VUS = Number(__ENV.PEAK_VUS || (ENGINE === "llm" ? 3 : 35));
const DURATION = __ENV.DURATION || (ENGINE === "llm" ? "1m" : "1m");
const MODEL_URL = __ENV.MODEL_URL || "http://model:8081";
const TIMEOUT = ENGINE === "llm" ? "60s" : "10s";

const scenarios = VUS
  ? {
      constant: {
        executor: "constant-vus",
        vus: VUS,
        duration: DURATION,
      },
    }
  : {
      ramp: {
        executor: "ramping-vus",
        startVUs: 1,
        stages: [
          { duration: "15s", target: Math.max(1, Math.round(PEAK_VUS / 2)) },
          { duration: DURATION, target: PEAK_VUS },
          { duration: "15s", target: 0 },
        ],
      },
    };

export const options = {
  scenarios,
  thresholds: {
    http_req_failed: ["rate<0.10"],
  },
};

const payload = JSON.stringify([
  {
    cve_id: "CVE-2024-HPA-TEST",
    description: "Buffer overflow vulnerability in authentication handler allows remote command execution and privilege escalation.",
    engine: ENGINE
  }
]);

export default function () {
  const start = new Date();
  const res = http.post(`${MODEL_URL}/predict`, payload, {
    headers: { "Content-Type": "application/json" },
    timeout: TIMEOUT,
  });
  const duration = new Date() - start;

  if (ENGINE === "llm") {
    latencyLlm.add(duration);
  } else {
    latencyTfidf.add(duration);
  }

  check(res, {
    "status 200": (r) => r.status === 200,
  });

  sleep(SLEEP);
}
