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
