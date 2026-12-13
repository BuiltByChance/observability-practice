# Sentry 从一次 503 追到经过筛选的错误事件

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/05-browser/README.md)　·　[独立练习](../practice/05-browser/README.md#try-f0705)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)　·　[函数、参数、返回值、箭头与回调](basics/functions.md)　·　[Node.js、npm、模块和 import](basics/modules.md)　·　[Promise、then、await 和错误处理](basics/async.md)

**需要时回看**　[前端监控](real-user-monitoring.md)　·　[可观测性](observability.md)

页面只说「查询失败」。维护者想知道是哪种错误、在哪个入口、对应哪一次后台请求。Sentry 这类工具可以把一次错误的信息组织成事件，供后续排查。要先确定什么值得记录，哪些信息不能随事件送出去。

配套用真正的 `@sentry/browser` 软件包，在本机页面内存里接收事件。全过程不用账号。可以看见浏览器怎样产生事件和过滤字段，云端归组、邮件通知、堆栈还原则要另外验证。

## 先做一次成功，再做一次失败

按照前端监控那篇在 05-browser 启动 demo.py，打开本机 8871 页面。先点「正常查询」，检查 `localErrorCount` 为 0。再点「模拟 503」，预期计数变 1。复制本次 `requestId`，在页面下方 `lastEvent.tags.request_id` 和同目录日志里各核对一次。

如果接口 503 了却没看到 JavaScript 报错，这是可能的。fetch 通常在取得 HTTP 响应后履行承诺。业务代码因此在得到 status 后主动捕获一条消息。

## 读源码时从捕获点倒着找配置

打开 browser.js，找到下面两句。它们在 `response.status === 503` 分支里，依赖上方已取出的 id。

```js
Sentry.captureMessage("shelf unavailable", {
  level:"error", tags:{request_id:id}, extra:{sample:"omit-this-demo"}
});
await Sentry.flush(2000);
```

点号表示取对象上的方法。第一个参数是固定的错误描述。第二个参数是对象，level 表示级别，tags 用简短的键和值标记上下文。extra 里故意塞入一个应该被移除的测试字段。`flush(2000)` 等待事件队列处理，最长等待参数为 2000 毫秒。本例等待只是为了方便立即检查结果。

`captureMessage` 用来主动记录一条消息。若在 `catch (error)` 中已经拿到真正的异常对象，通常考虑 `captureException(error)`，这样才有对应的异常类型与调用堆栈。要避免对同一错误自动记录一次又手工记录一次。

## 再往上找三道处理

1. `Sentry.init({...})` 初始化。DSN 描述接收项目，这里是虚构 .invalid 地址。为了控制实验，关闭默认集成并设置自定义传输。不要把这套设置误当成已经连通了远端项目。
2. `beforeSend(e)` 是发送前的回调。`e.tags?.request_id` 只有在 tags 存在时才继续取编号。`/^[a-f0-9]{32}$/` 要求从头到尾正好 32 个小写十六进制字符。`.test` 检查是否符合。无效时 `return null` 表示丢弃。有效时新建一个只含必要字段的对象，extra 不会被复制。
3. `transport` 返回负责交付的对象。SDK 把待发送内容装在 envelope 中。`for (const [header, item] of envelope[1])` 逐个把一对值拆开。若类型是 event，`delivered.push(item)` 将记录加到页面的列表。刷新后列表重新开始。

## 修改一个条件验证理解

只在练习副本，把 `const id = response.headers.get("X-Request-ID");` 暂时改成 `const id = "short";`。保存后重新运行 `npm run build`，刷新页面再点 503。HTTP 仍然失败，但编号无法通过筛选，计数应保持 0。恢复原行，重新构建、刷新、重试，计数应回到 1。这个反例解释了为什么「没有错误事件」不能证明服务没有错误。

## 真实错误栈怎么读

打包压缩后，浏览器可能只告诉你 app.js 某个很长的行号与列号。source map 是打包位置到原始源码位置的映射。实际工程要把匹配这次构建的文件和映射正确关联到平台，才能在有异常栈时定位到开发时的文件。这里主动发的是固定消息，还重建了字段列表，不能拿它验证堆栈还原。

<details>
<summary>练习　只点一次按钮却看到两条事件，应检查什么？</summary>

先看服务日志里究竟有几个请求编号。两个编号可能来自按钮被重复绑定或请求重试。若两条事件关联同一个请求，再看是否同时记录消息和异常，或手工捕获后又交给自动集成。检查事件编号和捕获位置，不要直接把面板数字除以二。

</details>

[筛掉不需要的事件](https://docs.sentry.io/platforms/javascript/configuration/filtering/)　·　[自定义传输](https://docs.sentry.io/platforms/javascript/configuration/transports/)　·　[浏览器 SDK 设置](https://docs.sentry.io/platforms/javascript/configuration/options/)

## 换个情况，自己判断

希望 Sentry 中的查书错误能关联本次后台请求，又无须保存读者输入的原始文字。哪种做法更合适？

- **A**　所有字段都删掉，只记录页面曾经出过错
- **B**　记录筛选过的错误、入口和关联标识
- **C**　把搜索框原文和请求全部内容都放到错误标题里

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 B。** 先限定为定位故障必需的字段，检查最终事件内容和其他自动采集项，再决定是否发送。

**如果你选了 A**　这虽减少了数据，却失去了把这次错误与后台请求连接起来的必要信息。

**如果你选了 C**　错误标题可能长期保留并被很多维护人员查看，原始用户输入并非本题所需。

</details>

---

**继续动手**　[浏览器里点一次失败，用请求编号找到同一条服务端日志](../practice/05-browser/README.md)　·　[独立完成一道变式](../practice/05-browser/README.md#try-f0705)

**原始资料**　[docs.sentry.io](https://docs.sentry.io/platforms/javascript/sourcemaps/)

[← 前端监控](real-user-monitoring.md)　·　[专题目录](README.md)　·　[LogRocket →](logrocket.md)
