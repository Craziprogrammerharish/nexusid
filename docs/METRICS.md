# Metrics and measurement

FastAPI Instrumentator exposes standard HTTP metrics at `/metrics`, including request count, request duration and response-size metrics.

Prometheus UI: `http://localhost:9090`
Grafana: `http://localhost:3000` (local starter credentials are documented in Compose; change immediately).

## Baseline measurements
Record:
- API throughput (requests/second).
- p50, p95 and p99 request latency.
- HTTP 4xx/5xx rate.
- Login success/failure counts (also use Keycloak events for identity-level metrics).
- Active, expired and revoked application sessions (query PostgreSQL).
- PostgreSQL connections, CPU, memory, disk and query latency.
- Keycloak JVM heap, request latency, login failures and event counts.
- SMTP reset-email delivery success/failure.

## Example SQL
```sql
SELECT count(*) AS active_sessions
FROM app_sessions
WHERE revoked_at IS NULL AND expires_at > now();

SELECT event_type, outcome, count(*)
FROM audit_events
WHERE created_at > now() - interval '1 hour'
GROUP BY event_type, outcome;

SELECT percentile_cont(0.95) WITHIN GROUP (ORDER BY extract(epoch FROM (now() - created_at)))
FROM audit_events
WHERE event_type = 'login' AND outcome = 'success'
  AND created_at > now() - interval '1 day';
```

The last query measures age of successful login audit records, not login processing latency. Add explicit duration instrumentation before treating it as login latency.

## Load test example
Use k6 or Locust against `/api/protected` with an authenticated test session. Never run load tests against a public identity provider without authorization. Capture p50/p95/p99, throughput, errors and resource utilization. Set SLOs only after a baseline on target hardware.
