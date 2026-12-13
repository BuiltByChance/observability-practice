# 04　EFK 追踪新增行，区分读取位置和写入确认

[← 上一章](../03-elk/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-04)　·　[下一章 →](../05-browser/README.md)

**验收目标**　能设置 tail 的位置文件、路由标签、缓冲和输出，证明一条重复行不会把四份请求摘要变成五份。

**实测**　Fluentd 1.18.0、Ruby 3.2、Elasticsearch 和 Kibana 9.5.7。真实追尾、文件缓冲、按 ID 写入和重复事件回放，Kibana 数据视图创建成功

<details>
<summary>本章文件 · 2 份</summary>

- [.gitignore](.gitignore)
- [fluent.conf](fluent.conf)

</details>

<a id="learn-c0513"></a><a id="learn-c0514"></a>

**先读懂这一步**　[EFK Stack](../../learn/efk-stack.md)　·　[Fluentd](../../learn/fluentd.md)

<details>
<summary>先修回顾与原始资料 · EFK Stack / Fluentd</summary>

**EFK Stack**　由 Elasticsearch、Fluentd、Kibana 组成的日志方案。Fluentd 常部署在节点侧，采集并丰富容器日志，再交给 Elasticsearch。

[docs.fluentd.org](https://docs.fluentd.org/container-deployment/kubernetes)　·　[独立练习](#try-c0513)

**Fluentd**　通过输入、过滤、标签路由、缓冲和输出插件组织事件流，常用于统一多个日志来源并转发到不同目的地。

[docs.fluentd.org · 1](https://docs.fluentd.org/)　·　[docs.fluentd.org · 2](https://docs.fluentd.org/configuration/buffer-section)　·　[独立练习](#try-c0514)

</details>

保留前一章的 Elasticsearch 与 Kibana。这里更换采集器，输入仍用同四行样本，输出写入独立索引 shelf-fluent-lab。EFK 指 Elasticsearch、Fluentd、Kibana 的组合。选择采集方案时先看文件轮转、过滤能力、持久化缓冲、数据格式和运维成本，不宜只比较名称。

## 从一个干净的位置文件开始

在独立 Linux 练习环境使用 Ruby 3.2、Ruby 开发头文件与编译工具，安装 `gem install fluentd -v 1.18.0 --no-document` 或相同版本的独立发行包。确保可用 `fluentd --version` 查看版本。进入本章全新副本，确保没有旧位置文件。服务端配置沿用上一章，仅在隔离本地网络练习。

```sh
python ../03-elk/inspect_logs.py create fluent
mkdir lab-buffer
cp ../03-elk/events.ndjson incoming.ndjson
fluentd --dry-run -c fluent.conf
fluentd --no-supervisor -c fluent.conf
```

最后一个命令在前台运行。只做配置检查时保留上一条单独的 dry-run 命令。本版本将 --no-supervisor 与 --dry-run 合用时会进入实际采集进程，调试时要注意这一点。

**[fluent.conf](fluent.conf)**

```nginx
<source>
  @type tail
  path incoming.ndjson
  pos_file lab-buffer/read.pos
  tag shelf.access
  read_from_head true
  <parse>
    @type json
    time_key unused_clock
  </parse>
</source>

<filter shelf.access>
  @type record_transformer
  remove_keys cookie,authorization
  <record>
    pipeline fluentd
  </record>
</filter>

<match shelf.access>
  @type http
  endpoint http://127.0.0.1:9200/shelf-fluent-lab/_doc/${request_id}
  http_method put
  content_type application/json
  <format>
    @type json
  </format>
  <buffer request_id>
    @type file
    path lab-buffer/out
    flush_mode immediate
    chunk_limit_records 1
    retry_max_times 3
  </buffer>
</match>
```

## 从输入走到输出

1. **source**　tail 读取新行。新文件且没有旧位置时从开头读，pos_file 记录已读到的文件位置。程序重启后一般会从记录的位置继续。重新复制同名文件时要留意文件身份和轮转方式。
2. **filter**　由 `shelf.access` 标签匹配。为每条记录补 pipeline 来源标记。这里的 time_key 特意不消费样本里的业务时间字段。真实日志若要把指定字段作为事件时间，要约定格式、时区和解析失败策略。
3. **match**　HTTP 输出使用 PUT 和事件 ID 拼接文档地址。演示里 ID 使用固定的、安全的短字符集。外部 ID 必须先校验与编码。每个块只含一条记录，以匹配单文档写接口。
4. **buffer**　文件缓冲保存待发送块。位置文件解决「输入读到哪」，缓冲与输出确认解决「到下游了吗」。位置前进不证明下游已可查询。练习设置最多三次重试，真实系统应设计磁盘容量、背压、故障告警、失败块处理与恢复流程。

## 重放一个事件

另开终端，在同一目录运行。采集为异步过程，等日志显示开始跟踪输入及写入完成后再核对。

```sh
python ../03-elk/inspect_logs.py verify fluent
sed -n '3p' ../03-elk/events.ndjson >>incoming.ndjson
sleep 3
python ../03-elk/inspect_logs.py verify fluent
python ../03-elk/inspect_logs.py view fluent
```

两次输出都应是 `{200: 3, 503: 1} slowest lab-b failed ['lab-c']`。新追加的行仍为 lab-c。计数不变来自目标索引里的确定性 ID。不能据此推断传输只进行了一次。实测已在 Kibana 创建数据视图，可用 `pipeline:"fluentd" and status:503` 复查。

**排错**　再次运行时没有历史输出，检查 read.pos 与文件变化。全无数据时依次核对当前目录、JSON 每行是否完整、tag 与 match、输出错误和索引映射。避免盲目清除位置文件引起重读风暴。练习用每个 request_id 分块会产生大量小块，生产大流量场景应采用合适的批量插件、受控分块与稳定 ID。完成后停止采集进程。

**改写题**　把 input 变成按小时滚动的文件。用两个不同文件分别写同一请求的不同阶段。先观察相同 ID 的覆盖，再把文档键改成事件 ID。此时应保留两条事件，同时保留共同的 request_id 便于查询。

[tail](https://docs.fluentd.org/input/tail) · [record_transformer](https://docs.fluentd.org/filter/record_transformer) · [HTTP 输出](https://docs.fluentd.org/output/http) · [缓冲配置](https://docs.fluentd.org/configuration/buffer-section)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-c0513"></a>

### EFK Stack

把 ELK 中的采集端替换为 Fluentd。两条管道使用同一批事件，怎样验证替换未改变结论？

<details>
<summary>核对做法与结果</summary>

写入独立索引，比较文档数、状态计数、最慢请求和失败编号。两边预期 3 个 200、1 个 503。pipeline 可不同，其他业务字段和时间单位应保持一致。

[回看讲解](#learn-c0513)

</details>

<a id="try-c0514"></a>

### Fluentd

重放一条已读事件，再重启 Fluentd。怎样区分位置文件、缓冲与下游去重？

<details>
<summary>核对做法与结果</summary>

pos_file 标记输入读到哪里，文件缓冲存放待输出内容，稳定文档地址让重复写入不增加摘要数。比较输入行数、缓冲与最终 _count。位置文件不能替代业务去重。

[回看讲解](#learn-c0514)

</details>

---

[← 上一章](../03-elk/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-04)　·　[下一章 →](../05-browser/README.md)
