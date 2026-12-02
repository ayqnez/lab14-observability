# Lab 14 — Observability

This is the Docker Compose version of DevOps Assignment 6. A Flask order service emits RED metrics and structured JSON logs. Prometheus evaluates three recording rules and three alerts. Alertmanager groups and routes alerts to a local webhook. Grafana reads metrics from Prometheus and logs from Loki; Alloy sends the logs for this Compose project to Loki.

## Start the lab

Use Docker with Compose v2 and run commands from this directory. Create a local Grafana password once. This Python command creates the ignored file and refuses to overwrite an existing one.

```bash
python -c "import secrets; f=open('.env','x',encoding='ascii'); print('GRAFANA_PASSWORD='+secrets.token_hex(24),file=f); f.close()"
docker compose up -d --build
docker compose ps
docker compose exec -T prometheus promtool check rules /etc/prometheus/rules.yml
```

Use the local `.env` password with the Grafana account `admin`. The published ports bind to loopback. Keep the default Compose project name, `devops6-kassen`, because the Alloy discovery filter selects its containers by that label.

| Service | Local address |
| --- | --- |
| Orders, health, raw metrics | http://127.0.0.1:28201 |
| Prometheus | http://127.0.0.1:28290 |
| Alertmanager | http://127.0.0.1:28293 |
| Grafana | http://127.0.0.1:28230 |
| Loki | http://127.0.0.1:28231 |
| Alloy | http://127.0.0.1:28245 |
| Webhook | `docker compose logs --since 10m webhook` |

## Reproduce the exercise

1. Request `/api/orders`, inspect the response's `X-Request-ID`, then open `/metrics`. Visit Target health in Prometheus and open **lab14 — RED** in Grafana. Both Grafana data sources and the dashboard are provisioned from the files in this repo.
2. Keep a small stream of orders on the local app while testing thresholds. This Bash example runs for at most 1,800 requests. Stop it with Ctrl+C once the drills finish.

   ```bash
   for i in $(seq 1 1800); do curl -s --max-time 3 -o /dev/null http://127.0.0.1:28201/api/orders; sleep 0.1; done
   ```

3. In a second terminal, inject the classroom error condition with `curl -s -X POST 'http://127.0.0.1:28201/chaos?error_rate=0.1'`. Watch the rule go pending, then firing, and inspect the webhook. Reset `error_rate=0` and wait for resolution. Repeat with `slow_ms=600` and reset `slow_ms=0`. The error and latency conditions must hold for one minute.
4. Run `docker compose stop lab14-app` to test **AppDown**. Check the Prometheus target, Alertmanager and the webhook, then run `docker compose start lab14-app`. For a planned maintenance test, add a 15-minute silence that matches only AppDown, repeat the stop/start and expire the silence after the target recovers.
5. Search Loki with `{service="lab14-app"} | json | status >= 500`. Copy the request ID from a matching row and search `{service="lab14-app"} |= "<request_id>"` to see the application error and its HTTP summary.
6. Stop sample traffic. To remove this lab's data and services, run `docker compose down -v`. The local Grafana password file remains outside Git.

## Files used during an incident

- [Dashboard JSON](dashboards/lab14.json) — rate, error ratio, latency, service availability, error logs and p95 by route.
- [Recording and alerting rules](monitoring/rules.yml) and [routing configuration](monitoring/alertmanager.yml).
- [High error rate and latency runbook](runbooks/high-error-rate.md) and [app down runbook](runbooks/app-down.md).
