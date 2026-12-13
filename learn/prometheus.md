# Prometheus 从一行数字写到能区分两种故障的查询

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/01-metrics/README.md)　·　[独立练习](../practice/01-metrics/README.md#try-c0506)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[单位、百分比、速率与分位数](basics/numbers.md)　·　[配置文件、缩进、环境变量与占位符](basics/config.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)　·　[Bash 引号、变量、管道和参数](basics/bash.md)

**需要时回看**　[监控](monitoring.md)　·　[可观测性](observability.md)

书目程序能告诉你「我启动以来回复了 3 次 200」。半分钟后你想知道「刚才每秒处理了几次，哪部分失败了」。需要有人按时来读、记下每次读到的数和时间，再用查询把它们比较起来。

Prometheus 就可以做这件事。它定期向目标地址抓取指标，保存为**时间序列**，再用一种叫 PromQL 的查询语言选取、计算和汇总这些序列。先做最短的观察实验，再一步步写查询。

## 1　先看程序交出了什么

准备配套 01-metrics 的一份新副本，使用 Python 3.11 或更新版本。在终端 A 进入该目录并执行 `python shelf.py`。浏览器打开 `http://127.0.0.1:8871/metrics`。先别运行 traffic.py。找到这一行。

```text
shelf_http_requests_total{route="/books",status="200"} 0
```

从左向右读。`shelf_http_requests_total` 是指标名，`{...}` 里的 route 和 status 是**标签**，用来区分请求路径、响应状态。最右边的 0 是数值。另有一行 status 为 503。名字相同而标签组合不同，就会形成不同序列。

打开 shelf.py 找到 `counts[status] += 1`。某种状态每发生一次，那一格就加 1。这样的累计量叫计数器（counter），进程重启时可能归零。正在排队的请求数能上能下，适合用仪表值（gauge）。若想记下耗时分布，可以把次数按不同上界归入多个桶，称为直方图（histogram）。

## 2　启动定时读取的程序

从 [Prometheus 官方下载页](https://prometheus.io/download/) 获取对应系统的归档并解压。prometheus 是服务，promtool 用于检查配置和测试规则。确保命令在终端可用，或用可执行文件的完整路径。Windows 的 PowerShell 中，当前目录的程序通常要写成 `.\promtool.exe` 这种形式。

在终端 B 进入同一个配套目录。先看 prometheus.yml。`scrape_interval: 2s` 表示每两秒抓取一次。`job_name: shelf` 给这组采集目标起名。`targets` 下的地址是被读的程序，默认读 `/metrics`。启动前先检查。

```bash
promtool check config prometheus.yml
promtool test rules rules.test.yml
prometheus --config.file=prometheus.yml --storage.tsdb.path=prom-data --web.listen-address=127.0.0.1:9090
```

前两条都应成功。第三条让 Prometheus 从指定配置启动，数据放到新建的 prom-data，在本机 9090 端口接受查询。保持两个终端都开着。不要和旧实验共用数据目录。

## 3　先保障有一组基线，再制造请求

打开 `http://127.0.0.1:9090/`，在查询输入区粘贴下式，用表格或即时查询查看输出。

```promql
up{job="shelf"}
```

`up` 由 Prometheus 记录。出现 1 说明最近一次成功采到指标。等四至六秒，让它再采几次初始值。终端 C 进入同目录，执行 `python traffic.py`。等下一轮抓取后，马上在一分钟内依次试这些表达式，每框一条。

```promql
shelf_http_requests_total{job="shelf"}
```

干净启动、只跑一次脚本应看到 200 对应 3，503 对应 1。若计数已很大，比较脚本运行前后的差。`job`、`instance` 是采集时附上的标签，后者区分具体目标。与请求编号不同，这些标签的取值数量可控制。

```promql
sum by (status) (rate(shelf_http_requests_total{job="shelf"}[1m]))
```

由内向外读。先按 job 选出序列，`[1m]` 取过去一分钟的样本。`rate` 由计数器样本估算每秒平均增量，会处理观察到的重置并向时间边界推算。最后 `sum by (status)` 将相同状态的结果相加。先算每条再相加，才便于识别某一个实例重启。输出单位是次每秒，在这个例子中两个速率之比通常接近 3 比 1。

```promql
sum(rate(shelf_http_requests_total{job="shelf",status=~"5.."}[1m]))
/
sum(rate(shelf_http_requests_total{job="shelf"}[1m]))
```

`=~` 使用正则表达式匹配标签。`5..` 指数字 5 后跟两个任意字符。在状态码都是三位数字的前提下就选到了 5xx。上面两段分别是失败速率和总速率，除完得到约 0.25，即 25%。别把 3 和 1 再做平均。

若结果为空，先确认窗口里有足够多的抓取样本。若出现 NaN，可能是过去一分钟根本没请求，式子变成 0 除以 0。再运行一次 traffic.py，稍等下一轮抓取后重试。

## 4　给 P95 查单位和边界

```promql
histogram_quantile(0.95, sum by (le) (rate(shelf_http_duration_seconds_bucket{job="shelf"}[1m])))
```

这份经典直方图用 `le` 表示「小于或等于这个上界」。0.1 秒以内的请求，也会计入 0.5 秒以内的桶。各个桶是累计的，不能直接把桶计数相加。`by (le)` 保留这些边界，最外层函数估计第 95 百分位。下一篇会手算为什么实际慢请求约 0.2 秒，图上却可能显示 0.42 秒。

## 5　区分两种故障，再去看告警

1. 保持服务，重新运行 traffic.py。收到一次 503，`up` 仍为 1。询问的是不同问题，指标路径正常，查书路径可能失败。
2. 只对终端 A 按 Ctrl+C。等下次抓取后重新查 up，应为 0。此时服务无法提供指标，不能据此断言业务错误率恰为某个百分比。
3. 重新运行 shelf.py，观察 up 变回 1，累计计数从头开始。继续下一篇时保留 A、B 两个进程。

打开 `rules.yml`。`and on (job)` 让高失败率与足够请求量在同一 job 上同时满足。`for: 30s` 还要求持续满足 30 秒。`rules.test.yml` 用合成的时间序列验证高错误、低流量和正常流量。配置告警规则与给人发消息是两项工作，本例只做前者。

<details>
<summary>自己加一条监控抓取失败的规则，怎样避免把一次 503 误当成采集失败？</summary>

把下面的列表项放到 rules.yml 原有 rules 列表中，与第一条 `- alert` 对齐。运行 `promtool check config prometheus.yml`。若要在实验中生效，先停止本次的 Prometheus 进程，再按原命令启动并让它成功采样。

```yaml
      - alert: ShelfScrapeMissing
        expr: up{job="shelf"} == 0
        for: 30s
        labels:
          severity: warning
```

先制造 503，观察这条告警仍未触发。再停掉 shelf.py，等待抓取失败、首次评估以及完整的持续时间，在告警页检查 pending 到 firing。重新启动服务，等抓取与评估后恢复。如果采集目标本身从配置消失，可能连这条 up 序列都不再出现，需要另行监控预期目标是否存在。

</details>

[查询入门](https://prometheus.io/docs/prometheus/latest/querying/basics/)　·　[rate 与分位数](https://prometheus.io/docs/prometheus/latest/querying/functions/)　·　[告警规则](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/)

## 换个情况，自己判断

Prometheus 抓取目标的 up 为 1，同一服务刚刚有一次查书返回 503。两者是否矛盾？

- **A**　矛盾，up 为 1 保证所有网址返回 200
- **B**　矛盾，每次出现 503 都会让整个进程立刻退出
- **C**　不矛盾，指标端点可抓取，业务端点仍可能报错

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 C。** up 表达这次采集是否成功。查书请求的失败需要看业务状态计数等信号。

**如果你选了 A**　抓到指标只能证明抓取本身成功，无法替其他请求担保。

**如果你选了 B**　进程可以在继续运行时主动对某条请求返回暂不可用。

</details>

---

**继续动手**　[从四次书目请求看出错误、慢响应和抓取中断](../practice/01-metrics/README.md)　·　[独立完成一道变式](../practice/01-metrics/README.md#try-c0506)

**原始资料**　[prometheus.io · 1](https://prometheus.io/docs/introduction/overview/)　·　[prometheus.io · 2](https://prometheus.io/docs/practices/naming/)

[← 可观测性](observability.md)　·　[专题目录](README.md)　·　[Grafana →](grafana.md)
