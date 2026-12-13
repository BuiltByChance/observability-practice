# 02　Grafana 把错误比例、延迟和采集状态放在同一屏

[← 上一章](../01-metrics/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-02)　·　[下一章 →](../03-elk/README.md)

**验收目标**　会用文件配置数据源和仪表盘，诊断 25% 错误率与 420 毫秒 P95 能说明什么。

**实测**　Grafana 13.3.2 Linux、Prometheus 3.17.0。核对文件预置的数据源与仪表盘，实际通过 Grafana 数据源 API 执行四个面板查询

<details>
<summary>本章文件 · 5 份</summary>

- [.gitignore](.gitignore)
- [dashboards/shelf.json](dashboards/shelf.json)
- [provisioning/dashboards/shelf.yaml](provisioning/dashboards/shelf.yaml)
- [provisioning/datasources/shelf.yaml](provisioning/datasources/shelf.yaml)
- [run.sh](run.sh)

</details>

<a id="learn-c0507"></a>

**先读懂这一步**　[Grafana](../../learn/grafana.md)

<details>
<summary>先修回顾与原始资料 · Grafana</summary>

**Grafana**　用数据源查询、面板和仪表盘组织指标、日志等视图，可通过变量和统一时间范围对照多个维度的变化。

[grafana.com](https://grafana.com/docs/grafana/latest/fundamentals/dashboards-overview/)　·　[独立练习](#try-c0507)

</details>

## 先读问题，再看曲线

你需要同时回答四个问题。请求是否还在进来？失败是否变多？哪一段时间变慢？采集链路是否还活着？本章的 [可导入仪表盘 JSON](dashboards/shelf.json) 将每个问题放到一个面板。先完成前一章，保持 8871 与 9090 两个进程运行。用官方 Linux 发行包准备独立 Grafana 目录，设置 GRAFANA_HOME 为解压根目录。使用本章临时空目录，避免改动已有实例和数据。

## 让仪表盘找到数据

**[provisioning/datasources/shelf.yaml](provisioning/datasources/shelf.yaml)**

```yaml
apiVersion: 1
datasources:
  - name: Shelf Prometheus
    uid: shelf-prom
    type: prometheus
    access: proxy
    url: http://127.0.0.1:9090
    isDefault: true
    editable: false
    jsonData:
      httpMethod: POST
      timeInterval: 2s
```

数据源 UID 固定为 shelf-prom。仪表盘里每个查询引用这个 UID。`access: proxy` 代表由 Grafana 后端连接 Prometheus。两者在同一网络环境时可以用 127.0.0.1。若分属不同容器，要改为 Grafana 容器实际可达的服务地址。

**[provisioning/dashboards/shelf.yaml](provisioning/dashboards/shelf.yaml)**

```yaml
apiVersion: 1
providers:
  - name: Shelf Workshop
    folder: Shelf
    type: file
    disableDeletion: true
    allowUiUpdates: false
    updateIntervalSeconds: 10
    options:
      path: ${SHELF_PANELS}
```

提供者用路径变量 SHELF_PANELS 找到本章 dashboards 目录。路径由以下脚本设置，数据单独保存在 lab-state。通过环境交给新实例的管理员密码仅用于本地练习，用户登录名使用该发行包默认的 admin。不要把密码写进仓库或命令历史。

**[run.sh](run.sh)**

```bash
#!/usr/bin/env bash
set -euo pipefail
: "${GRAFANA_HOME:?Set GRAFANA_HOME to an extracted Grafana distribution}"
: "${GF_SECURITY_ADMIN_PASSWORD:?Set a temporary local admin password}"
export SHELF_PANELS="$PWD/dashboards"
export GF_PATHS_PROVISIONING="$PWD/provisioning"
export GF_PATHS_DATA="$PWD/lab-state/data"
export GF_PATHS_LOGS="$PWD/lab-state/logs"
export GF_PATHS_PLUGINS="$PWD/lab-state/plugins"
export GF_SERVER_HTTP_ADDR=127.0.0.1
export GF_SERVER_HTTP_PORT=3317
export GF_ANALYTICS_REPORTING_ENABLED=false
export GF_ANALYTICS_CHECK_FOR_UPDATES=false
export GF_ANALYTICS_CHECK_FOR_PLUGIN_UPDATES=false
export GF_PLUGINS_PREINSTALL_DISABLED=true
export GF_AUTH_ANONYMOUS_ENABLED=false
exec "$GRAFANA_HOME/bin/grafana" server --homepath="$GRAFANA_HOME"
```

```sh
read -r -s -p 'Temporary lab password: ' GF_SECURITY_ADMIN_PASSWORD
echo
export GF_SECURITY_ADMIN_PASSWORD
bash run.sh
```

打开 [本机仪表盘](http://127.0.0.1:3317/d/shelf-ops)，必要时登录并转到 Dashboards → Shelf。管理员初始密码只在新数据库初始化时生效。回到上一章目录再运行 `python traffic.py`，等待几轮抓取，保持最近五分钟时间范围。若通过预置文件维护面板，在 JSON 中修改并等待重新加载。不要期待面板上的临时编辑能永久覆盖受管理文件。

## 用算式核对显示

| 面板 | 单位 | 一组实际观测 | 判断 |
| --- | --- | --- | --- |
| 按状态码查看吞吐量 | 次/秒 | 200 与 503 的速率约为 3 比 1 | 窗口内请求次数相同不保证每秒曲线恒定 |
| 服务端 5xx 比例 | 0 至 1 按百分比展示 | 原值 0.25，显示 25% | 不要再乘 100 |
| P95 处理时延 | 秒 | 原值约 0.42 | 根据桶插值，不能据此找到具体用户 |
| 抓取是否成功 | 0 或 1 | 1 | 能访问指标端点，业务仍可能失败 |

**为何 P95 比实际最慢的样本还高**　假设四次中 3 次落在不超过 0.1 秒的桶，全部都落在不超过 0.5 秒的桶。目标秩为 3.8，线性插值到最后一段的 80%，即 `0.1 + 0.8 × (0.5 − 0.1) = 0.42`。在慢请求附近增加桶边界可以改善分辨率。稳定估计分位数还需要足够多的代表性样本。

## 排查空白面板

1. 在 Prometheus 本机查询页面先运行相同表达式。确认 job 标签、请求与窗口。低流量时再次制造流量，等两次以上采样。
2. 在 Grafana 的数据源页检查连接，观察服务器是否能访问目标。再核对面板 JSON 中的 UID。最后检查查询的时间范围与时区。
3. 用 Inspect 查看查询及返回数据。若查询原值正确而显示错误，检查单位、图例和转换。结束时 Ctrl+C 停止临时服务，运行 `unset GF_SECURITY_ADMIN_PASSWORD` 清除当前终端变量。

**改写题**　副本增加后按 instance 分组观察状态。把某个副本模拟成只有失败流量，比较两个比例的算术平均与「所有副本失败总量除以请求总量」。只有流量权重相同时两者才会自然一致。保存改后的 JSON 并验证重新加载后仍能显示。

[安装](https://grafana.com/docs/grafana/latest/setup-grafana/installation/debian/) · [文件预置](https://grafana.com/docs/grafana/latest/administration/provisioning/) · [经典直方图](https://prometheus.io/docs/practices/histograms/)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-c0507"></a>

### Grafana

在 Grafana 重建错误率和耗时面板。只有四次请求时，为什么 25% 和 420 毫秒不能直接描述某一次请求？

<details>
<summary>核对做法与结果</summary>

用一次失败除以四次得 25%。经典直方图的分位数取决于桶边界与插值，0.42 秒是估计值。先核对数据源 UID、时间范围、秒和毫秒换算，再与事件明细交叉验证。

[回看讲解](#learn-c0507)

</details>

---

[← 上一章](../01-metrics/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-02)　·　[下一章 →](../03-elk/README.md)
