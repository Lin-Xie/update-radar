import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const serverPath = path.resolve(__dirname, "..", "dist", "server.mjs");
const localDataPath = path.resolve(__dirname, "..", "..", "data", "updates.json");
const tmpStateDir = fs.mkdtempSync(path.join(os.tmpdir(), "aur-plugin-test-"));

const child = spawn(process.execPath, [serverPath], {
  env: {
    ...process.env,
    UPDATE_RADAR_LOCAL_DATA: localDataPath,
    UPDATE_RADAR_STATE_DIR: tmpStateDir,
    UPDATE_RADAR_REMOTE_URL: "",
  },
  stdio: ["pipe", "pipe", "pipe"],
});

let stderrBuf = "";
child.stderr.on("data", (chunk) => {
  stderrBuf += chunk.toString("utf8");
});

const pending = new Map();
let stdoutBuf = "";
child.stdout.on("data", (chunk) => {
  stdoutBuf += chunk.toString("utf8");
  let idx;
  while ((idx = stdoutBuf.indexOf("\n")) !== -1) {
    const line = stdoutBuf.slice(0, idx).trim();
    stdoutBuf = stdoutBuf.slice(idx + 1);
    if (!line) continue;
    const msg = JSON.parse(line);
    if (msg.id !== undefined && pending.has(msg.id)) {
      const { resolve } = pending.get(msg.id);
      pending.delete(msg.id);
      resolve(msg);
    }
  }
});

let nextId = 1;
function sendReq(method, params = {}) {
  const id = nextId++;
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      pending.delete(id);
      reject(new Error(`Timeout waiting for ${method}. stderr=${stderrBuf}`));
    }, 8000);
    pending.set(id, {
      resolve: (msg) => {
        clearTimeout(timer);
        resolve(msg);
      },
    });
    child.stdin.write(JSON.stringify({ jsonrpc: "2.0", id, method, params }) + "\n");
  });
}

function sendNotification(method, params = {}) {
  child.stdin.write(JSON.stringify({ jsonrpc: "2.0", method, params }) + "\n");
}

