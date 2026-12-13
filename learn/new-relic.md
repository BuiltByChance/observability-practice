# New Relic 把每次查书变成可分组统计的页面动作

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/06-rum/README.md)　·　[独立练习](../practice/06-rum/README.md#try-f0707)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)　·　[函数、参数、返回值、箭头与回调](basics/functions.md)　·　[Node.js、npm、模块和 import](basics/modules.md)　·　[Promise、then、await 和错误处理](basics/async.md)

**需要时回看**　[前端监控](real-user-monitoring.md)　·　[LogRocket](logrocket.md)

如果要判断「最近半小时，慢查询主要发生在成功请求还是失败请求」，就得把每次查书都按同一格式记录，再按结果分组。New Relic Browser 能采集浏览器性能、错误等数据，也能通过 API 记录自己的业务动作。

## 一次查询，什么时候记几条

配套 06-rum 的 `policy.mjs` 中有两种方法。`addPageAction` 记录一个叫 BookLookup 的页面动作。`noticeError` 主动交给错误监测一条异常。本例把 5xx 当成需要额外观察的故障。动作和异常表示不同方面，不能把它们相加当作总查询量。

| 输入 | 记录的动作 | 额外记录的错误 |
| --- | --- | --- |
| 200，199 毫秒 | 2xx，slow 为 false | 无 |
| 200，200 毫秒 | 2xx，slow 为 true | 无 |
| 503，201 毫秒 | 5xx，slow 为 true | 一条 |
| 503，用时是负数 | 不记录，输入不合法 | 无 |

## 本机模拟代理接收

**代理**（agent）在这里指嵌入页面、负责观测与传送数据的库。我们先用普通对象接收同样的方法调用，把上表自动验一遍。新建 `actions.mjs`，和 policy.mjs 放在一起，用 `node actions.mjs` 运行。

```js
import { attach } from "./policy.mjs";

const actions = [];
const errors = [];
const sdk = {init() {}, track() {}};
const agent = {
  addPageAction(name, data) {
    actions.push({name, ...data});
  },
  noticeError(error, data) {
    errors.push([error.message, data.group]);
  }
};
const report = attach({consent:true, sdk, agent, project:"demo"});
for (const [status, elapsedMs] of [[200,199],[200,200],[503,201],[503,-1]]) {
  report({status, elapsedMs});
}
console.log(actions.map(x => x.slow));
console.log(actions.length, errors.length, errors[0][1]);
```

`...data` 把对象里的字段展开到新对象。`for ... of` 依次拿到四对数，左边的方括号把每对拆给状态和耗时。`map(x => x.slow)` 从每条动作抽出 slow，得到 `[false, true, true]`。`errors[0][1]` 是第一条错误里的第二项。第二行打印 `3 1 5xx`。

回到 policy.mjs。`Math.floor(status / 100) + "xx"` 对 503 先得到 5.03，向下取整得 5，再和文字拼成 5xx。`Number.isFinite` 拒绝 NaN 和无穷大。`Math.min(Math.round(elapsedMs), 60000)` 把结果限制到 60000 毫秒以内。slow 在舍入前判断，因此 199.6 毫秒可能存成 200，而 slow 仍是 false。制定统计口径时必须写清这一点。

## 从本机记录走到平台查询

`integrations.mjs` 中加载了 BrowserAgent。对已获授权且只含合成数据的测试应用，在 Browser 设置里取得适配该应用的配置，先审查自动采集选项，确认页面没有重复初始化的代理。调用 activate 并等待它返回 report，在拿到一次请求结果后调用一次 report。后台管理密钥不应带到浏览器。

平台收到 PageAction 后，可以用 NRQL（New Relic 的查询语言）按下面的思路读数据。选择对应的测试应用和时间范围。同一账户有多个应用时需要加上正确的应用筛选。

```sql
FROM PageAction
SELECT count(*), percentile(durationMs, 95)
WHERE actionName = 'BookLookup'
FACET `group`
SINCE 30 minutes ago
```

`FROM` 指明事件类别，`SELECT` 给出要算的项目。`count(*)` 数记录，`percentile` 估算耗时的第 95 百分位。`WHERE` 只保留指定动作名。`FACET` 按 group 属性将 2xx 与 5xx 拆开，字段外围的反引号用来明确标识属性名。`SINCE` 从三十分钟前看起。

若仅成功上报表格里的三条有效动作，应有两条 2xx、一条 5xx。小样本适合检查字段，不适合推断长期 P95。若问题是「慢的比例」，还要在每个分组中统计 slow 为 true 的条数并除以组内总数，本例手算分别是 1/2 和 1/1。P95 与慢请求占比是两个问题。

## 找不到事件时

先在本机确认动作函数有没有被调用。再看是否获得允许、是否完成真实代理初始化、应用和时间范围是否选对、查询里 actionName 是否完全一致。`npm test` 用替身验证行为，`npm run build` 只检验打包。两者都不能证明远端已经入库。

<details>
<summary>练习　追加 200、65000 毫秒，以及 503、NaN。最后会有几条动作和错误？</summary>

第一条合法，slow 为 true，保存的 durationMs 被截为 60000。第二条被过滤。共 4 条动作，仍然只有 1 条错误。若需要区分超过一分钟的极慢请求，可以单独设计一个被截断标志，再验证平台上的分组。

</details>

[页面动作](https://docs.newrelic.com/docs/browser/new-relic-browser/browser-apis/addpageaction/)　·　[错误记录](https://docs.newrelic.com/docs/browser/new-relic-browser/browser-apis/noticeerror/)　·　[NRQL 语法](https://docs.newrelic.com/docs/nrql/nrql-syntax-clauses-functions/)

## 换个情况，自己判断

按本课 New Relic 策略，一次合法的 503 查询记录一个页面动作和一条错误。共 3 次成功、2 次 503，一共查询了几次？

- **A**　5 次，另外有两条错误记录
- **B**　2 次，只计算错误记录
- **C**　7 次，把所有页面动作和错误相加

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 A。** 每次查询记一次动作。两个错误是其中两次的附加信息，把它们另当查询会重复计数。

**如果你选了 B**　错误记录只覆盖失败子集，三次成功查询也产生了页面动作。

**如果你选了 C**　同一次 503 同时出现在两个记录集合里，直接相加多算了两次。

</details>

---

**继续动手**　[给 LogRocket 和 New Relic 定义同一个可核对的页面动作](../practice/06-rum/README.md)　·　[独立完成一道变式](../practice/06-rum/README.md#try-f0707)

**原始资料**　[docs.newrelic.com](https://docs.newrelic.com/docs/browser/browser-monitoring/getting-started/introduction-browser-monitoring/)

[← LogRocket](logrocket.md)　·　[专题目录](README.md)
