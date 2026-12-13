# 服务监控、日志与前端观测实战笔记

先区分「有人说慢」「请求确实慢」「慢在某一步」。亲手读几个时间和计数值，再决定该看日志、指标还是浏览器。

**第一次学**　[从保存文件、运行命令开始](learn/basics/README.md)　·　[看懂术语和符号](learn/basics/symbols.md)　·　[逐步看](learn/walk.md)　·　[第 1 篇　监控，从四次查书中数出一次失败和一次等待](learn/monitoring.md)　·　[全部 15 篇讲解](learn/README.md)

**短路线**　[查清慢和失败是不是同一次](learn/README.md)　先用四行数据算错误率，再找出失败和最慢的请求编号，区分现象和原因。

书目页的一次失败和一次延迟，分别在指标、日志和页面上留下什么？从写一个被采集的服务开始，建立四块仪表盘，用两条日志管道定位单次事件，再在浏览器里验证错误上报和隐私边界。

- 快速开始可先跑 05，它复用 01 的 Python 服务。只需 Node、Python 和浏览器，无需第三方账号。
- 01 → 02 需要 Prometheus 与 Grafana。03 → 04 共享一套临时 Elastic 环境。06 的 SDK 只做本地测试与打包，不向外上传用户行为。
- 章节按不同机器条件拆开。先用样本证明链路可用，再换成自行生成的假数据。操作日志时区分原始事件、聚合指标与抽样记录。

[下载源码与笔记 ZIP](https://github.com/BuiltByChance/observability-practice/archive/refs/heads/main.zip)　·　[首次运行指南](https://github.com/BuiltByChance/web-protocols-review/blob/main/GETTING_STARTED.md)　·　[按词查找](practice/index.md)　·　[闭卷自测](practice/quiz.md)　·　[离线阅读](https://github.com/BuiltByChance/observability-practice/raw/refs/heads/main/workshop.html)　·　[18 个专题总目录](https://github.com/BuiltByChance/web-protocols-review/blob/main/WORKSHOPS.md)

**6 章 · 15 个条目 · 15 道分项练习与对应解法 · 1 道改错挑战 · 1 项综合验收**

## 按技术从头看

先看讲解中的例子，做篇末情境题，对照三种说法的理由。再合上答案自己改一个条件，到配套实作对照源码。

**01　从四次书目请求看出错误、慢响应和抓取中断**

[监控](learn/monitoring.md)　·　[可观测性](learn/observability.md)　·　[Prometheus](learn/prometheus.md)

**02　Grafana 把错误比例、延迟和采集状态放在同一屏**

[Grafana](learn/grafana.md)

**03　ELK 把散落日志变成能按请求编号调查的索引**

[日志聚合](learn/log-aggregation.md)　·　[ELK Stack](learn/elk-stack.md)　·　[Elasticsearch 日志索引](learn/elasticsearch-logs.md)　·　[Logstash](learn/logstash.md)　·　[Kibana](learn/kibana.md)

**04　EFK 追踪新增行，区分读取位置和写入确认**

[EFK Stack](learn/efk-stack.md)　·　[Fluentd](learn/fluentd.md)

**05　浏览器里点一次失败，用请求编号找到同一条服务端日志**

[前端监控](learn/real-user-monitoring.md)　·　[Sentry](learn/sentry.md)

**06　给 LogRocket 和 New Relic 定义同一个可核对的页面动作**

[LogRocket](learn/logrocket.md)　·　[New Relic](learn/new-relic.md)

## 第一次动手

从仓库下载 ZIP 并解压。准备 Python 3.11+，进入 [practice/01-metrics](practice/01-metrics/README.md)。

一个终端执行 `python shelf.py`。另一个终端在同一目录执行 `python traffic.py`。

**通过条件**　检查 events.ndjson 里的四次请求，找到一次 503 和一条较慢的成功记录。

## 改错挑战

**[页面最慢的那次请求，恰好也是失败的那次吗](practice/challenge/README.md)**　把重复采集的请求日志还原成一次次独立请求，分别计算错误占比、最慢请求与慢失败交集。

在 `practice/challenge` 中先运行检查，观察失败再改代码。初始版本故意保留问题。Python 3.13。已验证初始实现触发失败，参考实现通过同一套 5 项检查。

## 从一次慢请求找到具体的日志、指标与页面行为

各章以对应的章节文件夹为工作目录。先预测结果，再运行示例。完成章末的改写任务后，用下方综合练习检验自己能否脱离原代码。

| 章节 | 完成时能验证什么 | 验证范围 |
| --- | --- | --- |
| [01　从四次书目请求看出错误、慢响应和抓取中断](practice/01-metrics/README.md) | 能给服务设计低基数指标，写 PromQL，区分服务失败和监控采集失败，并测试告警何时应该触发。 | 实测 |
| [02　Grafana 把错误比例、延迟和采集状态放在同一屏](practice/02-grafana/README.md) | 会用文件配置数据源和仪表盘，诊断 25% 错误率与 420 毫秒 P95 能说明什么。 | 实测 |
| [03　ELK 把散落日志变成能按请求编号调查的索引](practice/03-elk/README.md) | 能搭建单机采集链路，显式声明字段，查询最慢和失败的请求，在 Kibana 中按请求编号定位。 | 实测 |
| [04　EFK 追踪新增行，区分读取位置和写入确认](practice/04-fluentd/README.md) | 能设置 tail 的位置文件、路由标签、缓冲和输出，证明一条重复行不会把四份请求摘要变成五份。 | 实测 |
| [05　浏览器里点一次失败，用请求编号找到同一条服务端日志](practice/05-browser/README.md) | 能区分浏览器体验与服务端耗时，在 fetch 里识别 HTTP 错误，控制错误事件包含的字段。 | 实测 |
| [06　给 LogRocket 和 New Relic 定义同一个可核对的页面动作](practice/06-rum/README.md) | 能用固定事件和字段设计一次浏览器观测，区分会话回放、趋势分析与异常调查，先在离线测试中检查采集边界。 | 部分实测 |

## 独立验收

在一页故障报告中回答「服务变慢与错误变多是否来自同一批请求」。提交四份证据。

1. 记录同一窗口内总请求、失败请求及采集成功率。给出有流量与没有流量时各自的解释。
2. 按 request_id 关联浏览器与服务端，找出最慢、失败两类记录。说明哪一段时间只在浏览器可见。
3. 向日志管道重复投递同一事件，核对数量。再对同一请求增加另一阶段的真实事件，说明文档键如何避免覆盖。
4. 写一条告警规则并提供低流量、持续异常、恢复三个样本。给出处理步骤、复核方式和不应进入日志或会话回放的字段。

## 怎样核对

每章开头注明实际验证的环境和边界。章内可展开概念回顾和原始资料。示例使用练习数据，真实系统还需根据版本、权限、容量与部署环境核对。

**离线复习**　解压后打开 `workshop.html`，点「入门 → 动手改代码」试运行简单的网页。可以在代码旁查语法、选择情境题答案并查看理由、在本机记录进度。首次装依赖和查阅外部资料可能需要网络。

## 接着练

[11　微服务、网关与反向代理](https://github.com/BuiltByChance/distributed-services-practice)　·　[18　版本控制与持续交付](https://github.com/BuiltByChance/git-cicd-practice)

[跨专题总目录](https://github.com/BuiltByChance/web-protocols-review/blob/main/WORKSHOPS.md)　·　[双窗口综合项目](https://github.com/BuiltByChance/web-protocols-review/blob/main/practice/project/README.md)
