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
