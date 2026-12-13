# Grafana 做一张查书仪表盘，读懂 25% 和 420 毫秒

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/02-grafana/README.md)　·　[独立练习](../practice/02-grafana/README.md#try-c0507)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[单位、百分比、速率与分位数](basics/numbers.md)　·　[配置文件、缩进、环境变量与占位符](basics/config.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)　·　[Bash 引号、变量、管道和参数](basics/bash.md)

**需要时回看**　[Prometheus](prometheus.md)

上节查询每次只能回答一个问题。值班时想同时看流量、错误、耗时和采集状态，可以把四条查询布置在同一页。Grafana 能连接不同的数据源，发出查询并把结果放进图表。

先把角色写清楚。Prometheus 保存这次的时间序列，是**数据源**。一个面板有自己的查询、显示形式和单位，叫 **panel**。组织多个面板和时间范围的页面叫 **dashboard**，即仪表盘。若源头没有采到数，图画得再完整也补不回这段记录。

## 第一步，先跟着一条查询走

上节保持了 8871 和 9090 两个进程。再打开配套 02-grafana 里的三个文件，即使暂时没有 Grafana 也能读出面板如何连接数据。

| 位置 | 要找的字段 | 意思 |
| --- | --- | --- |
| provisioning/datasources/shelf.yaml | uid 为 shelf-prom | 为这条数据源连接指定稳定编号 |
| provisioning/dashboards/shelf.yaml | path | 工具去哪个目录读仪表盘文件 |
| dashboards/shelf.json | panels → targets → expr | 每个面板实际提交的查询 |

`provisioning` 指用配置文件预先建立连接和页面。`panels` 是数组，方括号里的每个对象是一块面板。找到标题为「服务端 5xx 比例」的一项，`datasource.uid` 是 shelf-prom。`expr` 的值是上节的分子除以分母。文件中 `\"` 是 JSON 在字符串中保存双引号的写法，粘贴到查询框时要去掉用来转义的反斜杠。

## 第二步，在独立练习环境打开仪表盘

按配套说明使用全新 Grafana Linux 归档，在解压目录里执行 `export GRAFANA_HOME="$PWD"`，再在同一个 Bash 窗口进入 02-grafana。用 `pwd` 确认自己看得到 run.sh。按以下方式输入一次性的本机练习密码，输入时屏幕不会回显。

```bash
read -r -s -p 'Temporary lab password: ' GF_SECURITY_ADMIN_PASSWORD
echo
export GF_SECURITY_ADMIN_PASSWORD
bash run.sh
```

`read` 把键盘输入放进变量，`-s` 不在屏幕显示内容。`export` 让后面启动的程序也能读到变量。脚本在练习目录下使用独立数据，给本机 3317 端口提供页面。在 `http://127.0.0.1:3317/d/shelf-ops` 用 admin 和刚才的密码登录，必要时从 Dashboards 下的 Shelf 找到它。这份初始密码只在全新数据库初始化时使用。

在另一个终端回到 01-metrics，执行 `python traffic.py`。选择最近五分钟，等几次刷新。在最近一分钟有这四个请求的时点检查各面板。

## 第三步，手算面板里最反常的数字

- 吞吐量。单位为每秒请求数，200 系列约为 503 的三倍。图上 0.1 次每秒描述一段时间的平均速度。
- 错误比例。原值 `1 / 4 = 0.25`。配置 `percentunit` 将 0 到 1 作为比例显示，因此屏幕上是 25%。若先乘 100 再这样显示，就会误读为 2500%。
- 抓取成功。1 表示指标抓取正常。结合 25% 的错误率看，先调查业务请求的失败。
- P95。原始结果是秒，0.42 秒即 420 毫秒。为什么比日志里最慢的约 200 毫秒还高？

经典直方图给了两条线索。3 次不超过 0.1 秒，4 次不超过 0.5 秒。它不知道落在这两条边界之间的那个具体数字。目标位置是 `4 × 0.95 = 3.8`，从第 3 到第 4 走了 80%。按桶内线性插值会得到 `0.1 + (0.5 - 0.1) × 0.8 = 0.42`。若需要准确知道最慢那次花了多久，查原始日志。若要改善估算，在关心的耗时附近多设边界，并收集更充足的样本。

## 第四步，自己多做一个面板

在新建的个人练习仪表盘中添加可视化，选择 shelf-prom 对应的数据源。切到可直接输入 PromQL 的查询模式，粘贴下面的式子。保留原预置页面供对照。

```promql
sum(rate(shelf_http_requests_total{job="shelf"}[1m]))
```

选择时间序列图，单位为每秒请求数，标题写「全部查书请求」。同一时点的值应等于分状态面板两条曲线数值之和。数据为空时，先在 Prometheus 查原式，再检查 Grafana 数据源连接、UID、时间范围和面板检查器里的原始结果。两个程序若在不同容器里，127.0.0.1 各指各自的容器。

<details>
<summary>练习　如果桶边界换成 0.1 与 0.25 秒，而样本仍是前三次落在 0.1 以内、全部四次落在 0.25 以内，P95 估计是多少？</summary>

位置仍是 3.8，新上界更近。算得 `0.1 + (0.25 - 0.1) × 0.8 = 0.22` 秒，即 220 毫秒。数据本身无需变化，分桶就能影响估计。若要实际修改桶，先在隔离副本重启并采集新窗口，避免混用不同边界的旧序列。

</details>

本地结束时用 Ctrl+C 停止自己启动的程序，在最初输入密码的终端执行 `unset GF_SECURITY_ADMIN_PASSWORD`。

[新建仪表盘](https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/create-dashboard/)　·　[预置连接](https://grafana.com/docs/grafana/latest/administration/provisioning/)　·　[经典直方图](https://prometheus.io/docs/practices/histograms/)

## 换个情况，自己判断

Prometheus 查询得到失败比例 0.25，希望 Grafana 显示 25%。怎样避免面板出现 2500%？

- **A**　先把 0.25 乘以 100，再用 0 到 1 的百分比单位
- **B**　把查询窗口改成原来的百分之一就能修正单位
- **C**　保留 0.25，选择以 0 到 1 为输入的百分比单位

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 C。** 这个显示单位会把小数比例转换成百分数。也可以选择先换算，再用匹配的 0 到 100 单位。

**如果你选了 A**　先乘一次又在显示时乘一次，结果正好会放大到 2500%。

**如果你选了 B**　时间范围影响统计样本。修改显示单位才是在解决这次量纲问题。

</details>

---

**继续动手**　[Grafana 把错误比例、延迟和采集状态放在同一屏](../practice/02-grafana/README.md)　·　[独立完成一道变式](../practice/02-grafana/README.md#try-c0507)

**原始资料**　[grafana.com](https://grafana.com/docs/grafana/latest/fundamentals/dashboards-overview/)

[← Prometheus](prometheus.md)　·　[专题目录](README.md)　·　[日志聚合 →](log-aggregation.md)
