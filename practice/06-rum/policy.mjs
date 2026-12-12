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
