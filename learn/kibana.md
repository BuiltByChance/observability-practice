# Kibana 用三次筛选核对一次“慢且失败”的猜测

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/03-elk/README.md)　·　[独立练习](../practice/03-elk/README.md#try-c0512)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)　·　[配置文件、缩进、环境变量与占位符](basics/config.md)　·　[Bash 引号、变量、管道和参数](basics/bash.md)　·　[进程、日志、端口、磁盘与容器](basics/ops.md)

**需要时回看**　[Elasticsearch 日志索引](elasticsearch-logs.md)　·　[Logstash](logstash.md)

现在 Elasticsearch 里已有四条记录。你想不用写长 JSON 就找出失败者，还希望把筛选后的字段和时间范围留给明天复查。Kibana 提供查询、浏览、可视化等界面。先用其中的 Discover 看原始记录。

## 选对查询对象

按 03-elk 配套实作把四行导入，确认 `python inspect_logs.py verify elk` 已通过。保持 Elasticsearch 和本机 Kibana 在独立练习环境运行。首次在 03-elk 目录执行 `python inspect_logs.py view elk`。这个命令调用 Kibana API，以 `shelf-elk-lab` 作为数据视图的名字和目标。若已有视图，直接复用。

在浏览器访问 `http://127.0.0.1:5601/`，从导航找到 Discover。若界面提供多种模式，选择按数据视图浏览与 KQL 筛选的模式。选中 shelf-elk-lab，清空已有过滤条件。这组固定样本没有绑定默认时间筛选字段。先确认能找到四条，再从字段列表把 request_id、status 和 elapsed_ms 加到可见列。

## 逐次替换输入框里的内容

KQL 是 Kibana Query Language。在这里用来筛选哪些文档符合条件。每次把上一条查询替换掉，执行搜索。先在纸上预测剩几行。

```text
service: "shelf" and status >= 500
```

`字段: 值` 筛选这个字段上的值，`and` 要求两项都成立。状态不小于 500 的只有 lab-c。展开这一行，看到 503 和 12 毫秒。请记下编号。

```text
status: 200 and elapsed_ms >= 200
```

前一个 200 是成功的状态码，后一个 200 是毫秒。只有 lab-b 同时满足，耗时 221。现在你能说「有一次慢成功和一次快失败」。单凭这两行还无法解释失败的内部原因。

```text
request_id: "lab-c"
```

字段用了 keyword 映射，带引号的值是要查的完整编号。用单条请求的编号反查，是从浏览器反馈回到服务日志的常用步骤。清空筛选，尝试按 elapsed_ms 降序排列，第一行应当是 lab-b。

## 再做一张能重复看的图

在有保存权限的个人练习空间，用可视化编辑器创建按 status 分组的柱状图。选择同一数据视图，把横轴设为 status 字段的热门值，把纵轴设为记录数。去掉前面的 KQL 条件，否则可能只剩一根柱子。确认 200 一组高 3，503 一组高 1。给图起名「四条查书记录的状态」，保存到自己的练习仪表盘。

KQL 负责把不符合条件的记录排除，排序由表格控制，计数聚合由图表配置决定。若切换到 ES|QL 模式，输入语言和操作方式会改变。以上 KQL 不能直接作为 Elasticsearch 的 JSON 请求体。

## 结果空白时

从最小问题查起。在原目录再次执行 verify 确认证据还在。核对数据视图是否误选了下一课的 shelf-fluent-lab。清掉既有的固定筛选和 KQL，检查时间窗口、默认时间字段及浏览权限，再逐个加回条件。真实日志最好保留业务发生时间和采集时间，固定四行实验不能代表过去五分钟的流量。

<details>
<summary>自己写一条　要同时找出服务器错误或耗时至少 200 毫秒的请求，且服务必须是 shelf，该怎么写？</summary>

`service: "shelf" and (status >= 500 or elapsed_ms >= 200)`。括号让两个备选条件成为一组。结果是 lab-b 和 lab-c。如果误写成第二个 and，固定样本中没有同时又慢又失败的记录。

</details>

[数据视图](https://www.elastic.co/docs/explore-analyze/find-and-organize/data-views)　·　[KQL 写法](https://www.elastic.co/docs/reference/query-languages/kql)　·　[Lens](https://www.elastic.co/docs/explore-analyze/visualize/lens)

## 换个情况，自己判断

在 Kibana 同一批记录中，筛选 status &gt;= 500 有 1 条，筛选 elapsed&#95;ms &gt;= 200 有 1 条，两条件用 AND 却是 0 条。说明什么？

- **A**　满足两个条件的是不同的记录
- **B**　必然是同一个请求先慢后失败
- **C**　应该把两次的 1 相加，AND 的结果必定为 2

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 A。** AND 只保留同一条记录同时满足两项的情况。两个非空集合可以没有交集。

**如果你选了 B**　若同一条记录两个字段都过线，交集至少有一条。

**如果你选了 C**　相加没有表达交集。要找满足任意一条的记录应研究 OR。

</details>

---

**继续动手**　[ELK 把散落日志变成能按请求编号调查的索引](../practice/03-elk/README.md)　·　[独立完成一道变式](../practice/03-elk/README.md#try-c0512)

**原始资料**　[elastic.co · 1](https://www.elastic.co/docs/explore-analyze/dashboards)　·　[elastic.co · 2](https://www.elastic.co/docs/explore-analyze/discover)

[← Logstash](logstash.md)　·　[专题目录](README.md)　·　[EFK Stack →](efk-stack.md)
