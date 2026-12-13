# 前端监控，用户点了一次查书，浏览器等了多久

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/05-browser/README.md)　·　[独立练习](../practice/05-browser/README.md#try-f0704)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)　·　[函数、参数、返回值、箭头与回调](basics/functions.md)　·　[Node.js、npm、模块和 import](basics/modules.md)　·　[Promise、then、await 和错误处理](basics/async.md)

**需要时回看**　[可观测性](observability.md)

服务日志说「我只花了 12 毫秒」。读者却说「我等了半天」。先别判断谁错了。试着在纸上写下这次点击所经过的七个时刻。

```text
点击 → 点击处理函数开始 → 发出请求 → 服务端处理 → 收到响应 → 解析数据 → 屏幕出现结果
```

如果只在服务端计时，前后好多段都不在里面。**真实用户监控**（Real User Monitoring，RUM）让程序在实际使用的环境中记录性能、错误或业务动作，再看不同页面、版本、设备下的体验分布。这里用自己可重复触发的本机请求来学测量，不采集其他人的访问。

## 先找到一个已经能点的页面

使用完整配套目录，保留 05-browser 和 01-metrics 的相邻位置。先停止之前练习在 8871 上启动的 shelf.py，否则两个程序会争同一端口。用 Node.js 22 或 24、Python 3.11 以上，进入 05-browser 执行。

```bash
npm install
npm run build
python demo.py
```

第一条装入项目依赖。第二条把浏览器程序和使用的库合并为页面加载的 app.js。第三条启动提供页面与查书接口的本机服务。打开 `http://127.0.0.1:8871/`，点一次正常查询，再点延迟按钮。两个都应是 200，后者多等待约 200 毫秒。

## 把计时器单独拿出来

保持练习页打开，在该页的开发者工具控制台输入以下函数并调用。`fetch` 用到相对网址，所以需要在上述页面中运行。

```js
async function measure(mode) {
  const start = performance.now();
  const response = await fetch("/books?mode=" + mode);
  const body = await response.json();
  const end = performance.now();
  console.log(response.status, Math.round(end - start), body);
}
await measure("slow");
await measure("fail");
```

- `async` 说明函数能使用 await。`performance.now()` 读浏览器的高精度相对时钟，单位是毫秒。先存在 start，结束时再读一次，二者相减得到用时。
- `+ mode` 把参数拼进这个受控练习网址，传 slow 时本机程序会多等一会儿。第一个 await 等到拿到响应，第二个 await 等到正文读完并按 JSON 解析。`Math.round` 四舍五入到整数。
- `response.status` 取 HTTP 状态。即使 `503` 也可能正常得到 Response 和 `{error: "busy"}`。网络故障、无法解析 JSON 则可能抛错。需要分别检查状态和异常。

在源码 browser.js 里找到 `result.textContent`。程序先停表，再写屏幕。这里测到的是从执行 fetch 前到 JSON 处理完成的时间，没覆盖点击前排队或浏览器最终绘制。

## 让两边时钟对应同一次请求

回到页面点按钮，复制 requestId，在当前目录的 events.ndjson 搜索。比较页面的 elapsedMs 与服务端 elapsed_ms。它们的起止点不同，二者之差可能含调度、读响应和解析等，不能直接说是纯网络耗时。控制台单独调用的 measure 没有连接页面的状态显示或错误上报，这一点也可以对照验证。

## 页面整体还能测什么

LCP 关注主要大块内容何时呈现，INP 关注交互到下一次绘制的响应情况，CLS 关注画面是否发生意外位移。它们各自有专门的测量规则。刚才的一次 fetch 计时不能代替这三种指标。实际比较体验时，固定统计范围、版本及设备分组，结合样本量与分位数分析。避免把输入内容、完整网址和敏感身份作为普通观测字段。

<details>
<summary>练习　让服务器返回 200，但让响应体不再是合法 JSON。哪一行最先出问题？</summary>

拿到 Response 的第一步仍可能正常。`await response.json()` 在解析时会失败，因此原函数走不到最后的 console.log。可分开记录「收到了什么状态」与「解析成功没有」。用固定错误类型作记录，不把原始正文传到监控系统。

</details>

[Fetch 的错误处理](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch)　·　[性能时钟](https://developer.mozilla.org/en-US/docs/Web/API/Performance/now)　·　[网页核心指标](https://web.dev/articles/vitals)

## 换个情况，自己判断

浏览器从点击到显示结果用了 360 毫秒，服务日志显示处理只花了 12 毫秒。能断言网络就是 348 毫秒吗？

- **A**　可以直接认定后台日志一定写错了
- **B**　不能，还要量前端排队、解析和更新等时间
- **C**　可以，全部差值必然都是服务器传输正文的时间

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 B。** 两段测量的起点和终点不同。用请求标记对齐后，还要增加中间时间点才能进一步定位。

**如果你选了 A**　服务端只记自己处理的时段，两份数字完全可能同时正确。

**如果你选了 C**　点击后的等待和收到数据后的界面处理也会计入 360 毫秒。

</details>

---

**继续动手**　[浏览器里点一次失败，用请求编号找到同一条服务端日志](../practice/05-browser/README.md)　·　[独立完成一道变式](../practice/05-browser/README.md#try-f0704)

**原始资料**　[web.dev](https://web.dev/articles/vitals-field-measurement-best-practices)

[← Fluentd](fluentd.md)　·　[专题目录](README.md)　·　[Sentry →](sentry.md)
