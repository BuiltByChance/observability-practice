# ELK 让一条日志经过采集、检索、界面三个环节

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/03-elk/README.md)　·　[独立练习](../practice/03-elk/README.md#try-c0509)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[单位、百分比、速率与分位数](basics/numbers.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 按行读日志、拆列和求和](basics/py-table.md)

**需要时回看**　[日志聚合](log-aggregation.md)

想在屏幕上输入 `request_id: "lab-c"` 就看到错误记录。拆开这个愿望，先要有程序把日志送进来，再有地方存放和查找，最后还要有界面把查到的结果呈现给人。

ELK 名字里的三个字母分别指 Elasticsearch、Logstash、Kibana。按一条日志的前进方向看，通常先遇到 L，再到 E，最后人在 K 里查询。本例的 Kibana 通过查询 Elasticsearch 取得记录。

## 拿 lab-c 做一次纸面跟踪

| 位置 | 此刻手里有什么 | 怎样核实 |
| --- | --- | --- |
| 应用输出 | 一行日志文本 | 打开 events.ndjson 找 503 |
| Logstash | 已解析的事件，补上来源 logstash | 看 shelf.conf 的 filter |
| Elasticsearch | 存在 shelf-elk-lab 中，文档 ID 为 lab-c | 按 ID 查询或运行验证脚本 |
| Kibana | 查询结果中的一行，可展开看字段 | 选数据视图后按编号筛选 |

**索引**是这个例子中存一批相关文档并提供搜索的地方。**文档**是带字段的一条记录。**数据视图**告诉 Kibana 去查哪些索引。删除或切换视图与删除底层记录是不同操作。

## 先不用装三个大程序，验证流程的输入输出

在配套 03-elk 目录新建 `follow.py`，运行 `python follow.py`。用字典模拟按 ID 保存，只演示数据变化，后面再用真正的搜索引擎执行。

```python
from pathlib import Path
import json

store = {}
for text in Path("events.ndjson").read_text(encoding="utf-8").splitlines():
    item = json.loads(text)
    if item["service"] != "shelf":
        continue
    item["pipeline"] = "logstash"
    store[item["request_id"]] = item
print(len(store))
print(store["lab-c"]["status"], store["lab-c"]["elapsed_ms"])
```

`continue` 跳过本轮剩余步骤。`item["pipeline"] = ...` 给对象加一个来源字段。`store[item["request_id"]] = item` 先取出编号，再把整条记录存在这一编号下面。第一次输出 4，第二行输出 `503 12`。这一段没有建立搜索索引，没有网络，也没有处理坏行，目的是先确认期望结果。

## 换成真正的工具，按顺序停下来验收

配套实作列出了 Linux 独立练习环境的完整命令。三种工具版本保持一致。先读清内存、隔离和网络要求。示例只允许在全新、回环通信、只放虚构数据的练习环境运行。已有集群和公共服务不适用。

1. 先启动 Elasticsearch，终端 A 保持运行。在 B 中确认本机 9200 有响应。运行 `python inspect_logs.py create elk`，见到 `created True` 再继续。它创建空索引及字段约定，此时还没有这四行。
2. 在 B 按实作运行 Logstash，把文件作为标准输入。等它读完并退出，执行 `python inspect_logs.py verify elk`。出现 `slowest lab-b failed ['lab-c']` 才说明从文件到可查询记录这一步成功。
3. 在 B 启动 Kibana，让它连接同一台 Elasticsearch。在 C 执行 `python inspect_logs.py view elk`，为这批数据建视图。在浏览器的 Discover 打开它。后面三篇分别拆解这几步。

## 界面空白时从哪里查

如果第二步的脚本能找出 lab-c，先检查第三步的数据视图、筛选条件和时间范围。若第二步也找不到，先看索引中有几条，再查 Logstash 输出和第一行原始数据。每次只换一项。把所有程序都重启可能清掉你还没看过的错误上下文。

<details>
<summary>练习　同一批四行重复送两次，为什么验证脚本还要求正好四条？</summary>

本例把每次请求的一条摘要用 request_id 作为文档 ID。第二次写到同一位置，会替换原文档。如果两次都使用随机 ID，就可能看到八条。若一笔请求会有开始与结束两件事，改用各自的事件 ID，否则第二件事会覆盖第一件。

</details>

## 换个情况，自己判断

ELK 管道里，直接查询 Elasticsearch 已能找到 lab-c 原始记录，Kibana 的 Discover 却没有显示。先查哪里？

- **A**　断定采集器从未收到这条日志
- **B**　查数据视图和现有筛选条件
- **C**　立刻把同一日志重复导入十次

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 B。** 存储层已经有证据表明这条记录存在。先确认界面实际在查询的集合是否包含它。

**如果你选了 A**　既然已经能在对应索引中查到记录，就需要结合管道证据再定位，不能只靠界面下结论。

**如果你选了 C**　这可能增加重复记录。若界面仍指向另一时间或索引，重复写入也没有帮助。

</details>

---

**继续动手**　[ELK 把散落日志变成能按请求编号调查的索引](../practice/03-elk/README.md)　·　[独立完成一道变式](../practice/03-elk/README.md#try-c0509)

**原始资料**　[elastic.co](https://www.elastic.co/docs/get-started/the-stack)

[← 日志聚合](log-aggregation.md)　·　[专题目录](README.md)　·　[Elasticsearch 日志索引 →](elasticsearch-logs.md)
