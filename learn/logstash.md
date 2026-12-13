# Logstash 把一行文本洗成能入库的事件

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/03-elk/README.md)　·　[独立练习](../practice/03-elk/README.md#try-c0511)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)　·　[配置文件、缩进、环境变量与占位符](basics/config.md)　·　[Bash 引号、变量、管道和参数](basics/bash.md)　·　[进程、日志、端口、磁盘与容器](basics/ops.md)

**需要时回看**　[ELK Stack](elk-stack.md)　·　[Elasticsearch 日志索引](elasticsearch-logs.md)

假设一个程序写的是 `"elapsed_ms":"12"`，另一个写的是 `"elapsed_ms":12`。人看起来都是十二毫秒，程序读出的一个是文本，另一个是数字。要稳定排序，最好在写入前规定一套格式。

Logstash 按一条流水线处理事件。入口插件负责接收，过滤插件按规则筛选和改变字段，出口插件负责发给下游。配置写在配套 03-elk 的 `shelf.conf` 中，以下逐段对应这份文件。

## 先确认输入长什么样

```text
input {
  stdin { codec => json }
}
```

`stdin` 即标准输入，可以来自管道或文件重定向。`codec` 规定怎样把收到的数据解成事件。`=>` 在这份配置里连接选项名和选项值。每行 JSON 解开后就能通过 `[status]` 取字段。若把一个对象漂亮地缩进成五行再喂给按行读取的入口，这五行可能被当成五份不完整的数据。

## 看一个事件能不能留下

```text
if [service] != "shelf" or ![request_id] or "_jsonparsefailure" in [tags] {
  drop { }
}
```

最外层 if 判断是否要丢弃。`!=` 表示不相等，`or` 任一条件成立便进入，`!` 对后面的真假取反，`in` 检查是否包含某个标记。输入 `lab-c` 的服务是 shelf，有编号，JSON 解析也成功，因此不走 drop。这里的 `![request_id]` 不能验证编号一定是符合规范的非空字符串。真实链路还要明确校验格式，把坏数据计数和隔离。

读 `mutate` 块。`convert` 把 status 变成整数，elapsed_ms 变成浮点数。`add_field` 增加 pipeline 为 logstash，后续可以查出是哪条流水线写来的。`remove_field` 删除练习不需要的字段。入口要先限制可采集的内容，删掉几个已知字段无法覆盖所有隐私风险。

## 看它写到什么位置

输出里的 `hosts` 指向本机练习 Elasticsearch，`index` 给索引起名，`document_id => "%{[request_id]}"` 让 Logstash 用当前字段替换占位符。对第三行就是 lab-c。这个设计意味着重复投递同一份请求摘要时，仍写到同一个文档位置。

先按配套实作在隔离环境准备好目标索引，确认 B 窗口当前路径下有 `shelf.conf` 和 `events.ndjson`。实际运行的核心命令如下。

```bash
"$LOGSTASH_HOME/bin/logstash" -f "$PWD/shelf.conf" -w 1 <events.ndjson
python inspect_logs.py verify elk
```

`$LOGSTASH_HOME` 是提前指向解压目录的变量，`$PWD` 指当前目录。双引号让带空格的路径也作为一个参数。`-f` 指定配置文件，`-w 1` 给这条管线安排一个处理工作线程。`<` 把文件送入标准输入。等进程结束再验证，预期 200 有三条，503 有一条。

## 不想先写索引，怎样检查中间结果

在练习目录新建 `preview.conf`。从原文件复制完整的 input 和 filter 两块，仅用下面这段作唯一的 output。它把过滤后的事件打印在本机终端。只使用配套假数据。

```text
output {
  stdout { codec => rubydebug }
}
```

将运行命令中的文件名换成 `preview.conf`。在终端输出里核对 lab-c 的 status 是否是数字，pipeline 是否是 logstash。再单独准备一行 service 为 other 的 JSON，预期没有这条事件。Logstash 自己的运行消息与事件输出要分开看。

<details>
<summary>练习　为原始日志加 region 字段，为什么预览能看到它，正式写入却可能失败？</summary>

预览只做本地过滤和输出。配套 Elasticsearch 索引使用严格映射，还没有声明 region。应该先判断是否真的需要保存地区。需要时审查取值并更新映射，否则在入口或过滤阶段去掉它。检查输出插件的错误与目标索引计数，不能只看进程是否结束。

</details>

[条件与字段引用](https://www.elastic.co/docs/reference/logstash/event-dependent-configuration)　·　[mutate](https://www.elastic.co/docs/reference/logstash/plugins/plugins-filters-mutate)　·　[stdout](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-stdout)

## 换个情况，自己判断

Logstash 接到的 JSON 有时把 elapsed&#95;ms 写成 "12"，有时写成 12。要让后续统一按毫秒做数值比较，应在哪里处理？

- **A**　把字段重命名为 elapsed&#95;number 就会自动改变值类型
- **B**　把展示标签从毫秒换成秒，但数值全部保持原样
- **C**　解析结构后把字段规范成数值，检查转换失败的异常样本

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 C。** 相同外观可能对应不同类型。解析和类型转换分两步核对，才能确认后面读到的确实是数。

**如果你选了 A**　字段名只负责标识。原值的引号不会随改名自动消失。

**如果你选了 B**　这会造成数量单位错误，原有的类型混用也仍然存在。

</details>

---

**继续动手**　[ELK 把散落日志变成能按请求编号调查的索引](../practice/03-elk/README.md)　·　[独立完成一道变式](../practice/03-elk/README.md#try-c0511)

**原始资料**　[elastic.co](https://www.elastic.co/docs/reference/logstash)

[← Elasticsearch 日志索引](elasticsearch-logs.md)　·　[专题目录](README.md)　·　[Kibana →](kibana.md)
