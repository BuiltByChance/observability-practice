# EFK 把读完一份文件换成持续接收新行

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/04-fluentd/README.md)　·　[独立练习](../practice/04-fluentd/README.md#try-c0513)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[单位、百分比、速率与分位数](basics/numbers.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 按行读日志、拆列和求和](basics/py-table.md)

**需要时回看**　[ELK Stack](elk-stack.md)　·　[Logstash](logstash.md)

书目服务运行整天，日志每隔几秒增长一行。放学时你想关掉采集程序，第二天再启动，从昨天读到的地方继续。如果下游暂时不可用，刚读到的那几行又应该放在哪里？

本课的 EFK 是 Elasticsearch、Fluentd 和 Kibana。沿用前两篇的搜索引擎和查看界面，把读取、整理、转发交给 Fluentd。前面 Logstash 选择的是标准输入，这次 Fluentd 选择持续跟踪文件。两种工具都有更多输入和输出选项，不能把这一次的选型当成产品的全部能力。

## 用纸画三栏

| 时刻 | 已读到哪里 | 暂存待发送 | 索引中已有的编号 |
| --- | --- | --- | --- |
| 初始 | 没读 | 无 | 无 |
| 读到 a、b 后下游暂不可用 | b | a、b | 无 |
| 恢复后两条写成功 | b | 无 | a、b |
| 读入 c、d 并写成功 | d | 无 | a、b、c、d |
| 再收到一次 c 并写成功 | 第二次 c | 无 | a、b、c、d |

输入读到哪、下游确认了哪些、搜索时能查到几份，是三个不同的问题。决定最后一行仍是四份的原因是这次写入使用固定文档 ID。

## 先在本机用几行 Python 重现

新建 `send.py`，运行 `python send.py`，不需要服务。

```python
pending = []
index = {}
for line_number, event in enumerate(["a", "b", "c", "d", "c"], start=1):
    pending.append(event)
    if line_number >= 3:
        for item in pending:
            index[item] = line_number
        pending.clear()
    print(line_number, len(pending), len(index))
```

`enumerate` 帮每条输入标上行号，`start=1` 表示从 1 开始。`append` 先放进待发送列表。本例在第三条到达时模拟下游恢复，才把列表里的每个编号写到字典里，然后清空待发送列表。三列数字依次为 `1 1 0`、`2 2 0`、`3 0 3`、`4 0 4`、`5 0 4`。同一个 c 后一次会替换前一次。这里的行号只是教学用，实际位置文件会记录读取偏移等信息。

## 在同一份数据上比较

完成上一课后，按 04-fluentd 的配套步骤把同样四行送到 shelf-fluent-lab。在 Kibana 选这个新视图，输入 `pipeline: "fluentd" and status: 503`。切回 shelf-elk-lab，改成 `pipeline: "logstash" and status: 503`。两边应当都是 lab-c。若用覆盖两个索引的视图一起统计，同一批练习数据可能会计两次。

<details>
<summary>想一想　Python 模拟程序在第 2 行输入之后突然退出，内存里的 a、b 还在吗？</summary>

不在。若读的位置已经持久化而待发送的数据只存在内存，重启后就可能跳过它们。要评估缓冲如何落盘、什么时候确认、失败怎样重试以及怎样处理重复。下一篇沿着一份真实配置寻找这些位置。

</details>

## 换个情况，自己判断

把一次性导入换成持续采集新日志的 EFK。采集暂停后，希望重启不会总从文件开头重读。主要应检查什么？

- **A**　在目标索引中给每一行都加同一个日期
- **B**　只修改 Kibana 的浏览器主题
- **C**　检查 Fluentd 是否保存了日志文件的读取位置

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 C。** EFK 里负责尾随文件的采集器需要知道自己已读到哪里，重启时才能按对应位置继续。

**如果你选了 A**　事件日期能帮助查找时间范围，不能替采集器保存字节读取进度。

**如果你选了 B**　显示主题和采集程序读取源文件的位置没有关系。

</details>

---

**继续动手**　[EFK 追踪新增行，区分读取位置和写入确认](../practice/04-fluentd/README.md)　·　[独立完成一道变式](../practice/04-fluentd/README.md#try-c0513)

**原始资料**　[docs.fluentd.org](https://docs.fluentd.org/container-deployment/kubernetes)

[← Kibana](kibana.md)　·　[专题目录](README.md)　·　[Fluentd →](fluentd.md)
