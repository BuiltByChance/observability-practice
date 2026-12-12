from urllib.request import urlopen
from urllib.error import HTTPError
import json
from pathlib import Path

base = "http://127.0.0.1:8871"
first = urlopen(base + "/metrics", timeout=3).read().decode()

def sample(text, label):
    return int(next(s.split(" ")[-1] for s in text.splitlines() if s.startswith(label+" ")))

ids = []
for q, expected in [("",200), ("?mode=slow",200), ("?mode=fail",503), ("",200)]:
    try:
        res = urlopen(base + "/books" + q, timeout=3)
    except HTTPError as ex:
        res = ex
    with res:
        assert res.status == expected
        rid = res.headers["X-Request-ID"]
        ids.append(rid)
        print(res.status, rid)
last = urlopen(base + "/metrics", timeout=3).read().decode()
for status, delta in [(200,3),(503,1)]:
    label = f'shelf_http_requests_total{{route="/books",status="{status}"}}'
    assert sample(last, label) - sample(first, label) == delta
events = [json.loads(line) for line in Path("events.ndjson").read_text().splitlines()]
seen = {e["request_id"]: e for e in events if e["request_id"] in ids}
assert len(seen) == 4 and seen[ids[2]]["status"] == 503
assert seen[ids[1]]["elapsed_ms"] >= 180
print("4 requests, 1 failure, slow id", ids[1])
