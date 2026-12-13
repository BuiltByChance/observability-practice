# 改错挑战 · 页面最慢的那次请求，恰好也是失败的那次吗

[专题首页](../../README.md)　·　[技术索引](../index.md)　·　[闭卷自测](../quiz.md)

**目标**　把重复采集的请求日志还原成一次次独立请求，分别计算错误占比、最慢请求与慢失败交集。

**实测**　Python 3.13。已验证初始实现触发失败，参考实现通过同一套 5 项检查。

## 先复现失败

工作目录 `practice/challenge`。运行环境为 Python 3.10+ 标准库。初始文件特意保留了问题，第一次出现失败属于预期。只改 [work.py](work.py)，保留 [检查程序](check.py) 作为对照。

一次读书目故障中，四个请求有一个返回 503，另一个耗时 400 毫秒。日志管道把 503 那行送了两遍，还夹着一条不同路径的请求。直接对所有行计数，错误占比和最慢请求都可能算错。

这里的数据严格限定为单服务的一次完成事件，`request_id` 每个请求唯一，重投内容一致。正式链路中的多个阶段、重试尝试和下游跨度会共享请求编号，需要用更细的事件标识。

```sh
python check.py
```

修好后用 `python check.py --answer` 对照。Windows 也可用 `py -3` 代替 python。

## 写下预测后再改

1. 先过滤 `service == "shelf"` 且 `route == "/books"` 的样本，再按 `request_id` 去重。输入中的每个元素都是解析好的日志字典，字段与第一章服务一致。
2. 返回 `(请求数, 5xx 占比, 最慢请求编号, 慢且失败的编号列表)`。比例用 0 到 1 的小数。耗时大于等于 300 毫秒算慢，最慢并列取编号字典序小的，列表按编号升序。4xx 不计入题目规定的服务错误。
3. 空窗口要返回 `(0, None, None, [])`。思考这个结果本身能否区分无流量和采集链路中断。

**[work.py](work.py)**

```python
def report(rows):
    if not rows:
        return 0, 0, None, []
    errors = [r for r in rows if r["status"] >= 400]
    slowest = max(rows, key=lambda r: r["elapsed_ms"])
    return len(rows), len(errors)/len(rows), slowest["request_id"], []
```

## 对照答案

<details>
<summary>先尝试自己修好，再展开看原因和参考代码</summary>

先确定统计单位和窗口。对完成事件按键去重，分子与分母才能属于同一群体。最慢请求通过原始耗时排序找到，失败与慢的交集需要逐事件比对。用总量直方图能估计延迟分位数，单靠它不能还原具体哪条日志的请求编号。还需结合抓取状态、独立流量计数和日志延迟判断空窗口。

**[answer.py](answer.py)**

```python
def report(rows):
    by_id = {r["request_id"]:r for r in rows
             if r["service"] == "shelf" and r["route"] == "/books"}
    if not by_id:
        return 0, None, None, []
    failed = [rid for rid, r in by_id.items() if 500 <= r["status"] < 600]
    worst = min(by_id, key=lambda rid: (-by_id[rid]["elapsed_ms"], rid))
    both = sorted(rid for rid in failed if by_id[rid]["elapsed_ms"] >= 300)
    return len(by_id), len(failed)/len(by_id), worst, both
```

</details>

## 再加一条测试

将第一章生成的 `events.ndjson` 复制到本目录。用 `[json.loads(line) for line in f if line.strip()]` 读取后交给函数。追加一份相同数据再算一次，要求结果不变。下一步加入第二个事件阶段，为唯一键增加阶段与序号。

[Prometheus 直方图与摘要](https://prometheus.io/docs/practices/histograms/)　·　[Python JSON 解析](https://docs.python.org/3/library/json.html)

**回到对应章节**　[01-metrics](../01-metrics/README.md)　·　[03-elk](../03-elk/README.md)　·　[04-fluentd](../04-fluentd/README.md)　·　[05-browser](../05-browser/README.md)

---

**全部文件**　[answer.py](answer.py)　·　[check.py](check.py)　·　[work.py](work.py)

[专题首页](../../README.md)　·　[技术索引](../index.md)　·　[闭卷自测](../quiz.md)
