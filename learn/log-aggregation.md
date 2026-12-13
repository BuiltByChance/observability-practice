# 日志聚合，先从两份文件找齐一个请求的线索

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/03-elk/README.md)　·　[独立练习](../practice/03-elk/README.md#try-c0508)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[单位、百分比、速率与分位数](basics/numbers.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 按行读日志、拆列和求和](basics/py-table.md)

**需要时回看**　[可观测性](observability.md)

有两台书目服务器。第一台写了 a、c 两行，第二台写了 b、d 两行。只看第一台，最慢的那次根本不在眼前。若每天再添几台机器，逐台打开文件就很难了。

程序在某个时刻留下的一条事件记录叫日志。**聚合**在这里先指把多个来源的日志汇到可统一查找的地方，再按字段检索、分组和统计。能不能回答问题，往往取决于记录的时候有没有保留正确的信息。

## 把一行变成可查询的字段

打开配套 03-elk 中的 events.ndjson。找到第三行。

```json
{"service":"shelf","route":"/books","status":503,"elapsed_ms":12,"request_id":"lab-c"}
```

外层花括号表示对象，双引号中的字段名与值之间用冒号连接。`service` 说明哪种服务，`route` 是哪个入口，`status` 是结果类别，`elapsed_ms` 写明耗时和毫秒单位，`request_id` 可以跟响应关联。文件里每行各自是一个 JSON 对象，整份文件外面没有数组的方括号，因此要逐行解析。

## 先手写一个小型汇总

在 events.ndjson 旁新建 `join_logs.py`，运行 `python join_logs.py`。只用 Python 3 就能完成。

```python
from pathlib import Path
import json

lines = Path("events.ndjson").read_text(encoding="utf-8").splitlines()
machines = {"east": lines[::2], "west": lines[1::2]}
events = []
for machine, batch in machines.items():
    for line in batch:
        event = json.loads(line)
        event["machine"] = machine
        events.append(event)

for e in sorted(events, key=lambda row: row["elapsed_ms"], reverse=True):
    print(e["machine"], e["request_id"], e["status"], e["elapsed_ms"])
```

`lines[::2]` 从第一个位置每隔两步取一项，得到 a、c。`lines[1::2]` 从下标 1 开始，得到 b、d。用这个办法在本机模拟两个来源。`items()` 每次给出一个来源名和一批行。内层循环把每条字符串转成字典，再给它附上机器名。`sorted` 的比较依据是耗时，`reverse=True` 让大的值排在前面。

应当依次看到 `west lab-b 200 221`、`west lab-d 200 24`、`east lab-a 200 14`、`east lab-c 503 12`。此时再问「最慢和失败在哪台机器」，已经能分别指出 west 与 east。

## 为什么实际系统需要更多步骤

- 程序不断写新行，需要采集器记住上次读到哪里，避免重启就全部重读。
- 不同程序可能把用时写成秒、毫秒或字符串，入库之前先统一单位和类型。字符串 `"9"` 在按字符排序时可能排在 `"221"` 后面。
- 收到记录的顺序和事件发生顺序可能不同。正式日志应保留事件时间、时区和来源。这四行固定练习数据没有事件时间，不能用它们推断时间先后。
- 一个请求可以产生多条阶段记录。关联时用请求编号，区分每条事件还要额外的事件标识。只记录排查需要的字段，避免把凭据和私密输入带进日志。

<details>
<summary>练习　两个来源各自再统计一次错误率，能直接平均吗？</summary>

本例两边各两条，东边 1/2，西边 0/2，平均碰巧等于 25%。如果西边再有六条正常访问，真实比例是 1/10，即 10%，两个百分数的简单平均仍是 25%。先加总失败数和请求数，再相除。

</details>

## 换个情况，自己判断

同一请求会经过入口和两台服务，日志抵达收集端的先后还可能变化。怎样更可靠地拼出它的处理过程？

- **A**　每台机器都从 1 独立编号，合并时只看数字
- **B**　用同一请求标识把多个环节的事件时间和来源对应起来
- **C**　只按日志到达聚合平台的顺序推断执行顺序

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 B。** 标识帮助筛出同一条调用，时间和来源帮助解释顺序。跨机器还要留意时钟偏差。

**如果你选了 A**　独立编号很容易重名。没有来源和贯穿调用的标识，会把不同请求混在一起。

**如果你选了 C**　网络缓冲和批量传输都可能改变到达次序。先看到的日志未必先发生。

</details>

---

**继续动手**　[ELK 把散落日志变成能按请求编号调查的索引](../practice/03-elk/README.md)　·　[独立完成一道变式](../practice/03-elk/README.md#try-c0508)

**原始资料**　[Kubernetes 文档](https://kubernetes.io/docs/concepts/cluster-administration/logging/)

[← Grafana](grafana.md)　·　[专题目录](README.md)　·　[ELK Stack →](elk-stack.md)
