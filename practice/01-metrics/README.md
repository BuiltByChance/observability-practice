# 01　从四次书目请求看出错误、慢响应和抓取中断

[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-01)　·　[下一章 →](../02-grafana/README.md)

**验收目标**　能给服务设计低基数指标，写 PromQL，区分服务失败和监控采集失败，并测试告警何时应该触发。

**实测**　Python HTTP 服务、Prometheus 与 promtool 3.17.0。真实抓取指标，检查一次慢请求、一次 503、告警进入与低流量抑制

<details>
<summary>本章文件 · 6 份</summary>

- [.gitignore](.gitignore)
- [prometheus.yml](prometheus.yml)
- [rules.test.yml](rules.test.yml)
- [rules.yml](rules.yml)
- [shelf.py](shelf.py)
- [traffic.py](traffic.py)

</details>

<a id="learn-c0504"></a><a id="learn-c0505"></a><a id="learn-c0506"></a>

**先读懂这一步**　[监控](../../learn/monitoring.md)　·　[可观测性](../../learn/observability.md)　·　[Prometheus](../../learn/prometheus.md)

<details>
<summary>先修回顾与原始资料 · 监控 / 可观测性 / Prometheus</summary>

**监控（Monitoring）**　持续收集并检查系统行为，围绕已知风险设置指标、阈值与告警。关注用户是否能完成操作，以及故障持续多久。

