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
