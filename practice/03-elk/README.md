# 03　ELK 把散落日志变成能按请求编号调查的索引

[← 上一章](../02-grafana/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-03)　·　[下一章 →](../04-fluentd/README.md)

**验收目标**　能搭建单机采集链路，显式声明字段，查询最慢和失败的请求，在 Kibana 中按请求编号定位。

**实测**　Elasticsearch、Logstash、Kibana 均为 9.5.7。实际导入、聚合、排序，用 Kibana API 建数据视图。界面步骤供手动复现

<details>
<summary>本章文件 · 4 份</summary>

- [events.ndjson](events.ndjson)
- [inspect_logs.py](inspect_logs.py)
- [kibana.yml](kibana.yml)
- [shelf.conf](shelf.conf)

</details>

<a id="learn-c0508"></a><a id="learn-c0509"></a><a id="learn-c0510"></a><a id="learn-c0511"></a><a id="learn-c0512"></a>

**先读懂这一步**　[日志聚合](../../learn/log-aggregation.md)　·　[ELK Stack](../../learn/elk-stack.md)　·　[Elasticsearch 日志索引](../../learn/elasticsearch-logs.md)　·　[Logstash](../../learn/logstash.md)　·　[Kibana](../../learn/kibana.md)

<details>
<summary>先修回顾与原始资料 · 日志聚合 / ELK Stack / Elasticsearch 日志索引 / Logstash / Kibana</summary>

**日志聚合（Log Aggregation）**　从不同主机与容器集中收集事件，统一字段、时间和来源，再存入可查询的系统。查询不再依赖原始机器一直存在。