[sre.google](https://sre.google/sre-book/monitoring-distributed-systems/)　·　[独立练习](#try-c0504)

**可观测性（Observability）**　通过系统对外产生的信号推断内部行为。指标展示范围，日志记录事件细节，追踪连接同一次请求经过的服务和耗时。

[opentelemetry.io](https://opentelemetry.io/docs/concepts/observability-primer/)　·　[独立练习](#try-c0505)

**Prometheus**　按指标名和标签组织时间序列，常通过定期抓取端点采样，使用 PromQL 查询、聚合与生成告警规则。

[prometheus.io · 1](https://prometheus.io/docs/introduction/overview/)　·　[prometheus.io · 2](https://prometheus.io/docs/practices/naming/)　·　[独立练习](#try-c0506)

</details>

## 启动一个能追查的服务

有人说「书目页不稳定」。监控可以用已知阈值判断故障是否正在发生。想进一步回答「最慢的和失败的是同一个请求吗」，还需要能追查原始上下文。这里把聚合数据放进指标，把一次调用的 request_id 写进日志和响应头。请求编号取值太多，不能拿它做 Prometheus 标签。

使用 Python 3.11+，在空目录的本章源码中运行 `python shelf.py`。另开一个终端测试 `curl http://127.0.0.1:8871/metrics`，应看到两个状态码时间序列都从 0 起。先不要制造流量。

**[shelf.py](shelf.py)**

```python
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
```

这是一个用于学习暴露格式的简化实现。锁保证同一次请求更新计数器与桶时不会被交错读取。这里的处理时间止于应用完成模拟工作，未包括日志写入、网络传输和浏览器解析。实际系统优先使用成熟客户端库，并将日志输出与请求路径合理解耦。

## 接入 Prometheus

从 [官方发布页](https://prometheus.io/download/) 获取 prometheus 与 promtool，放入 PATH。从本章目录执行。

**[prometheus.yml](prometheus.yml)**

```yaml
global:
  scrape_interval: 2s
  evaluation_interval: 5s
rule_files: ["rules.yml"]
scrape_configs:
  - job_name: shelf
    static_configs:
      - targets: ["127.0.0.1:8871"]
```

```sh
promtool check config prometheus.yml
promtool test rules rules.test.yml
curl -fsS http://127.0.0.1:8871/metrics | promtool check metrics
prometheus --config.file=prometheus.yml --storage.tsdb.path=prom-data --web.listen-address=127.0.0.1:9090
```

打开 [本机查询页](http://127.0.0.1:9090/)，执行 `up{job="shelf"}`。看到 1 后多等两次抓取，在本章目录的第三个终端执行 `python traffic.py`。脚本生成正常、慢速、失败、正常四个请求，核对指标增量和同一目录生成的 events.ndjson。

**[traffic.py](traffic.py)**

```python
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
```

## 按问题写查询

| 问题 | PromQL | 怎样读 |
| --- | --- | --- |
| 采集端能拿到指标吗 | `up{job="shelf"}` | 1 表示抓取成功，接口仍可能返回 503 |
| 这次进程累计有多少响应 | `shelf_http_requests_total{job="shelf"}` | 首轮在新服务上分别为 3 和 1，重启可能归零 |
| 每秒每种状态有多少次 | `sum by (status) (rate(shelf_http_requests_total{job="shelf"}[1m]))` | 先按序列求速率，再聚合，让重置得到正确处理 |
| 哪个处理时间覆盖约 95% | `histogram_quantile(0.95, sum by (le) (rate(shelf_http_duration_seconds_bucket{job="shelf"}[1m])))` | 经典直方图必须保留桶上界 le。结果按桶估算，单位秒 |

如果流量集中在两次抓取之间，下一次抓取后才能看见。样本不够时 rate 没有值，窗口内无流量时错误率分母为零。无数据和零错误不能混为一谈。样本很少时桶估算会偏粗。这里四次里最慢约 0.2 秒，分桶后的 P95 估算可能为 0.42 秒，不能把它写成某一次请求的实测延迟。

## 为告警写正例和反例

**[rules.yml](rules.yml)**

```yaml
groups:
  - name: shelf
    rules:
      - alert: ShelfErrorShare
        expr: |
          (
            sum by (job) (rate(shelf_http_requests_total{job="shelf",status=~"5.."}[1m]))
            /
            sum by (job) (rate(shelf_http_requests_total{job="shelf"}[1m]))
          ) > 0.10
          and on (job)
          sum by (job) (increase(shelf_http_requests_total{job="shelf"}[1m])) >= 20
        for: 30s
        labels:
          severity: warning
        annotations:
          summary: "Shelf has a sustained 5xx share above 10%"
```

分子按 job 统计 5xx 速率，分母按相同维度统计所有响应。`and on(job)` 要求一分钟内估计请求增量至少 20。条件连续成立 30 秒才从 pending 进入 firing。阈值只为本题设计。一次四请求的样本即使失败占 25% 也不会触发。

**[rules.test.yml](rules.test.yml)**

```yaml
rule_files: [rules.yml]
evaluation_interval: 10s
tests:
  - name: sustained failures
    interval: 10s
    input_series:
      - series: 'shelf_http_requests_total{job="shelf",status="200"}'
        values: '0+8x15'
      - series: 'shelf_http_requests_total{job="shelf",status="503"}'
        values: '0+2x15'
    alert_rule_test:
      - eval_time: 20s
        alertname: ShelfErrorShare
        exp_alerts: []
      - eval_time: 90s
        alertname: ShelfErrorShare
        exp_alerts:
          - exp_labels:
              job: shelf
              severity: warning
            exp_annotations:
              summary: "Shelf has a sustained 5xx share above 10%"
  - name: too little traffic
    interval: 10s
    input_series:
      - series: 'shelf_http_requests_total{job="shelf",status="503"}'
        values: '0+1x15'
    alert_rule_test:
      - eval_time: 90s
        alertname: ShelfErrorShare
        exp_alerts: []
  - name: healthy
    interval: 10s
    input_series:
      - series: 'shelf_http_requests_total{job="shelf",status="200"}'
        values: '0+99x15'
      - series: 'shelf_http_requests_total{job="shelf",status="503"}'
        values: '0+1x15'
    alert_rule_test:
      - eval_time: 90s
        alertname: ShelfErrorShare
        exp_alerts: []
```

测试里每个位置相隔 10 秒，`0+8x15` 表示从 0 开始，后续每步再加 8，共追加 15 次。20 秒时不应已经告警，90 秒时持续 20% 失败的样本应该告警。低流量即使全失败也被量级条件拦下。另一组只有 1% 失败。实测测试均通过。这里只验证规则，未配置通知渠道。

**独立验收**　保留 Prometheus，先停掉 shelf.py。观察 up 变为 0。随后恢复服务并主动调用失败路径，这次 up 应为 1，503 计数却上升。为前一种故障另写一条抓取告警。为连续两个健康窗口增加恢复断言。真实系统还应设计低流量关键操作的独立检查，不能让最小流量条件遮蔽所有故障。

[官方入门](https://prometheus.io/docs/prometheus/latest/getting_started/) · [PromQL 函数](https://prometheus.io/docs/prometheus/latest/querying/functions/) · [规则的单元测试](https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-c0504"></a>

### 监控（Monitoring）

让服务先返回一次 503，再停止采集目标。如何在监控中区分两种异常？

<details>
<summary>核对做法与结果</summary>

对照业务响应码计数和 up。503 发生时 /metrics 仍可正常抓取，停止服务后 up 变为 0。没有流量与没有采集样本也要分别标记，不能都显示为零错误。

[回看讲解](#learn-c0504)

</details>

<a id="try-c0505"></a>

### 可观测性（Observability）

要回答「最慢请求是否就是失败请求」，只看错误率和 P95 够吗？

<details>
<summary>核对做法与结果</summary>

指标指示异常程度，按请求 ID 关联日志，再分别按耗时排序与按状态过滤。本例最慢是 lab-b，失败是 lab-c。把高基数请求号放进日志，避免给每个请求各建指标时间序列。

[回看讲解](#learn-c0505)

</details>

<a id="try-c0506"></a>

### Prometheus

给 Prometheus 规则添两个样本。一组低流量全部失败，一组持续高比例失败。

<details>
<summary>核对做法与结果</summary>

用 promtool check rules 和 promtool test rules 验证。前者受最小请求量抑制，后者需要满足整个 for 时间才触发。对计数器先 rate 再聚合，并另设采集失败的检查。

[回看讲解](#learn-c0506)

</details>

---

[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-01)　·　[下一章 →](../02-grafana/README.md)
