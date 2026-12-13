# Elasticsearch 日志索引，先定字段，再找最慢和失败

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/03-elk/README.md)　·　[独立练习](../practice/03-elk/README.md#try-c0510)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[单位、百分比、速率与分位数](basics/numbers.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 按行读日志、拆列和求和](basics/py-table.md)

**需要时回看**　[ELK Stack](elk-stack.md)

你想做两件事。按 `lab-c` 完整匹配一条记录，再把所有记录按耗时从大到小排。一个字段适合「是否完全相等」，另一个需要比较数字的大小。把数据交给搜索引擎前，先说清这些字段各是什么类型。

## 建索引时声明了哪些事

打开 03-elk 下的 `inspect_logs.py`，找到 `if action == "create"`。`fields` 是 Python 字典，最后会变成 HTTP 请求的 JSON。字段和类型之间的约定叫 **mapping**。

| 字段 | 映射类型 | 用法 |
| --- | --- | --- |
| request_id、route、service、pipeline | keyword | 按完整标识筛选或分组 |
| status | integer | 比较 500 到 599 等整数范围 |
| elapsed_ms | float | 用数字大小排序，保留小数用时 |
| @timestamp、time | date | 时间筛选与时间范围统计 |

如果另有长篇错误描述，要按里面的词查找，可以使用适合全文检索的 text 类型。`dynamic: "strict"` 会拒绝映射里没声明的新字段，避免拼错名字后悄悄多出一列。它不会替你检查每个业务必填项，也不意味着完全禁止数值类型转换。负责采集的程序仍要验证输入。

脚本把这些信息用 PUT 发往 `/shelf-elk-lab`，索引名就在路径里。每条数据另有一个特殊标识 `_id`。这一课特意把它设为和 request_id 一样，两个字段仍然有各自的用途。

## 把一次搜索拆成三步

先按配套实作完成导入。可以直接用 `python inspect_logs.py verify elk`，也可以到本机 Kibana 的开发工具 Console，先执行下面的只读查询。首行给 Console 读，花括号以内才是 JSON 请求体。

```text
GET shelf-elk-lab/_search
{
  "size": 2,
  "query": {"term": {"pipeline": "logstash"}},
  "sort": [{"elapsed_ms": "desc"}],
  "aggs": {"codes": {"terms": {"field": "status"}}}
}
```

1. `term` 选中来源完全等于 logstash 的文档，共 4 条。手边只有文件时，先用上一课小程序构造同样的四条输入。
2. `sort` 给出排序，`desc` 让 221 排在 24 之前。`size: 2` 只把排在前面的两条作为命中明细交回来。沿 `hits → hits → 第一项 → _source` 读原始字段，应是 lab-b。
3. `aggs` 定义聚合，codes 是我们起的结果名。`terms` 把相同 status 的记录归一组。读 `aggregations → codes → buckets`，各桶里的 key 为 200 和 503，对应 doc_count 为 3 和 1。聚合针对所有命中，和只显示前两条明细不冲突。

注意 `term` 与 `terms` 在这里出现的位置。一个用在 query 中筛选文档，另一个用在 aggs 中分组统计。不要只凭单复数判断用途。

## 找出状态码大于等于 500 的记录

```text
GET shelf-elk-lab/_search
{
  "query": {"range": {"status": {"gte": 500}}},
  "_source": ["request_id", "status", "elapsed_ms"]
}
```

`range` 表示范围，`gte` 是大于等于。`_source` 列出需要返回的字段。固定样本只有 lab-c 符合，状态 503，耗时 12 毫秒。若要严格限定 5xx，可加上 `"lt": 600`。刚写入的文档需要刷新后才对搜索可见，实作脚本为固定小实验显式请求刷新，不要把每次写后强制刷新照搬到高流量服务。

## 为什么不能随意改脚本里的 size

配套脚本用 `hits[0]` 取最慢一条，并在返回的明细中筛出失败者。对四行样本，size 为 10 足够。若换成大批数据，失败者可能全在前十名之外，此时应单独用上面的范围查询，完整拉取还要正确分页。

<details>
<summary>动手题　把第一个查询的 size 设为 0，仍能算出 25% 吗？</summary>

可以。明细数组为空，聚合仍会统计四条命中。只对这组两种状态的样本，用 503 桶的 1 除以两个桶之和 4 即可。面对大量不同取值，terms 默认只返回有限的热门桶，应该另写明确的过滤统计并核对总数。

</details>

[term 精确匹配](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-term-query)　·　[range 范围](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-range-query)　·　[按字段分桶](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-terms-aggregation)

## 换个情况，自己判断

日志有耗时 9 和 120 毫秒，想按耗时排大小，同时按完整请求号 lab-17 精确过滤。字段怎样建更合适？

- **A**　把请求编号中的数字提出来当耗时排序
- **B**　两者都用字符串，按字符从小到大肯定是 9 再到 120
- **C**　耗时用数值字段，请求号用 keyword

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 C。** 数值字段有数值顺序，keyword 按完整值匹配。两个字段服务于不同的查询条件。

**如果你选了 A**　请求号是标识，17 未必和处理时间有任何关系。

**如果你选了 B**　按字符比较会先比较首字符，1 排在 9 前面，这和数值大小不同。

</details>

---

**继续动手**　[ELK 把散落日志变成能按请求编号调查的索引](../practice/03-elk/README.md)　·　[独立完成一道变式](../practice/03-elk/README.md#try-c0510)

**原始资料**　[elastic.co](https://www.elastic.co/docs/manage-data/data-store/mapping)

[← ELK Stack](elk-stack.md)　·　[专题目录](README.md)　·　[Logstash →](logstash.md)
