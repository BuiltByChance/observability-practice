# 05　浏览器里点一次失败，用请求编号找到同一条服务端日志

[← 上一章](../04-fluentd/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-05)　·　[下一章 →](../06-rum/README.md)

**验收目标**　能区分浏览器体验与服务端耗时，在 fetch 里识别 HTTP 错误，控制错误事件包含的字段。

**实测**　Chrome 移动宽度、真实 Sentry 浏览器 SDK、内存 transport，验证 200、慢速 200、503、错误计数及日志关联。无外部事件上传

<details>
<summary>本章文件 · 5 份</summary>

- [.gitignore](.gitignore)
- [browser.js](browser.js)
- [demo.py](demo.py)
- [index.html](index.html)
- [package.json](package.json)

</details>

<a id="learn-f0704"></a><a id="learn-f0705"></a>

**先读懂这一步**　[前端监控](../../learn/real-user-monitoring.md)　·　[Sentry](../../learn/sentry.md)

<details>
<summary>先修回顾与原始资料 · 前端监控 / Sentry</summary>

**前端监控（Real User Monitoring，RUM）**　前端监控收集异常、性能与请求信息。真实用户监测在实际访问中采样，把指标和页面、版本、设备等维度关联起来。

[web.dev](https://web.dev/articles/vitals-field-measurement-best-practices)　·　[独立练习](#try-f0704)

**Sentry**　Sentry 可采集前端异常并呈现调用栈。Source Map 描述发布脚本与源文件的位置关系，帮助把压缩后的错误还原到可读代码。

[docs.sentry.io](https://docs.sentry.io/platforms/javascript/sourcemaps/)　·　[独立练习](#try-f0705)

</details>

## 两只时钟各自测了哪一段时间

用户看到的等待可能包含调度、网络、服务处理、响应下载、解析和渲染。本章用浏览器的 performance.now 记录从 fetch 发起到 JSON 解析完的耗时，服务端只计模拟处理部分。它们没有相同的起止点。不能直接把两者之差当成网络延迟，更不能把它当成页面渲染完成时间。

真实用户监控通常需要分版本、页面、设备或网络条件观察分布。本实验使用可重复的本地合成请求，不声称收集了真实用户数据。要为单次调查串起浏览器和服务端，使用响应头里的 X-Request-ID。该值适合检索日志，避免变成时间序列的高基数标签。

## 在本机运行

若第 01 章的服务仍在运行，先把那个进程停掉。本章在同一端口复用它的请求处理器，并多提供 [交互页](index.html) 和生成的脚本。不要移动兄弟章节目录。准备 Node 22+ 与 Python 3.11+。在本章目录执行。

```sh
npm install
npm run build
python demo.py
```

打开 [本机请求追踪页](http://127.0.0.1:8871/)。依次按三个按钮。正常和慢速都应返回 200，慢速多等约 200 毫秒。第三个返回 503，localErrorCount 从 0 到 1。复制 requestId，在本目录生成的 events.ndjson 中搜索。该行的状态也应是 503，与 lastEvent.tags.request_id 相同。若保留第 01 章的 Prometheus 配置，恢复服务后还会继续抓取本章的指标。

**[demo.py](demo.py)**

```python
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "01-metrics"))
from shelf import Shelf, ThreadingHTTPServer

class BrowserDemo(Shelf):
    def do_GET(self):
        assets = {"/": ("index.html", "text/html; charset=utf-8"),
                  "/app.js": ("app.js", "text/javascript; charset=utf-8")}
        if self.path in assets:
            name, mime = assets[self.path]
            self.send(200, (here/name).read_text("utf-8"), mime)
        else:
            super().do_GET()

if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8871), BrowserDemo).serve_forever()
```

## 读 Sentry 集成时看三道关

**[browser.js](browser.js)**

```js
import * as Sentry from "@sentry/browser";

const delivered = [];
Sentry.init({
  // 仅供 SDK 解析的虚构地址。自定义 transport 不会联网。
  dsn: "https://11111111111111111111111111111111@telemetry.invalid/1",
  defaultIntegrations: false,
  sendDefaultPii: false,
  beforeSend(e) {
    const rid = e.tags?.request_id;
    if (!/^[a-f0-9]{32}$/.test(rid || "")) return null;
    return {
      event_id: e.event_id, timestamp:e.timestamp, level:"error",
      message:"shelf unavailable",
      tags:{route:"books", status:"503", request_id:rid}
    };
  },
  transport() {
    return {
      async send(envelope) {
        for (const [header, item] of envelope[1]) {
          if (header.type === "event") delivered.push(item);
        }
        return {statusCode:200};
      },
      async flush() { return true; }
    };
  }
});

const result = document.querySelector("#result");
const buttons = document.querySelectorAll("button");
async function load(mode) {
  buttons.forEach(b => b.disabled = true);
  try {
    const start = performance.now();
    const response = await fetch("/books?mode=" + mode);
    const id = response.headers.get("X-Request-ID");
    await response.json();
    const elapsed = Math.round(performance.now() - start);
    if (response.status === 503) {
      Sentry.captureMessage("shelf unavailable", {
        level:"error", tags:{request_id:id}, extra:{sample:"omit-this-demo"}
      });
      await Sentry.flush(2000);
    }
    result.textContent = JSON.stringify({
      status:response.status, requestId:id, elapsedMs:elapsed,
      localErrorCount:delivered.length, lastEvent:delivered.at(-1) || null
    }, null, 2);
  } catch {
    result.textContent = "请求或解析失败，请检查本地服务与工作目录。";
  } finally {
    buttons.forEach(b => b.disabled = false);
  }
}
buttons.forEach(b => b.addEventListener("click", () => load(b.dataset.mode)));
```

1. **捕获点**　fetch 收到 503 仍会正常返回 Response，所以在读取响应后检查 status。网络断开和 JSON 解析失败走另一个分支。当前例子只上报受控的 503。真实工程要分开处理未捕获异常、接口错误与预期业务失败，避免同一事件既自动又手工记录。
2. **允许发送的字段**　beforeSend 只保留事件编号、时间戳、固定消息和三个标签。若没有受控格式的请求编号就丢弃该事件。刻意传入的 extra.sample 不应出现在最终事件里。这里为了检查字段主动关闭默认集成，放弃了自动栈、导航和环境信息的一部分。生产系统若需要它们，应逐项评估。
3. **事件去了哪里**　SDK 使用虚构 DSN，transport 把事件包放入页面内存并返回成功，没有调用远程收集接口。页面还限制了网络连接来源。刷新浏览器计数清空。此处验证的是事件生成、筛选和本机关联，未验证 Sentry 服务端归组、符号还原或告警。

**真实项目的下一步**　在组织授权的测试项目中使用项目 DSN 和受控发布版本，明确环境、采样与隐私策略。根据所需的堆栈还原设置构建产物和 source map 管理，并把上传凭据只放在受保护的构建环境。检查一条合成异常能否按版本和请求编号查到，核对事件内容，再决定是否用于真实访问。不要把练习里的内存通道当成已经接通远程平台。

## 独立验收

给服务增加可控的坏 JSON 响应。让页面区分「HTTP 状态错误」「解析错误」「请求没拿到响应」，三者各用不同的固定类型。不要把原始响应体直接粘进异常。继续让成功请求通过，故意移除 X-Request-ID，观察 beforeSend 丢弃该次事件的行为。想监测这类问题时，单独记录缺失计数，并让编号保持缺失。

[Sentry 事件过滤](https://docs.sentry.io/platforms/javascript/configuration/filtering/) · [传输层](https://docs.sentry.io/platforms/javascript/configuration/transports/) · [初始化选项](https://docs.sentry.io/platforms/javascript/configuration/options/)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-f0704"></a>

### 前端监控（Real User Monitoring，RUM）

按正常、慢速、失败各点击一次，同时记录浏览器用时和服务器日志的耗时。

<details>
<summary>核对做法与结果</summary>

按 X-Request-ID 配对。浏览器计时包含请求传输和读取正文等工作，服务计时范围不同。HTTP 503 仍可让 fetch 正常取得响应，业务层应单独检查状态。

[回看讲解](#learn-f0704)

</details>

<a id="try-f0705"></a>

### Sentry

给 Sentry 的本地事件附加一个无关字段，再试缺少合法请求编号的事件。

<details>
<summary>核对做法与结果</summary>

在 beforeSend 只重建允许发送的字段，额外数据应消失，非法编号返回 null。用内存 transport 核对事件数和 tags，不必把演示数据上传到外部系统。

[回看讲解](#learn-f0705)

</details>

---

[← 上一章](../04-fluentd/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-05)　·　[下一章 →](../06-rum/README.md)
