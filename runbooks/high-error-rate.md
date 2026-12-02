# HighErrorRate

The share of HTTP 5xx responses exceeded 2% for one minute while the service handled more than 0.5 requests/s. Orders may fail even when the app is up. This is a page for the application owner.

1. Open the **lab14 — RED** dashboard. Check request rate, the error ratio and the app target. In Prometheus, run `job:http_errors:ratio_rate1m{job="lab14-app"}` and `job:http_requests:rate1m{job="lab14-app"}` at the incident time. A low-traffic sample can exaggerate the apparent error rate.
2. In Grafana Explore, select Loki. Run `{service="lab14-app"} | json | status >= 500`. Copy one failing request's ID and search `{service="lab14-app"} |= "<request_id>"`. Read the error and request summary together.
3. For the classroom error drill, reset the local setting with `curl -sS -X POST "http://127.0.0.1:28201/chaos?error_rate=0"`. For an unplanned incident, review the most recent configuration or release and its dependency errors before choosing a rollback.
4. Keep sample traffic running. Verify successful orders, a ratio below the threshold and the resolved notification in `docker compose logs --since 5m webhook`. A healthy Prometheus scrape alone does not prove that orders succeed. If 5xx responses persist, escalate to the application owner and the owner of the dependency named in the correlated logs. Share the time window, route and request ID.

## Latency

`HighLatencyP95` is a ticket when the recorded p95 stays above 0.5 s for one minute. Inspect **p95 by route**, then query `{service="lab14-app"} | json | duration_ms > 500` in Loki. Compare the slow route with the error ratio. During the classroom latency drill, run `curl -sS -X POST "http://127.0.0.1:28201/chaos?slow_ms=0"`. Verify that new requests complete quickly, the rolling p95 falls and the webhook receives a resolved notification. Escalate persistent slowness to the service owner with both the metrics and a slow request ID.
