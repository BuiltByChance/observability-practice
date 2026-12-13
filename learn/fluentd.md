# Fluentd 追踪一条追加的日志，分清读到和送达

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/04-fluentd/README.md)　·　[独立练习](../practice/04-fluentd/README.md#try-c0514)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)　·　[配置文件、缩进、环境变量与占位符](basics/config.md)　·　[Bash 引号、变量、管道和参数](basics/bash.md)　·　[进程、日志、端口、磁盘与容器](basics/ops.md)

**需要时回看**　[EFK Stack](efk-stack.md)

打开 04-fluentd 的 `fluent.conf`，从最上面的 source 读到最后的 buffer。我们只跟一条输入走。它的请求编号是 lab-c，响应状态 503。

## 1　从哪里读

```text
<source>
  @type tail
  path incoming.ndjson
  pos_file lab-buffer/read.pos
  tag shelf.access
  read_from_head true
</source>
```

尖括号围出配置区段，带斜杠的结束标记表示这个区段到此为止。这是从原文件抽出的骨架，真实输入还需要里面的 parse 段。

`@type tail` 选择像持续查看文件末尾那样读取追加行的插件。`path` 选文件，`pos_file` 告诉它把读到的位置记到哪里。`read_from_head true` 让没有既有位置记录的新输入从开头读。已有有效位置时，重启通常接着原位置读。`tag` 给这些事件标上 shelf.access，方便让后面的规则找到它们。

`<parse>` 内指定 json。这里 `time_key unused_clock` 刻意不拿样本中真实业务字段当事件时间。想按日志发生时间查询，要先定字段名、时区和格式。

## 2　为什么下一段能接到它

`<filter shelf.access>` 与上面的 tag 对应。`record_transformer` 可以给记录增加、删除和修改字段。这里删掉两个不需要的顶层字段，并加上 `pipeline` 为 fluentd。若标签改成 shelf.other 而后两段不跟着改，这套规则就匹配不到了。

## 3　怎样发给 Elasticsearch

`<match shelf.access>` 选出该标签，`@type http` 让插件发 HTTP 请求。`endpoint` 末尾的 `${request_id}` 是占位符。它和下方 `<buffer request_id>` 中的分块键相呼应，当前这块会把编号放进目标路径，形成 `/shelf-fluent-lab/_doc/lab-c`。练习使用可直接放进路径的固定样本编号，实际外来编号要验证并正确编码。

`http_method put` 指定请求方法。`chunk_limit_records 1` 让一个待发送块只有一条记录，和单文档写入接口配合。`@type file` 的缓冲把待发数据写到指定文件路径。`flush_mode immediate` 争取尽快交给下游，`retry_max_times 3` 对失败重试次数设限。读位置前进，无法证明下游已经接收。文件缓冲也有容量上限，重试耗尽还需要检查失败记录。

## 4　跟着终端做一次回放

使用配套所列的隔离本机环境，准备好 Elasticsearch 和 Fluentd 1.18.0。在 04-fluentd 新副本用 Bash 执行，首次创建练习索引和目录的两步各做一次。

```bash
python ../03-elk/inspect_logs.py create fluent
mkdir lab-buffer
cp ../03-elk/events.ndjson incoming.ndjson
fluentd --dry-run -c fluent.conf
fluentd --no-supervisor -c fluent.conf
```

`..` 退到上一级目录，`mkdir` 建目录，`cp` 复制一份输入。`--dry-run` 单独做配置检查。最后一行在前台工作，保持运行。在另一个终端进入同目录，等初始输入写完后执行。

```bash
python ../03-elk/inspect_logs.py verify fluent
sed -n '3p' ../03-elk/events.ndjson >>incoming.ndjson
sleep 3
python ../03-elk/inspect_logs.py verify fluent
```

`sed -n '3p'` 只输出第三行。`>>` 把内容追加到文件末尾，单个 `>` 会覆盖文件。`sleep 3` 给异步处理留出三秒，实际就绪时间还要以采集日志为准。两次都应看见 200 有三条、503 有一条，失败是 lab-c。

<details>
<summary>练习　文件增加一行，结果仍然是 4，能证明追加那一行已经处理了吗？</summary>

不能。原样覆盖与根本没收到，在这里可能表现相同。可在练习副本里追加一条编号仍为 lab-c、elapsed_ms 改为 16 的合法记录，观察文档内容是否由 12 更新成 16，数量是否仍是 4。再追加原行恢复，核对内容。若没有变化，依次检查文件是否换了、读位置、标签、缓冲和出口错误。

</details>

[tail](https://docs.fluentd.org/input/tail)　·　[过滤插件](https://docs.fluentd.org/filter/record_transformer)　·　[HTTP 输出](https://docs.fluentd.org/output/http)

## 换个情况，自己判断

Fluentd 的位置文件已经前移，目标索引暂时还搜不到这条日志。下一步怎样区分“已读”和“已送达”？

- **A**　位置文件变大就等于目标已持久化并能立即搜索
- **B**　删除所有缓冲再等目标出现这条记录
- **C**　查缓冲与重试，再对照目标事件

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 C。** 位置文件说明源文件读到哪儿。事件还可能等待批量发送、重试或目标端刷新。

**如果你选了 A**　读取进度和目标接收结果发生在链条的不同环节，前者不能证明后者。

**如果你选了 B**　尚未送达的内容可能就在缓冲中，直接丢弃会损失排查和恢复所需的数据。

</details>

---

**继续动手**　[EFK 追踪新增行，区分读取位置和写入确认](../practice/04-fluentd/README.md)　·　[独立完成一道变式](../practice/04-fluentd/README.md#try-c0514)

**原始资料**　[docs.fluentd.org · 1](https://docs.fluentd.org/)　·　[docs.fluentd.org · 2](https://docs.fluentd.org/configuration/buffer-section)

[← EFK Stack](efk-stack.md)　·　[专题目录](README.md)　·　[前端监控 →](real-user-monitoring.md)