try {
  // 1. Initialize handshake
  const initRes = await sendReq("initialize", {
    protocolVersion: "2025-03-26",
    capabilities: {},
    clientInfo: { name: "smoke-test", version: "1.0.0" },
  });
  assert.ok(initRes.result?.serverInfo?.name === "update-radar", "Server name mismatch");
  assert.ok(initRes.result?.capabilities?.resources, "Missing resources capability");
  assert.ok(initRes.result?.capabilities?.tools, "Missing tools capability");
  sendNotification("notifications/initialized");

  // 2. Verify tools & Antigravity entrypoints metadata
  const toolsRes = await sendReq("tools/list");
  const tools = toolsRes.result?.tools || [];
  const openTool = tools.find((t) => t.name === "open_update_radar");
  assert.ok(openTool, "open_update_radar tool missing");
  assert.equal(openTool._meta?.ui?.resourceUri, "ui://update-radar/app.html");
  const entrypoints = openTool._meta?.["com.google.antigravity/ui"]?.entrypoints || [];
  assert.ok(entrypoints.some((e) => e.type === "aux_pane"), "Missing aux_pane entrypoint");
  assert.ok(entrypoints.some((e) => e.type === "global"), "Missing global entrypoint");

  const refreshTool = tools.find((t) => t.name === "radar_refresh_updates");
  assert.deepEqual(refreshTool?._meta?.ui?.visibility, ["app"]);
  const saveStateTool = tools.find((t) => t.name === "radar_save_ui_state");
  assert.deepEqual(saveStateTool?._meta?.ui?.visibility, ["app"]);
  const detailTool = tools.find((t) => t.name === "radar_get_item_detail");
  assert.deepEqual(detailTool?._meta?.ui?.visibility, ["app"]);
  const translateTool = tools.find((t) => t.name === "radar_translate_item");
  assert.deepEqual(translateTool?._meta?.ui?.visibility, ["app"]);
  const getCfgTool = tools.find((t) => t.name === "radar_get_llm_settings");
  assert.deepEqual(getCfgTool?._meta?.ui?.visibility, ["app"]);
  const saveCfgTool = tools.find((t) => t.name === "radar_save_llm_settings");
  assert.deepEqual(saveCfgTool?._meta?.ui?.visibility, ["app"]);
  const testCfgTool = tools.find((t) => t.name === "radar_test_llm_settings");
  assert.deepEqual(testCfgTool?._meta?.ui?.visibility, ["app"]);

  // 3. Verify UI Resource is single-file HTML with correct MCP App MIME type
  const resRead = await sendReq("resources/read", { uri: "ui://update-radar/app.html" });
  const content = resRead.result?.contents?.[0];
  assert.equal(content?.mimeType, "text/html;profile=mcp-app");
  assert.ok(content?.text?.includes("<!DOCTYPE html>"), "HTML missing doctype");
  assert.ok(!/<script[^>]+src=/i.test(content.text), "External script tag disallowed under default CSP");
  assert.ok(!/<link[^>]+rel=["']stylesheet/i.test(content.text), "External stylesheet disallowed under default CSP");
  assert.ok(Buffer.byteLength(content.text, "utf8") < 10 * 1024 * 1024, "App HTML exceeds 10 MiB");

  // 4. Call open_update_radar with empty {} (simulating entrypoint launch)
  const openRes = await sendReq("tools/call", { name: "open_update_radar", arguments: {} });
  const structured = openRes.result?.structuredContent;
  assert.ok(Array.isArray(structured?.items) && structured.items.length > 0, "Expected non-empty updates list");
  assert.ok(Buffer.byteLength(JSON.stringify(openRes.result), "utf8") < 1024 * 1024, "Tool result exceeds 1 MiB");

  // 5. Persist UI state via app-only tool and verify reload
  const sampleId = structured.items[0].id;
  await sendReq("tools/call", {
    name: "radar_save_ui_state",
    arguments: { readIds: [sampleId], starredIds: [sampleId], lang: "en" },
  });
  const refreshRes = await sendReq("tools/call", { name: "radar_refresh_updates", arguments: {} });
  assert.deepEqual(refreshRes.result?.structuredContent?.uiState?.readIds, [sampleId]);
  assert.deepEqual(refreshRes.result?.structuredContent?.uiState?.starredIds, [sampleId]);
  assert.equal(refreshRes.result?.structuredContent?.uiState?.lang, "en");

  // 5b. Load full untruncated detail via radar_get_item_detail
  const detailRes = await sendReq("tools/call", {
    name: "radar_get_item_detail",
    arguments: { id: sampleId },
  });
  assert.equal(detailRes.result?.structuredContent?.item?.id, sampleId);

  // 5c. Verify LLM settings save/mask/clear never leaks raw API key
  const fakeKey = "sk-test-1234567890abcd";
  const saveCfgRes = await sendReq("tools/call", {
    name: "radar_save_llm_settings",
    arguments: {
      protocol: "openai",
      base: "https://api.example.com/v1",
      model: "gpt-4o-mini",
      apiKey: fakeKey,
      syncEnv: false,
    },
  });
  assert.equal(saveCfgRes.result?.structuredContent?.ok, true);
  assert.ok(!JSON.stringify(saveCfgRes.result).includes(fakeKey), "Raw API key leaked in save response");
  const getCfgRes = await sendReq("tools/call", { name: "radar_get_llm_settings", arguments: {} });
  const pubCfg = getCfgRes.result?.structuredContent?.settings;
  assert.equal(pubCfg?.hasKey, true);
  assert.equal(pubCfg?.maskedKey, "sk-t…abcd");
  assert.ok(!JSON.stringify(getCfgRes.result).includes(fakeKey), "Raw API key leaked in get response");
  const clearCfgRes = await sendReq("tools/call", {
    name: "radar_save_llm_settings",
    arguments: { clearKey: true, syncEnv: false },
  });
  assert.equal(clearCfgRes.result?.structuredContent?.settings?.hasKey, false);

  // 6. Query latest major updates via model tool (including new category/client filters)
  const latestRes = await sendReq("tools/call", {
    name: "get_latest_updates",
    arguments: { severity: "major", limit: 3 },
  });
  assert.ok(latestRes.result?.structuredContent?.items?.length <= 3);
  const geminiRes = await sendReq("tools/call", {
    name: "get_latest_updates",
    arguments: { product: "Gemini", limit: 5 },
  });
  assert.ok((geminiRes.result?.structuredContent?.items?.length || 0) > 0, "Expected Gemini category items");

  console.log(
    `MCP smoke test PASSED: ${structured.items.length} updates loaded, HTML=${(
      Buffer.byteLength(content.text, "utf8") / 1024
    ).toFixed(1)} KB, payload=${(Buffer.byteLength(JSON.stringify(openRes.result), "utf8") / 1024).toFixed(1)} KB`,
  );
} finally {
  child.kill();
  fs.rmSync(tmpStateDir, { recursive: true, force: true });
}
