# 服务监控、日志与前端观测 · 自测

[回到专题首页](../README.md)　·　[按词找练习](index.md)

先回答，再展开核对。能解释原理后，回到对应小节，改动一个输入或条件，预测并检查结果。

[改错挑战 · 页面最慢的那次请求，恰好也是失败的那次吗](challenge/README.md)

<a id="quiz-01"></a>

## [01　从四次书目请求看出错误、慢响应和抓取中断](01-metrics/README.md)

**1**　平均响应很快但仍有人等待数秒，还应查看什么？

<details>
<summary>展开核对</summary>

**[监控（Monitoring）](01-metrics/README.md#learn-c0504)**　持续收集并检查系统行为，围绕已知风险设置指标、阈值与告警。关注用户是否能完成操作，以及故障持续多久。

观察查询成功率和延迟分位数，设置最小流量及持续时间，避免极少量请求导致比例剧烈波动。

平均延迟可能掩盖少数特别慢的请求。告警应说明影响与响应动作，避免同一原因触发大量重复通知。

[用具体任务验证](01-metrics/README.md#try-c0504)

</details>

**2**　怎样从全站延迟升高追到某一次具体的下游调用？

<details>
<summary>展开核对</summary>

**[可观测性（Observability）](01-metrics/README.md#learn-c0505)**　通过系统对外产生的信号推断内部行为。指标展示范围，日志记录事件细节，追踪连接同一次请求经过的服务和耗时。

指标提示详情页变慢，追踪显示库存调用占大部分时间，再沿 trace ID 查那次库存查询的日志和版本信息。

仅采集大量日志未必能串起一次请求。需要关联上下文、合理采样、统一时间和敏感信息处理。

[用具体任务验证](01-metrics/README.md#try-c0505)

</details>

**3**　为什么不把每次请求的唯一编号都设成指标标签？

<details>
<summary>展开核对</summary>

**[Prometheus](01-metrics/README.md#learn-c0506)**　按指标名和标签组织时间序列，常通过定期抓取端点采样，使用 PromQL 查询、聚合与生成告警规则。

对计数器用 `sum(rate(http_requests_total[5m]))` 得到近期平均每秒请求数。按服务分组能比较不同服务的吞吐。

原始累计数不表示当前速率。避免把用户 ID 或请求 ID 等高基数值放进标签，逐请求细节可放日志或追踪。

[用具体任务验证](01-metrics/README.md#try-c0506)

</details>

<a id="quiz-02"></a>

## [02　Grafana 把错误比例、延迟和采集状态放在同一屏](02-grafana/README.md)

**4**　仪表盘突然没有曲线，能否直接断定服务停止？

<details>
<summary>展开核对</summary>

**[Grafana](02-grafana/README.md#learn-c0507)**　用数据源查询、面板和仪表盘组织指标、日志等视图，可通过变量和统一时间范围对照多个维度的变化。

同一面板组展示入口流量、5xx 比例和响应耗时，再按集群筛选，对照发布注释定位开始异常的时间。

面板空白可能是时间窗口、筛选器、权限或采集问题。先查看原始查询结果，再判断系统是否没有流量。

[用具体任务验证](02-grafana/README.md#try-c0507)

</details>

<a id="quiz-03"></a>

## [03　ELK 把散落日志变成能按请求编号调查的索引](03-elk/README.md)

**5**　容器删除后为什么仍能查到它之前输出的错误？

<details>
<summary>展开核对</summary>

**[日志聚合（Log Aggregation）](03-elk/README.md#learn-c0508)**　从不同主机与容器集中收集事件，统一字段、时间和来源，再存入可查询的系统。查询不再依赖原始机器一直存在。

每条日志保存服务名、实例标识、请求标识和时间。旧 Pod 已被替换，仍可跨副本还原故障时发生的事件。

要设置保留周期、脱敏和访问范围。采集积压时还要比较事件时间与入库时间。

[用具体任务验证](03-elk/README.md#try-c0508)

</details>

**6**　一条原始日志从接收到可查询，通常依次经过哪三个角色？

<details>
<summary>展开核对</summary>

**[ELK Stack](03-elk/README.md#learn-c0509)**　经典组合包括 Elasticsearch、Logstash、Kibana。常见流向为 Logstash 接入和处理事件，Elasticsearch 存储索引，Kibana 查询展示。

将访问记录按规则解析成路径、耗时和状态码，索引后在 Kibana 统计最近一小时最常返回 502 的路径。

ELK 的缩写顺序与数据流不一致。遇到面板没数据，要沿采集、处理、写入、查询逐段核对。

[用具体任务验证](03-elk/README.md#try-c0509)

</details>

**7**　日志耗时被采集成带 ms 后缀的普通文本，为什么难以直接计算平均值？

<details>
<summary>展开核对</summary>

**[Elasticsearch 日志索引](03-elk/README.md#learn-c0510)**　把结构化事件作为文档建立索引，字段映射决定可执行的搜索、排序与聚合方式。时间序列日志也可组织为数据流。

将耗时保存为数字、路径标识保存为 keyword、消息保存为 text。这样既能聚合路径，也能检索错误描述。

过多动态字段会增加映射与资源成本。把用户输入的任意键直接扩为新字段前要评估规模。

[用具体任务验证](03-elk/README.md#try-c0510)

</details>

**8**　服务新增日志字段后，索引里开始缺少耗时，应优先检查哪一步？

<details>
<summary>展开核对</summary>

**[Logstash](03-elk/README.md#learn-c0511)**　事件管道通常由输入、过滤和输出组成，可从多种来源读取日志，提取字段、转换类型并发送到目标系统。

把一行访问日志里的耗时提取成数字，把时间统一到标准时间字段，再发送到 Elasticsearch 供区间查询。

上游格式变化可能导致解析失败。应为失败事件保留可排查路径并监测积压，避免错误数据静默消失。

[用具体任务验证](03-elk/README.md#try-c0511)

</details>

**9**　索引写入正常，为什么 Kibana 仍可能查不到昨晚的错误？

<details>
<summary>展开核对</summary>

**[Kibana](03-elk/README.md#learn-c0512)**　面向 Elasticsearch 数据的探索、分析与可视化界面，可在 Discover 核对原始文档，再用仪表盘把查询组织为可复用视图。

用时间范围和服务名筛出异常事件，检查单条记录后按路径聚合计数，保存为值班面板。

面板筛选条件会改变所见结果。首先核对数据视图、时间字段和范围，避免把筛选遗漏当成采集丢失。

[用具体任务验证](03-elk/README.md#try-c0512)

</details>

<a id="quiz-04"></a>

## [04　EFK 追踪新增行，区分读取位置和写入确认](04-fluentd/README.md)

**10**　从 ELK 切到 EFK，保留了哪两项，哪段配置需要重点检查？

<details>
<summary>展开核对</summary>

**[EFK Stack](04-fluentd/README.md#learn-c0513)**　由 Elasticsearch、Fluentd、Kibana 组成的日志方案。Fluentd 常部署在节点侧，采集并丰富容器日志，再交给 Elasticsearch。

每个节点运行采集器，补上命名空间和 Pod 名称。值班者在 Kibana 按命名空间过滤故障记录。

替换采集器要校验字段结构、解析规则、缓冲与重试语义。旧仪表盘可能依赖原有字段。

[用具体任务验证](04-fluentd/README.md#try-c0513)

</details>

**11**　为什么有本地缓冲仍需监控日志发送失败？

<details>
<summary>展开核对</summary>

**[Fluentd](04-fluentd/README.md#learn-c0514)**　通过输入、过滤、标签路由、缓冲和输出插件组织事件流，常用于统一多个日志来源并转发到不同目的地。

给入口和应用日志打不同标签，入口日志补充节点信息，应用日志解析 JSON，再分别发送到目标索引。

缓冲能吸收短时波动，仍有容量上限。下游长期不可用要观察重试次数、积压与磁盘占用。

[用具体任务验证](04-fluentd/README.md#try-c0514)

</details>

<a id="quiz-05"></a>

## [05　浏览器里点一次失败，用请求编号找到同一条服务端日志](05-browser/README.md)

**12**　总体指标几乎没变，如何判断一次更新是否影响了特定用户群？

<details>
<summary>展开核对</summary>

**[前端监控（Real User Monitoring，RUM）](05-browser/README.md#learn-f0704)**　前端监控收集异常、性能与请求信息。真实用户监测在实际访问中采样，把指标和页面、版本、设备等维度关联起来。

新版首页整体数据稳定，但按设备分组后发现只有旧款手机的交互延迟变高。接着在相近设备上尝试复现。

样本量、采样率和用户构成都会影响比较。只采集诊断必要的字段，避免把用户输入或身份凭据带入日志。

[用具体任务验证](05-browser/README.md#try-f0704)

</details>

**13**　为什么上传了开发环境生成的 Source Map，线上堆栈仍可能指错位置？

<details>
<summary>展开核对</summary>

**[Sentry](05-browser/README.md#learn-f0705)**　Sentry 可采集前端异常并呈现调用栈。Source Map 描述发布脚本与源文件的位置关系，帮助把压缩后的错误还原到可读代码。

线上报告指向 `app.js` 第一行某一列。将该次构建对应的映射上传并正确关联后，新事件可定位到原组件中的具体行。

即使文件名相同，另一轮构建的代码位置也可能已经不同。应让映射与实际发布的产物一一对应。

[用具体任务验证](05-browser/README.md#try-f0705)

</details>

<a id="quiz-06"></a>

## [06　给 LogRocket 和 New Relic 定义同一个可核对的页面动作](06-rum/README.md)

**14**　为表单设置了回放遮罩，为什么仍应检查日志和网络记录？

<details>
<summary>展开核对</summary>

**[LogRocket](06-rum/README.md#learn-f0706)**　LogRocket 可通过记录 DOM 及其变化重建会话，帮助理解错误发生前后用户进行了哪些操作、界面显示了什么。

回放显示提示框遮住了提交按钮。若某块区域包含私人资料，可用 `data-private` 让回放保留空间而隐藏内容。

页面遮罩只处理相应采集通道。启用回放前还需分别评估网络数据、日志、用户告知和采集范围。

[用具体任务验证](06-rum/README.md#try-f0706)

</details>

**15**　为什么浏览器记录到的请求耗时不能直接当成后端执行时间？

<details>
<summary>展开核对</summary>

**[New Relic](06-rum/README.md#learn-f0707)**　New Relic 的浏览器监测通过页面端代理收集加载、交互、异步请求和 JavaScript 错误等信息，便于从整体趋势下钻到具体页面。

发现结算页变慢后，先看异步请求耗时是否也升高，再核对客户端处理时间和同一时段的服务端记录。

浏览器观测到的请求时间还包含网络等待等开销。仅凭这一数值，很难确定是服务端处理慢还是传输慢。

[用具体任务验证](06-rum/README.md#try-f0707)

</details>
