import collections
import datetime
import json
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

counts = collections.Counter({200:0, 503:0})
bounds = [0.1, 0.5, 1.0, float("inf")]
buckets = collections.Counter()
seconds = 0.0
lock = threading.Lock()

def metrics():
    with lock:
        lines = ["# HELP shelf_http_requests_total Completed book requests",
                 "# TYPE shelf_http_requests_total counter"]
        for status, n in sorted(counts.items()):
            lines.append(f'shelf_http_requests_total{{route="/books",status="{status}"}} {n}')
        lines += ["# HELP shelf_http_duration_seconds Book response time",
                  "# TYPE shelf_http_duration_seconds histogram"]
        for bound in bounds:
            label = "+Inf" if bound == float("inf") else str(bound)
            lines.append(f'shelf_http_duration_seconds_bucket{{le="{label}"}} {buckets[bound]}')
        lines += [f"shelf_http_duration_seconds_count {sum(counts.values())}",
                  f"shelf_http_duration_seconds_sum {seconds:.6f}"]
        return "\n".join(lines) + "\n"

class Shelf(BaseHTTPRequestHandler):
    def send(self, status, body, mime, rid=None):
        data = body.encode()
        self.send_response(status)
        if rid:
            self.send_header("X-Request-ID", rid)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        global seconds
        dest = urlsplit(self.path)
        if dest.path == "/metrics":
            return self.send(200, metrics(), "text/plain; version=0.0.4; charset=utf-8")
        if dest.path != "/books":
            return self.send(404, "not found", "text/plain")
        start = time.perf_counter()
        rid = uuid.uuid4().hex
        status = 503 if dest.query == "mode=fail" else 200
        if dest.query == "mode=slow":
            time.sleep(.2)
        delay = time.perf_counter() - start
        event = {"time":datetime.datetime.now(datetime.timezone.utc).isoformat(),
                 "service":"shelf","route":"/books","status":status,
                 "elapsed_ms":round(1000*delay, 2),"request_id":rid}
        with lock:
            counts[status] += 1
            seconds += delay
            for bound in bounds:
                buckets[bound] += int(delay <= bound)
            with open("events.ndjson", "a", encoding="utf-8") as log:
                print(json.dumps(event), file=log)
        self.send(status, '{"error":"busy"}' if status == 503 else '{"books":[17]}',
                  "application/json", rid)

    def log_message(self, *args):
        pass

if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8871), Shelf).serve_forever()
