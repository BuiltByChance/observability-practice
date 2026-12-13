# 可观测性，查出最慢的请求和失败的请求是不是同一次

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/01-metrics/README.md)　·　[独立练习](../practice/01-metrics/README.md#try-c0505)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[单位、百分比、速率与分位数](basics/numbers.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 按行读日志、拆列和求和](basics/py-table.md)

**需要时回看**　[监控](monitoring.md)

一张图显示错误率上升，另一张图显示耗时增加。很容易写出「请求因为等太久而失败」。要验证这句话，需要把两件事联系到同一次请求，再看那次请求究竟发生了什么。

**可观测性**是从系统对外给出的信息推断内部发生了什么的能力。当遇到事先没写进告警规则的问题时，你手里的信息能不能帮你继续追问？

## 三种记录解决三个层次的问题

| 看到的记录 | 叫什么 | 能回答什么 |
| --- | --- | --- |
| 过去一分钟有多少个 503 | 指标 metric | 问题规模和趋势 |
| 请求 lab-c，状态 503，花费 12 毫秒 | 日志 log | 某一次具体发生什么 |
| 一次查书从浏览器到网关，再到数据库，各步骤的起止时间 | 追踪 trace | 工作经过哪些步骤，时间花在哪 |

一次追踪里，一个带起止时间的操作叫 span。不同操作能有父子关系，也可能并行。两个同时开始、各持续 50 毫秒的子操作，不能直接相加得出用户等待了 100 毫秒。下面的示例只记录每次请求的摘要，用请求编号关联响应和日志，还没有完整的分布式追踪。

## 在真实响应里找到这根线

准备 Python 3.11 或更新版。在配套 01-metrics 的新副本中，终端 A 执行 `python shelf.py`。命令暂时不返回，表示程序在等待请求。终端 B 进入同一目录，执行 `python traffic.py`。它会发四次请求，打印四组「状态码和编号」，最后指出哪次被刻意放慢。

打开生成的 `events.ndjson`。NDJSON 在这里指每行一个 JSON 对象。挑第二行的长编号，在日志里搜索。你能把打印出来的 200 和同一编号下约 200 毫秒的记录对上。再看 503 的编号，两者应当不同。这里的编号每次生成，和上一课纸面样本的 lab-b、lab-c 一一对应其角色，文字本身不会相同。

## 在源码找到编号从哪来、往哪去

打开 shelf.py 搜索 `rid`。`uuid.uuid4().hex` 产生本次的随机标识文本。`event` 字典把它写在 `request_id` 键下，`send_header` 又把它放进名为 `X-Request-ID` 的 HTTP 响应头。浏览器和服务各有同一把查找依据。

新建 `trace_one.py`，在同目录执行 `python trace_one.py`。只看这轮最后四条请求，运行时不要同时制造其他流量。

```python
import json
from pathlib import Path

lines = Path("events.ndjson").read_text(encoding="utf-8").splitlines()
events = [json.loads(line) for line in lines[-4:]]
slow = max(events, key=lambda e: e["elapsed_ms"])
print("slow", slow["request_id"], slow["status"])
for e in events:
    if e["status"] >= 500:
        print("failed", e["request_id"], e["elapsed_ms"])
```

`[-4:]` 表示取末尾四行。列表中的 `for` 让每行都经过 `json.loads`，文本就变成按键取值的字典。`max` 找最大项。`lambda e: e["elapsed_ms"]` 是临时定义的小函数，交给 max 告诉它「比较每条记录的耗时」。如果没有数据，max 无法挑一项，先执行 traffic.py 再试。

## 到哪一步可以下结论

看到「最长耗时那个编号是 200，失败是另一个编号」，可以排除**这一轮最慢的请求就是失败那次**。想知道失败为什么发生，回到 shelf.py 看 `mode=fail` 分支。真实服务要看对应错误类别和下游记录。统一编号是线索，单独的编号不能替你给出根因。

<details>
<summary>练习　若请求经过两个服务，两个服务各自生成全新的编号怎么办？</summary>

在入口生成或校验关联上下文，按约定传给下游。完整追踪通常共享 trace ID，每个操作有各自的 span ID，再记录父子关系。保留真正需要的字段，避免把会话、完整请求体等写进日志。请求编号的不同取值太多，放到每条指标的标签里会使时间序列数量膨胀。

</details>

[OpenTelemetry 的追踪与 span](https://opentelemetry.io/docs/concepts/signals/traces/)　·　[上下文传递](https://opentelemetry.io/docs/concepts/context-propagation/)

## 换个情况，自己判断

同一分钟图上出现错误率上升和最大耗时增加。怎样验证最慢的那一次是否恰好失败？

- **A**　把两张图画成相同颜色就能确定因果
- **B**　按请求标识核对同一次的状态和耗时
- **C**　只查所有失败请求的数量就能找出最慢请求

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 B。** 聚合图把多次请求合在一起。查看同一请求的成对证据才可以验证两个现象是否属于同一次。

**如果你选了 A**　图形同向只说明时间相近，缺少单次请求层面的对应关系。

**如果你选了 C**　数量没有提供每一条记录分别用了多久，无法标出最慢者。

</details>

---

**继续动手**　[从四次书目请求看出错误、慢响应和抓取中断](../practice/01-metrics/README.md)　·　[独立完成一道变式](../practice/01-metrics/README.md#try-c0505)

**原始资料**　[opentelemetry.io](https://opentelemetry.io/docs/concepts/observability-primer/)

[← 监控](monitoring.md)　·　[专题目录](README.md)　·　[Prometheus →](prometheus.md)
