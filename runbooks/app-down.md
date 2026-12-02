# AppDown

Prometheus has failed to scrape the application, or the target has disappeared, for 30 seconds. Users may be unable to place orders. Check the serving path and the monitoring path before restarting anything.

1. In Prometheus **Status → Target health**, inspect the target and its last scrape error. Run `up{job="lab14-app"}`; if the result is empty, also try `absent(up{job="lab14-app"})`. Check the actual service with `curl -sS -i http://127.0.0.1:28201/healthz` and `curl -sS -i http://127.0.0.1:28201/api/orders`.
2. From the project directory, run `docker compose ps -a lab14-app` and `docker compose logs --since 5m lab14-app`. A responding app with a failed scrape points to monitoring configuration or container networking. Inspect the job target and the app's internal port 8000.
3. If the classroom drill stopped the service, run `docker compose start lab14-app`. Check that orders return 200, then verify the target is UP and `docker compose logs --since 5m webhook` contains the resolved notification. Allow time for the next scrape and Alertmanager group update.
4. While AppDown fires, Alertmanager can inhibit HighErrorRate and HighLatencyP95. A maintenance silence also suppresses delivery. Check both before diagnosing a missing notification. Escalate an unrecovered application to the service owner; involve the platform operator if the engine, network or scraper is failing.
