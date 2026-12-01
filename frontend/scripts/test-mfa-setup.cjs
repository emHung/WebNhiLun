const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const ts = require("typescript");
const source = fs.readFileSync(path.join(__dirname, "../lib/supabase/mfa-setup.ts"), "utf8");
const context = { exports: {} };
vm.runInNewContext(ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS } }).outputText, context);
const { verifiedTotp, prepareTotp } = context.exports;

test("factor listing failures do not turn into an empty setup screen", async () => {
  await assert.rejects(() => verifiedTotp({ listFactors: async () => ({ error: new Error("fixture") }) }));
});
test("existing verified factor is reused without enrollment or removal", async () => {
  const existing = { id: "verified", status: "verified" };
  const result = await prepareTotp({ listFactors: async () => ({ data: { totp: [existing], all: [existing] } }) });
  assert.equal(result.id, "verified");
  assert.equal(result.uri, null);
});
test("only stale NhiLun setup is replaced; unrelated factors are preserved", async () => {
  const removed = [];
  const all = [
    { id: "ours", status: "unverified", factor_type: "totp", friendly_name: "NhiLun" },
    { id: "other", status: "unverified", factor_type: "totp", friendly_name: "Another app" },
  ];
  const result = await prepareTotp({
    listFactors: async () => ({ data: { totp: [], all } }),
    unenroll: async ({ factorId }) => { removed.push(factorId); return {}; },
    enroll: async () => ({ data: { id: "new", totp: { uri: "otpauth://fixture-only" } } }),
  });
  assert.deepEqual(removed, ["ours"]);
  assert.equal(result.id, "new");
});
test("failed cleanup stops enrollment", async () => {
  await assert.rejects(() => prepareTotp({
    listFactors: async () => ({ data: { totp: [], all: [{ id: "ours", status: "unverified", factor_type: "totp", friendly_name: "NhiLun" }] } }),
    unenroll: async () => ({ error: new Error("fixture") }),
    enroll: async () => assert.fail("enrollment must not proceed"),
  }));
});
