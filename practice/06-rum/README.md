# 06　给 LogRocket 和 New Relic 定义同一个可核对的页面动作

[← 上一章](../05-browser/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-06)

**验收目标**　能用固定事件和字段设计一次浏览器观测，区分会话回放、趋势分析与异常调查，先在离线测试中检查采集边界。

**部分实测**　两个真实 SDK 的浏览器入口已打包。Node 测试用替身验证同意条件、参数筛选与事件次数。未初始化远程项目、回放会话或发送数据

<details>
<summary>本章文件 · 5 份</summary>

- [.gitignore](.gitignore)
- [integrations.mjs](integrations.mjs)
- [package.json](package.json)
- [policy.mjs](policy.mjs)
- [policy.test.mjs](policy.test.mjs)

</details>

<a id="learn-f0706"></a><a id="learn-f0707"></a>

**先读懂这一步**　[LogRocket](../../learn/logrocket.md)　·　[New Relic](../../learn/new-relic.md)

<details>
<summary>先修回顾与原始资料 · LogRocket / New Relic</summary>

**LogRocket**　LogRocket 可通过记录 DOM 及其变化重建会话，帮助理解错误发生前后用户进行了哪些操作、界面显示了什么。

[docs.logrocket.com](https://docs.logrocket.com/reference/dom)　·　[独立练习](#try-f0706)

**New Relic**　New Relic 的浏览器监测通过页面端代理收集加载、交互、异步请求和 JavaScript 错误等信息，便于从整体趋势下钻到具体页面。

[docs.newrelic.com](https://docs.newrelic.com/docs/browser/browser-monitoring/getting-started/introduction-browser-monitoring/)　·　[独立练习](#try-f0707)

</details>

一次查询慢了，想知道用户点了什么，可以在允许回放的测试环境看交互经过。想知道发布后慢请求比例是否普遍上升，要比较大量访问的分布。LogRocket 和 New Relic 都有多种功能。这个实验只练一个分工，前者在合规回放中定位操作，后者按页面动作看聚合趋势并记录 5xx 错误。

## 从字段约定开始

| 名称 | 例子 | 选取理由 |
| --- | --- | --- |
| BookLookup | 固定动作名 | 便于跨版本比较，无须把原始书名放进事件名 |
| route | books | 只保留路由类别 |
| group | 2xx 或 5xx | 统计业务成功与故障大类 |
| durationMs | 214 | 毫秒整数，样例超过 60000 截断，长尾会受此影响 |
| slow | true | 先约定包括 200 毫秒的边界，便于手工验收 |

不传原始 URL、搜索词、响应体、Cookie、邮箱或输入框内容。自定义属性的筛选只涵盖本模块主动传出的字段。SDK 还可能自动采集页面地址、错误、DOM、网络与性能数据。真实接入前要结合具体版本单独检查每条采集路径、授权、留存和访问范围。

## 本地执行，不连接平台

```sh
npm install
npm test
npm run build
```

测试应有两条通过。build 编译 [integrations.mjs](integrations.mjs) 和实际 SDK，生成浏览器分块。测试只执行无同意分支与本地替身，不会发起 SDK 初始化。练习默认不启用托管服务。

**[policy.mjs](policy.mjs)**

```js
export function attach({consent, sdk, project, agent}) {
  if (consent !== true) return () => {};
  sdk.init(project, {
    dom:{inputSanitizer:true, textSanitizer:true},
    network:{isEnabled:false},
    console:{isEnabled:false}
  });
  return function report({status, elapsedMs}) {
    if (!Number.isInteger(status) || status < 100 || status > 599 ||
        !Number.isFinite(elapsedMs) || elapsedMs < 0) return;
    const fields = {
      route:"books",
      group: Math.floor(status / 100) + "xx",
      slow: elapsedMs >= 200,
      durationMs:Math.min(Math.round(elapsedMs), 60000)
    };
    sdk.track("BookLookup", fields);
    agent.addPageAction("BookLookup", fields);
    if (status >= 500) agent.noticeError(new Error("Book service unavailable"), fields);
  };
}
```

这里用明确的 true 做初始化条件，LogRocket 打开输入与文本过滤，禁用网络和控制台捕获。真实应用还应对敏感片段使用 `data-private`，禁用或排除涉及隐私的页面。本章只演示初始化前门槛。如果用户之后撤回同意，需要按相应 SDK 的生命周期停止采集并验证实际网络行为。仅停止主动 track 不能证明录制已经停止。

**[integrations.mjs](integrations.mjs)**

```js
import { attach } from "./policy.mjs";

// 仅供有授权的测试站点集成。练习页和测试不调用此入口。
export async function activate({ consent, project, browserOptions }) {
  if (consent !== true) return () => {};
  if (!project || !browserOptions?.info || !browserOptions?.init || !browserOptions?.loader_config)
    throw new Error("Project configuration required");
  const [{default: sdk}, {BrowserAgent}] = await Promise.all([
    import("logrocket"),
    import("@newrelic/browser-agent/loaders/browser-agent")
  ]);
  const agent = new BrowserAgent(browserOptions);
  return attach({consent, sdk, project, agent});
}
```

## 有授权的项目怎样接入

- **LogRocket**　从应用设置取得项目标识，在只含假数据且允许录制的测试页初始化一次。先按隐私策略设置 DOM 和网络捕获，再用 track 发送 BookLookup。依次点击正常、慢速、失败按钮，按自定义事件筛选对应会话，检查交互顺序、遮罩边界和页面上可能出现的 URL 信息。若找不到会话，先看初始化是否发生在操作之前，再检查采样、脚本加载和浏览器拦截情况。
- **New Relic Browser**　从测试应用的 Browser 设置取得与版本匹配的 init、info、loader_config，使用厂商提供的浏览器配置，避免在前端提供后台用户密钥。创建 BrowserAgent 前审查自动采集与隐私选项。对每个受控请求调用 addPageAction，5xx 再调用 noticeError。检查报表的应用、时间范围和采样。若已有全站代理，避免重复加载多个实例。
- **接入业务**　由应用在获得许可并准备好允许的配置后调用 activate 一次，保存返回的 report。每次拿到响应时执行 `report({status: response.status, elapsedMs: elapsed})`。两个工具可分别接入，联合启用时还要衡量脚本体积与对页面的影响。

在 New Relic 的查询界面可按下式检查收到的 PageAction。把时间范围与测试窗口对齐，并限制到目标应用。平均值只能作概览，低样本量下的分位数应谨慎解释。

```sql
FROM PageAction
SELECT count(*), percentile(durationMs, 95)
WHERE actionName = 'BookLookup'
FACET `group`
SINCE 30 minutes ago
```

**[policy.test.mjs](policy.test.mjs)**

```js
import { test } from "node:test";
import assert from "node:assert/strict";
import { attach } from "./policy.mjs";
import { activate } from "./integrations.mjs";

test("no consent, no SDK methods", async () => {
  const noop = await activate({consent:false});
  noop({status:503, elapsedMs:100});
  attach({consent:false})({status:200,elapsedMs:10});
});

test("one lookup, two tools, a single synthetic error", () => {
  const calls = [];
  const sdk = {init: (p, opt) => {
    assert.equal(p,"demo");
    assert.deepEqual(opt.dom,{inputSanitizer:true, textSanitizer:true});
    assert.equal(opt.network.isEnabled,false);
    assert.equal(opt.console.isEnabled,false);
  },track:(n, x) => calls.push(["track",n,x])};
  const agent = { addPageAction:(n, x) => calls.push(["action",n,x]),
    noticeError:(e, x) => calls.push(["error",e.message,x]) };
  const report = attach({consent:true, sdk, agent, project:"demo"});
  report({status:200,elapsedMs:213.6, url:"omit",email:"omit"});
  report({status:503,elapsedMs:15, input:"omit"});
  report({status:50,elapsedMs:2});
  report({status:503,elapsedMs:NaN});
  assert.deepEqual(calls.map(c=>c[0]),["track","action","track","action","error"]);
  assert.deepEqual(calls[0][2],{route:"books", group:"2xx", slow:true, durationMs:214});
  assert.equal(calls[4][2].group,"5xx");
  assert.ok(!JSON.stringify(calls).includes("omit"));
});
```

## 追加一个回归用例

给 report 依次传入 199、200、201 毫秒。期望 slow 为 false、true、true。再送入负数与 NaN，均不生成动作。若新增 build 字段，只允许有限的发布版本格式，同时确认伪造的 email、input 仍未透传。上线前应在测试账号与合成数据上核对实际网络内容、后台数据和退出同意后的行为。

[LogRocket 初始化](https://docs.logrocket.com/reference/init) · [DOM 处理](https://docs.logrocket.com/reference/dom) · [网络过滤](https://docs.logrocket.com/reference/network) · [自定义动作](https://docs.logrocket.com/reference/track) · [New Relic 浏览器 SDK](https://github.com/newrelic/newrelic-browser-agent) · [addPageAction](https://docs.newrelic.com/docs/browser/new-relic-browser/browser-apis/addpageaction/) · [noticeError](https://docs.newrelic.com/docs/browser/new-relic-browser/browser-apis/noticeerror/)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-f0706"></a>

### LogRocket

在 LogRocket 接入代码中找到「尚未同意」的分支，并验证敏感输入与网络内容的处理方式。

<details>
<summary>核对做法与结果</summary>

用模拟 SDK 证明未获同意时不会初始化或记录。获准时检查 DOM 遮盖、网络与控制台选项，只传限定的 BookLookup 字段。模拟测试还需与真实测试站回放抽查分开。

[回看讲解](#learn-f0706)

</details>

<a id="try-f0707"></a>

### New Relic

对 New Relic 的本地策略输入 200/199ms、200/200ms、503/301ms，分别记录动作与错误。

<details>
<summary>核对做法与结果</summary>

有效记录都生成 BookLookup 页面动作，slow 依次为假、真、真，只有 503 触发一次 noticeError。确认只使用状态组与受限耗时，未将原始用户标识作为聚合属性。

[回看讲解](#learn-f0707)

</details>

---

[← 上一章](../05-browser/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-06)
