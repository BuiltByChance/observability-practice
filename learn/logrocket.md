# LogRocket 先记录一次可查找的操作，再理解会话回放

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/06-rum/README.md)　·　[独立练习](../practice/06-rum/README.md#try-f0706)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)　·　[函数、参数、返回值、箭头与回调](basics/functions.md)　·　[Node.js、npm、模块和 import](basics/modules.md)　·　[Promise、then、await 和错误处理](basics/async.md)

**需要时回看**　[前端监控](real-user-monitoring.md)

有十位读者都说查书按钮没反应。有人只点了一次，有人点了三次，还有人先看见错误再点重试。光看一个 503 总数，没法恢复每个人的操作顺序。

LogRocket 提供会话回放、错误分析等能力。**会话**是按工具规则归在一起的一段访问。回放通过记录页面结构变化、交互等信息来重建访问过程，不等同于直接录制一段屏幕视频。一个**自定义事件**可以给「进行了一次查书」打一个可查找的标记。

## 先决定那一刻叫什么

这一课把业务动作叫 BookLookup。在浏览器拿到结果和用时后记录一次。事件名保持固定，作为附加信息的属性只挑下面四项。

| 属性 | 示例 | 用途 |
| --- | --- | --- |
| route | books | 确认功能入口 |
| group | 5xx | 响应的大类 |
| slow | false | 是否达到 200 毫秒 |
| durationMs | 15 | 便于区分有多慢 |

读者输入的书名不影响我们回答这次问题，因而不放进事件。记录位置也很重要。这次在收到结果时记录，所以不能靠它确定一次完全没有收到响应的尝试。如果要研究「按了几次」，还需设计单独的点击信号或在有权限的回放中核对。

## 不连接真实平台，先做一只接收调用的替身

在 06-rum 目录新建 `record.mjs`。使用 Node.js 22 或 24，运行 `node record.mjs`。这段只调用同目录的 policy.mjs，不需要真实项目标识。

```js
import { attach } from "./policy.mjs";

const calls = [];
const sdk = {
  init(project, options) {
    console.log(project, options.dom.inputSanitizer, options.network.isEnabled);
  },
  track(name, fields) {
    calls.push({name, fields});
  }
};
const agent = {addPageAction() {}, noticeError() {}};
const report = attach({consent:true, sdk, agent, project:"demo"});
report({status:200, elapsedMs:213.6, search:"omit"});
report({status:503, elapsedMs:15});
console.log(JSON.stringify(calls));
```

`import { attach }` 取出模块按名字导出的函数。`sdk` 是我们写的普通对象，只提供两个同名方法。`init` 负责显示接到的初始化参数，`track` 把接到的动作记进列表。`{name, fields}` 是 `{name:name, fields:fields}` 的简写。`agent` 给另一款工具留两个空函数，让本次观察集中在 LogRocket。

`attach(...)` 返回一个函数，我们叫它 report。后面两次加括号才是在调用它。第一行应看到 `demo true false`。下一行有两个 BookLookup，第一个是 2xx、slow 为 true、耗时取整为 214，第二个是 5xx、slow 为 false、耗时 15。搜不到字符串 omit，说明练习里的主动事件没有照搬输入。

## 再读一次正式接线的位置

- `integrations.mjs` 的 activate 先判断是否允许初始化，只有明确同意且配置完整才动态导入 SDK。`await import(...)` 表示到需要时再加载模块。实作的自动测试不会执行真实项目初始化。
- `policy.mjs` 调用 `sdk.init(project, options)`，这里对输入与文本使用过滤选项，关闭网络详情及控制台捕获。`sdk.track("BookLookup", fields)` 把动作和属性交给 SDK。
- DOM 就是浏览器维护的页面节点结构。页面遮罩、网络数据过滤、控制台信息是不同通道。`data-private` 可以用在指定的敏感页面区域，但不能由此推断所有渠道都不含隐私。

## 如何在获准的测试项目里确认回放有用

使用只含合成数据的测试页，按项目配置接入后，依次完成正常、慢速、失败三个查询。用自定义事件筛选 BookLookup，找对应的测试会话，核对动作先后顺序、按钮是否可点击、错误提示是否出现。确认输入框、页面文本、网络与控制台没有泄露不应记录的信息。找不到记录时，分别检查是否真正初始化、项目标识、采样及浏览器加载情况。

本地替身没有回放能力。运行 `npm install`、`npm test`、`npm run build` 可以进一步验证策略和浏览器代码的打包。真实接入还需按项目授权决定页面范围，并验证用户撤回同意后如何停止已启动的采集。

<details>
<summary>改一处　把 consent 改成 false，原程序为什么还能继续调用 report？</summary>

attach 的开头返回了 `() => {}`，即一个可以调用但不做事的函数。此时不出现初始化输出，最后 calls 打印 `[]`。把 consent 改为字符串 `"true"` 也不会启用，因为源码要求它严格等于布尔值 true。

</details>

[初始化](https://docs.logrocket.com/reference/init)　·　[自定义事件与筛选](https://docs.logrocket.com/reference/track)　·　[网络采集选项](https://docs.logrocket.com/reference/network)

## 换个情况，自己判断

LogRocket 的 BookLookup 事件只在收到查询结果后记录。某次回放中有人点击两下，却只有一条事件。能否推出只点击过一次？

- **A**　不能，事件代表收到了查询结果，另一次可能尚未完成
- **B**　能，回放中的第二次点击一定是第二个用户
- **C**　能，一条结果事件在任何情况下都必然对应全部点击

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 A。** 先核对记录发生的时机。要直接回答点击次数，应使用有相应授权且数据范围合适的点击记录。

**如果你选了 B**　同一用户可以重复操作，事件数没有提供切换用户的证据。

**如果你选了 C**　在结果阶段记录会漏掉没有走到结果阶段的尝试。

</details>

---

**继续动手**　[给 LogRocket 和 New Relic 定义同一个可核对的页面动作](../practice/06-rum/README.md)　·　[独立完成一道变式](../practice/06-rum/README.md#try-f0706)

**原始资料**　[docs.logrocket.com](https://docs.logrocket.com/reference/dom)

[← Sentry](sentry.md)　·　[专题目录](README.md)　·　[New Relic →](new-relic.md)
