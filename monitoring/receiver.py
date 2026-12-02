"""Print one Alertmanager notification per incoming alert."""
import json
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer


class Hook(BaseHTTPRequestHandler):
    def do_POST(self):
        size = int(self.headers.get("Content-Length", "0"))
        if not 0 < size <= 262144:
            self.send_error(413)
            return
        try:
            body = json.loads(self.rfile.read(size))
            for alert in body["alerts"]:
                labels = alert["labels"]
                status = alert["status"].upper()
                ts = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
                print(f"{ts} [{status}] {labels['alertname']} severity={labels.get('severity', '')} "
                      f"{alert.get('annotations', {}).get('summary', '')}", flush=True)
        except (ValueError, KeyError, TypeError):
            self.send_error(400)
            return
        self.send_response(200)
        self.end_headers()

    def log_message(self, *args):
        pass


HTTPServer(("0.0.0.0", 8080), Hook).serve_forever()
