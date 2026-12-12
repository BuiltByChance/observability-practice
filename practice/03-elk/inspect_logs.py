import json
import sys
from urllib.request import Request, urlopen

def call(method, path, body=None, port=9200):
    data = None if body is None else json.dumps(body).encode()
    req = Request(f"http://127.0.0.1:{port}" + path, method=method, data=data,
                  headers={"Content-Type":"application/json", "kbn-xsrf":"study"})
    with urlopen(req, timeout=60) as response:
        return json.load(response)

if len(sys.argv) != 3 or sys.argv[1] not in ("create","verify","view") or sys.argv[2] not in ("elk","fluent"):
    raise SystemExit("python inspect_logs.py create|verify|view elk|fluent")
action, mode = sys.argv[1:]
index = f"shelf-{mode}-lab"
pipeline = {"elk":"logstash", "fluent":"fluentd"}[mode]

if action == "create":
    fields = {key:{"type":"keyword"} for key in ["service","route","request_id","pipeline"]}
    fields.update({"status":{"type":"integer"},"elapsed_ms":{"type":"float"},
                   "@timestamp":{"type":"date"},"time":{"type":"date"}})
    result = call("PUT", "/" + index, {
        "settings":{"number_of_shards":1,"number_of_replicas":0},
        "mappings":{"dynamic":"strict","properties":fields}})
    print(index, "created", result["acknowledged"])
elif action == "view":
    result = call("POST", "/api/data_views/data_view", {
        "data_view":{"title":index,"name":index}}, 5601)
    assert result["data_view"]["title"] == index
    print("Kibana view", result["data_view"]["title"])
else:
    call("POST", "/" + index + "/_refresh")
    query = {"size":10, "query":{"term":{"pipeline":pipeline}},
             "sort":[{"elapsed_ms":"desc"}],
             "aggs":{"codes":{"terms":{"field":"status"}}}}
    result = call("POST", "/" + index + "/_search", query)
    hits = result["hits"]["hits"]
    codes = {b["key"]:b["doc_count"] for b in result["aggregations"]["codes"]["buckets"]}
    slowest = hits[0]["_source"]["request_id"] if hits else None
    failed = [v["_id"] for v in hits if v["_source"]["status"] >= 500]
    print(index, codes, "slowest", slowest, "failed", failed)
    assert codes == {200:3,503:1} and slowest == "lab-b" and failed == ["lab-c"]
    assert result["hits"]["total"]["value"] == 4
