import os
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

NOTES = ["alpha", "beta", "gamma"]

REQUESTS = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "route", "code"]
)

DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "route"]
)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        start = time.time()
        route = self.path if self.path in ("/", "/healthz", "/notes", "/metrics") else "unmatched"

        if self.path == "/metrics":
            body = generate_latest()
            self.send_response(200)
            self.send_header("Content-Type", CONTENT_TYPE_LATEST)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == "/healthz":
            code, body = 200, b"ok"
        elif self.path == "/":
            code, body = 200, b"notes service"
        elif self.path == "/notes":
            code, body = 200, str(len(NOTES)).encode()
        else:
            code, body = 404, b"not found"

        REQUESTS.labels("GET", route, str(code)).inc()
        DURATION.labels("GET", route).observe(time.time() - start)

        self.send_response(code)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def make_server(port):
    return HTTPServer(("0.0.0.0", port), Handler)


if __name__ == "__main__":
    make_server(int(os.environ.get("PORT", "8080"))).serve_forever()
