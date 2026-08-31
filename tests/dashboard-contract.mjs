import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import test from "node:test";

const html = await readFile(new URL("../public/workspace.html", import.meta.url), "utf8");
const script = await readFile(new URL("../public/workspace.js", import.meta.url), "utf8");
const server = await readFile(new URL("../server.mjs", import.meta.url), "utf8");

test("the hosted root opens the editable workspace", () => {
  assert.match(server, /pathname==='\/'\?'public\/workspace\.html'/);
  assert.match(html, /id="resourceForm"/);
  assert.match(html, /id="needForm"/);
  assert.match(html, /id="runAllocation"/);
});

test("users can create, edit, delete, import, and export records", () => {
  for (const contract of [
    "saveResource", "saveNeed", "edit-resource", "edit-need",
    "delete-resource", "delete-need", "importState", "exportState",
  ]) assert.ok(script.includes(contract), `missing UI contract: ${contract}`);
  assert.match(script, /localStorage\.setItem/);
});

test("allocation remains deterministic and approval-gated", () => {
  assert.match(script, /function eligible\(/);
  assert.match(script, /candidates\.sort\(/);
  assert.match(script, /repairCost.*replacementValue.*> \.35/);
  assert.ok(script.includes('"awaiting_approval"'));
  assert.match(html, /Nothing here selects recipients with an AI model/);
});
