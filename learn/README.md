# 服务监控、日志与前端观测 · 从头学

[专题首页](../README.md)　·　[从保存文件开始](basics/README.md)　·　[查语法](basics/symbols.md)　·　[逐步看](walk.md)　·　[按词找练习](../practice/index.md)　·　[闭卷自测](../practice/quiz.md)

先区分「有人说慢」「请求确实慢」「慢在某一步」。亲手读几个时间和计数值，再决定该看日志、指标还是浏览器。

## 先完成一件小事　查清慢和失败是不是同一次

[单位、百分比、速率与分位数](basics/numbers.md) → [Python 变量、缩进、列表、字典和循环](basics/python.md) → [Python 按行读日志、拆列和求和](basics/py-table.md) → [监控](monitoring.md) → [可观测性](observability.md)

先用四行数据算错误率，再找出失败和最慢的请求编号，区分现象和原因。

## 逐篇学习

第一次读代码，先按 [基础课目录](basics/README.md) 选择要补的写法。每篇开头给出本篇会用到的基础。遇到长程序先跟一组明确输入，看执行到哪一行时结果发生变化。每篇结尾有一道情境题，先选答案，再展开三种说法的理由，最后独立修改配套程序。

| 顺序 | 这篇解决什么问题 | 动手 |
| ---: | --- | --- |
| 01 | [监控，从四次查书中数出一次失败和一次等待](monitoring.md) | [实作 01](../practice/01-metrics/README.md#learn-c0504) · [自己试](../practice/01-metrics/README.md#try-c0504) |
| 02 | [可观测性，查出最慢的请求和失败的请求是不是同一次](observability.md) | [实作 01](../practice/01-metrics/README.md#learn-c0505) · [自己试](../practice/01-metrics/README.md#try-c0505) |
| 03 | [Prometheus 从一行数字写到能区分两种故障的查询](prometheus.md) | [实作 01](../practice/01-metrics/README.md#learn-c0506) · [自己试](../practice/01-metrics/README.md#try-c0506) |
| 04 | [Grafana 做一张查书仪表盘，读懂 25% 和 420 毫秒](grafana.md) | [实作 02](../practice/02-grafana/README.md#learn-c0507) · [自己试](../practice/02-grafana/README.md#try-c0507) |
| 05 | [日志聚合，先从两份文件找齐一个请求的线索](log-aggregation.md) | [实作 03](../practice/03-elk/README.md#learn-c0508) · [自己试](../practice/03-elk/README.md#try-c0508) |
| 06 | [ELK 让一条日志经过采集、检索、界面三个环节](elk-stack.md) | [实作 03](../practice/03-elk/README.md#learn-c0509) · [自己试](../practice/03-elk/README.md#try-c0509) |
| 07 | [Elasticsearch 日志索引，先定字段，再找最慢和失败](elasticsearch-logs.md) | [实作 03](../practice/03-elk/README.md#learn-c0510) · [自己试](../practice/03-elk/README.md#try-c0510) |
| 08 | [Logstash 把一行文本洗成能入库的事件](logstash.md) | [实作 03](../practice/03-elk/README.md#learn-c0511) · [自己试](../practice/03-elk/README.md#try-c0511) |
| 09 | [Kibana 用三次筛选核对一次“慢且失败”的猜测](kibana.md) | [实作 03](../practice/03-elk/README.md#learn-c0512) · [自己试](../practice/03-elk/README.md#try-c0512) |
| 10 | [EFK 把读完一份文件换成持续接收新行](efk-stack.md) | [实作 04](../practice/04-fluentd/README.md#learn-c0513) · [自己试](../practice/04-fluentd/README.md#try-c0513) |
| 11 | [Fluentd 追踪一条追加的日志，分清读到和送达](fluentd.md) | [实作 04](../practice/04-fluentd/README.md#learn-c0514) · [自己试](../practice/04-fluentd/README.md#try-c0514) |
| 12 | [前端监控，用户点了一次查书，浏览器等了多久](real-user-monitoring.md) | [实作 05](../practice/05-browser/README.md#learn-f0704) · [自己试](../practice/05-browser/README.md#try-f0704) |
| 13 | [Sentry 从一次 503 追到经过筛选的错误事件](sentry.md) | [实作 05](../practice/05-browser/README.md#learn-f0705) · [自己试](../practice/05-browser/README.md#try-f0705) |
| 14 | [LogRocket 先记录一次可查找的操作，再理解会话回放](logrocket.md) | [实作 06](../practice/06-rum/README.md#learn-f0706) · [自己试](../practice/06-rum/README.md#try-f0706) |
| 15 | [New Relic 把每次查书变成可分组统计的页面动作](new-relic.md) | [实作 06](../practice/06-rum/README.md#learn-f0707) · [自己试](../practice/06-rum/README.md#try-f0707) |

---

[专题首页](../README.md)　·　[从保存文件开始](basics/README.md)　·　[查语法](basics/symbols.md)　·　[逐步看](walk.md)　·　[按词找练习](../practice/index.md)　·　[闭卷自测](../practice/quiz.md)