[Kubernetes 文档](https://kubernetes.io/docs/concepts/cluster-administration/logging/)　·　[独立练习](#try-c0508)

**ELK Stack**　经典组合包括 Elasticsearch、Logstash、Kibana。常见流向为 Logstash 接入和处理事件，Elasticsearch 存储索引，Kibana 查询展示。

[elastic.co](https://www.elastic.co/docs/get-started/the-stack)　·　[独立练习](#try-c0509)

**Elasticsearch 日志索引**　把结构化事件作为文档建立索引，字段映射决定可执行的搜索、排序与聚合方式。时间序列日志也可组织为数据流。

[elastic.co](https://www.elastic.co/docs/manage-data/data-store/mapping)　·　[独立练习](#try-c0510)

**Logstash**　事件管道通常由输入、过滤和输出组成，可从多种来源读取日志，提取字段、转换类型并发送到目标系统。

[elastic.co](https://www.elastic.co/docs/reference/logstash)　·　[独立练习](#try-c0511)

**Kibana**　面向 Elasticsearch 数据的探索、分析与可视化界面，可在 Discover 核对原始文档，再用仪表盘把查询组织为可复用视图。

[elastic.co · 1](https://www.elastic.co/docs/explore-analyze/dashboards)　·　[elastic.co · 2](https://www.elastic.co/docs/explore-analyze/discover)　·　[独立练习](#try-c0512)

</details>

## 要查的到底是哪一条

仪表盘显示错误比例 25%，延迟也升高。两条曲线只说明同一窗口内发生两种现象。把不同实例的结构化日志收集起来，再保留时间、服务、状态和请求编号，才能判断它们是否来自同一请求。这里固定四条可重复的样本，不用猜最新生成的 UUID。

**[events.ndjson](events.ndjson)**

```ndjson
{"service":"shelf","route":"/books","status":200,"elapsed_ms":14,"request_id":"lab-a"}
{"service":"shelf","route":"/books","status":200,"elapsed_ms":221,"request_id":"lab-b"}
{"service":"shelf","route":"/books","status":503,"elapsed_ms":12,"request_id":"lab-c"}
{"service":"shelf","route":"/books","status":200,"elapsed_ms":24,"request_id":"lab-d"}
```

## 先建一个只放假数据的本机环境

准备同版本的 [Elasticsearch](https://www.elastic.co/guide/en/elasticsearch/reference/current/targz.html)、[Logstash](https://www.elastic.co/docs/reference/logstash/installing-logstash) 与 [Kibana](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/install-kibana-from-archive-on-linux-macos) Linux 归档。核对摘要并解压。设置 ES_HOME、LOGSTASH_HOME 和 KIBANA_HOME 指向三份新目录，使用普通用户。以下命令都从本章目录运行。建议留 5 GB 以上可用内存。**只在完全隔离、仅回环通信的临时环境**使用这组无认证参数，不要修改已有集群配置。实际部署应保留认证、TLS、角色权限、日志脱敏、存储配额与保留周期。

终端 A 运行下面的命令，等待 9200 可用。在终端 B 执行 `curl http://127.0.0.1:9200/` 查看版本，然后 `python inspect_logs.py create elk`。创建动作只针对本章新索引，应成功一次。

```sh
export ES_JAVA_OPTS="-Xms512m -Xmx512m -XX:ActiveProcessorCount=2"
"$ES_HOME/bin/elasticsearch" -Ediscovery.type=single-node \
  -Enetwork.host=127.0.0.1 -Ehttp.port=9200 -Expack.security.enabled=false \
  -Expack.security.autoconfiguration.enabled=false -Expack.ml.enabled=false
```

**字段设计**　request_id、service 和 route 需要精确筛选，映射为 keyword。status 要做数值区间统计，elapsed_ms 要按数值排序。时间字段用 date。先建映射再写入，并启用 strict 拒绝意外字段，避免「503」和 503 混成不可控的字段类型。这里一个主分片、无副本，仅用于小样本。真实日志常按数据流和生命周期策略分批保存。

## Logstash 分三步

**[shelf.conf](shelf.conf)**

```nginx
input {
  stdin { codec => json }
}

filter {
  if [service] != "shelf" or ![request_id] or "_jsonparsefailure" in [tags] {
    drop { }
  }
  mutate {
    convert => { "status" => "integer" "elapsed_ms" => "float" }
    add_field => { "pipeline" => "logstash" }
    remove_field => [ "message", "event", "host", "@version", "cookie", "authorization" ]
  }
}

output {
  elasticsearch {
    hosts => ["http://127.0.0.1:9200"]
    index => "shelf-elk-lab"
    document_id => "%{[request_id]}"
    data_stream => false
    manage_template => false
    ilm_enabled => false
  }
}
```

1. stdin 每行读一个 JSON 对象。练习数据只允许 shelf 服务并要求 request_id。解析失败的记录在这里直接丢弃，真实链路应单独计数、隔离并设置保留期限，避免静默丢数据。
2. filter 统一字段类型，加上来源标记，删除样例中无须保存的元数据。不能只靠删除两个字段保证隐私。源头应明确允许记录的字段，避免把原始请求体、身份信息或完整查询串写入日志。
3. output 写到 shelf-elk-lab，文档 ID 取 request_id。本题每次请求只有一条摘要记录。所以重放能覆盖同一文档。若一个请求会分阶段生成多条记录，应另加 span、阶段或独立事件 ID，否则会把有效日志覆盖掉。

终端 B 执行完下列管道，等标准输入耗尽，Logstash 正常退出再验证。测试环境使用单个 pipeline worker 便于读日志。

```sh
export LS_JAVA_OPTS="-Xms320m -Xmx448m -XX:ActiveProcessorCount=2"
"$LOGSTASH_HOME/bin/logstash" -f "$PWD/shelf.conf" -w 1 <events.ndjson
python inspect_logs.py verify elk
```

验证程序主动刷新这份小索引，执行 term 筛选、降序排序与状态分桶。实测 `{200: 3, 503: 1} slowest lab-b failed ['lab-c']`。lab-b 花 221 毫秒且成功，lab-c 花 12 毫秒却失败。不能因为两条曲线一起升高，就把失败原因归为超时。

## 把结果带到 Kibana

**[kibana.yml](kibana.yml)**

```yaml
server.host: "127.0.0.1"
server.port: 5601
elasticsearch.hosts: ["http://127.0.0.1:9200"]
telemetry.enabled: false
xpack.fleet.isAirGapped: true
```

终端 B 启动 `"$KIBANA_HOME/bin/kibana" --config "$PWD/kibana.yml"`。首次启动会准备内部索引。待 [本机状态接口](http://127.0.0.1:5601/api/status) 响应后，在终端 C 执行 `python inspect_logs.py view elk` 创建数据视图。此动作只执行一次，已有视图时直接复用。打开 [Kibana](http://127.0.0.1:5601/)，进入 Discover，选 shelf-elk-lab，依次试下面三个 KQL 条件。

| 想确认的事 | 查询 | 预期 |
| --- | --- | --- |
| 有哪些失败 | `service: "shelf" and status >= 500` | lab-c |
| 最慢的成功请求 | `status: 200 and elapsed_ms >= 200` | lab-b |
| 复核具体的一次 | `request_id: "lab-c"` | 503，12 毫秒 |

本实验没有把时间字段绑定为数据视图的默认筛选器，避免固定样本从时间窗口中消失。实际系统应区分发生时间和入库时间，设置时区和合理时间窗口。若界面为空，从 `_count`、实际字段映射、数据视图名称、时间范围一路排查。

**[inspect_logs.py](inspect_logs.py)**

```python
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
```

**独立练习**　重复导入同一文件，结果仍为 4 条。再往实验副本加一条新的 503 且使用新 ID，此时应为 2/5。修改自己的验证断言。要继续下一章，请保留 Elasticsearch 和 Kibana。练习结束按采集器、Kibana、Elasticsearch 的顺序停止自己启动的进程。

[stdin](https://www.elastic.co/docs/reference/logstash/plugins/plugins-inputs-stdin) · [字段转换](https://www.elastic.co/docs/reference/logstash/plugins/plugins-filters-mutate) · [写入索引](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch) · [数据视图](https://www.elastic.co/docs/explore-analyze/find-and-organize/data-views) · [Discover](https://www.elastic.co/docs/explore-analyze/discover)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-c0508"></a>

### 日志聚合（Log Aggregation）

为两台应用实例设计同一份结构化访问日志。如何在汇总后找出一条慢请求并避免记录隐私内容？

<details>
<summary>核对做法与结果</summary>

统一事件时间、服务、实例、request_id、状态码和耗时单位。允许清单中不放正文、Cookie 与授权值。跨机器查同一编号并标明事件阶段，不能只按时间戳猜测关联。

[回看讲解](#learn-c0508)

</details>

<a id="try-c0509"></a>

### ELK Stack

给 Elasticsearch、Logstash、Kibana 各设计一项独立验收。仪表页空白时先查哪一步？

<details>
<summary>核对做法与结果</summary>

从输入事件和 Logstash 解析结果开始，确认目标索引和 _count 为 4，再检查数据视图、时间字段和范围。直接查询能返回 4 条而页面为空时，优先检查显示层配置。

[回看讲解](#learn-c0509)

</details>

<a id="try-c0510"></a>

### Elasticsearch 日志索引

将状态码与耗时按数值建映射，request_id 按精确值建索引。一个请求有开始和结束两条日志时，应怎样选文档 ID？

<details>
<summary>核对做法与结果</summary>

单条汇总可按 request_id 幂等写入。多事件时加入阶段或独立事件标识，重放同一事件仍写同一文档，不同真实事件不会互相覆盖。用范围过滤和精确查询各验一次。

[回看讲解](#learn-c0510)

</details>

<a id="try-c0511"></a>

### Logstash

给 Logstash 输入补一条缺 request_id 和一条来自其他服务的记录。预期索引数量是否增加？

<details>
<summary>核对做法与结果</summary>

本例 filter 会丢弃这两条。核对 JSON 编解码、字段数值类型、pipeline 标记和输出索引。遗失合法事件时要记录拒收原因或使用受控错误通道，不能只看进程是否存活。

[回看讲解](#learn-c0511)

</details>

<a id="try-c0512"></a>

### Kibana

用 Kibana Discover 分别找出失败请求和耗时至少 200ms 的成功请求。

<details>
<summary>核对做法与结果</summary>

选择对应数据视图与事件时段，使用 `service:"shelf" and status >= 500` 与 `status:200 and elapsed_ms >= 200`。结果分别指向 lab-c 和 lab-b。保存查询前核对字段类型。

[回看讲解](#learn-c0512)

</details>

---

[← 上一章](../02-grafana/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-03)　·　[下一章 →](../04-fluentd/README.md)
