# 服务监控、日志与前端观测 · 技术与任务对照

[回到专题首页](../README.md)　·　[闭卷自测](quiz.md)

按技术名搜索，点左栏进入对应操作。右栏直达规范、官方手册、维护方文档或原始论文。

[改错挑战 · 页面最慢的那次请求，恰好也是失败的那次吗](challenge/README.md)

## [01　从四次书目请求看出错误、慢响应和抓取中断](01-metrics/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [监控（Monitoring）](01-metrics/README.md#learn-c0504) | [做题](01-metrics/README.md#try-c0504) | [sre.google](https://sre.google/sre-book/monitoring-distributed-systems/) |
| [可观测性（Observability）](01-metrics/README.md#learn-c0505) | [做题](01-metrics/README.md#try-c0505) | [opentelemetry.io](https://opentelemetry.io/docs/concepts/observability-primer/) |
| [Prometheus](01-metrics/README.md#learn-c0506) | [做题](01-metrics/README.md#try-c0506) | [prometheus.io · 1](https://prometheus.io/docs/introduction/overview/)　·　[prometheus.io · 2](https://prometheus.io/docs/practices/naming/) |

## [02　Grafana 把错误比例、延迟和采集状态放在同一屏](02-grafana/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [Grafana](02-grafana/README.md#learn-c0507) | [做题](02-grafana/README.md#try-c0507) | [grafana.com](https://grafana.com/docs/grafana/latest/fundamentals/dashboards-overview/) |

## [03　ELK 把散落日志变成能按请求编号调查的索引](03-elk/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [日志聚合（Log Aggregation）](03-elk/README.md#learn-c0508) | [做题](03-elk/README.md#try-c0508) | [Kubernetes 文档](https://kubernetes.io/docs/concepts/cluster-administration/logging/) |
| [ELK Stack](03-elk/README.md#learn-c0509) | [做题](03-elk/README.md#try-c0509) | [elastic.co](https://www.elastic.co/docs/get-started/the-stack) |
| [Elasticsearch 日志索引](03-elk/README.md#learn-c0510) | [做题](03-elk/README.md#try-c0510) | [elastic.co](https://www.elastic.co/docs/manage-data/data-store/mapping) |
| [Logstash](03-elk/README.md#learn-c0511) | [做题](03-elk/README.md#try-c0511) | [elastic.co](https://www.elastic.co/docs/reference/logstash) |
| [Kibana](03-elk/README.md#learn-c0512) | [做题](03-elk/README.md#try-c0512) | [elastic.co · 1](https://www.elastic.co/docs/explore-analyze/dashboards)　·　[elastic.co · 2](https://www.elastic.co/docs/explore-analyze/discover) |

## [04　EFK 追踪新增行，区分读取位置和写入确认](04-fluentd/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [EFK Stack](04-fluentd/README.md#learn-c0513) | [做题](04-fluentd/README.md#try-c0513) | [docs.fluentd.org](https://docs.fluentd.org/container-deployment/kubernetes) |
| [Fluentd](04-fluentd/README.md#learn-c0514) | [做题](04-fluentd/README.md#try-c0514) | [docs.fluentd.org · 1](https://docs.fluentd.org/)　·　[docs.fluentd.org · 2](https://docs.fluentd.org/configuration/buffer-section) |

## [05　浏览器里点一次失败，用请求编号找到同一条服务端日志](05-browser/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [前端监控（Real User Monitoring，RUM）](05-browser/README.md#learn-f0704) | [做题](05-browser/README.md#try-f0704) | [web.dev](https://web.dev/articles/vitals-field-measurement-best-practices) |
| [Sentry](05-browser/README.md#learn-f0705) | [做题](05-browser/README.md#try-f0705) | [docs.sentry.io](https://docs.sentry.io/platforms/javascript/sourcemaps/) |

## [06　给 LogRocket 和 New Relic 定义同一个可核对的页面动作](06-rum/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [LogRocket](06-rum/README.md#learn-f0706) | [做题](06-rum/README.md#try-f0706) | [docs.logrocket.com](https://docs.logrocket.com/reference/dom) |
| [New Relic](06-rum/README.md#learn-f0707) | [做题](06-rum/README.md#try-f0707) | [docs.newrelic.com](https://docs.newrelic.com/docs/browser/browser-monitoring/getting-started/introduction-browser-monitoring/) |
