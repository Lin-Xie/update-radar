// src/server.ts
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { z } from "zod";
var __dirname = path.dirname(fileURLToPath(import.meta.url));
var APP_URI = "ui://update-radar/app.html";
var APP_MIME = "text/html;profile=mcp-app";
var REPO_ROOT = path.resolve(__dirname, "..", "..");
function loadLocalDotEnv() {
  const envPath = path.join(REPO_ROOT, ".env");
  try {
    if (!fs.existsSync(envPath)) return;
    const raw = fs.readFileSync(envPath, "utf8");
    for (const rawLine of raw.split(/\r?\n/)) {
      const line = rawLine.trim();
      if (!line || line.startsWith("#") || !line.includes("=")) continue;
      const eq = line.indexOf("=");
      const k = line.slice(0, eq).trim();
      let v = line.slice(eq + 1).trim();
      if (v.length >= 2 && (v.startsWith('"') && v.endsWith('"') || v.startsWith("'") && v.endsWith("'"))) {
        v = v.slice(1, -1);
      }
      if (k && !(k in process.env)) {
        process.env[k] = v;
      }
    }
  } catch {
  }
}
loadLocalDotEnv();
var DEFAULT_LOCAL_DATA = path.resolve(REPO_ROOT, "data", "updates.json");
var LOCAL_DATA_PATH = process.env.UPDATE_RADAR_LOCAL_DATA || DEFAULT_LOCAL_DATA;
var REMOTE_DATA_URL = (process.env.UPDATE_RADAR_REMOTE_URL || "").trim();
var STATE_DIR = process.env.UPDATE_RADAR_STATE_DIR || path.resolve(__dirname, "..", ".data");
var UI_STATE_PATH = path.join(STATE_DIR, "ui-state.json");
var TRANSLATION_CACHE_PATH = path.join(STATE_DIR, "translations.json");
var LLM_SETTINGS_PATH = path.join(STATE_DIR, "llm-settings.json");
var APP_HTML_PATH = process.env.UPDATE_RADAR_APP_HTML || path.join(__dirname, "app.html");
var feedCache = null;
var CACHE_TTL_MS = 6e4;
function writeJsonAtomic(filePath, payload) {
  try {
    fs.mkdirSync(path.dirname(filePath), { recursive: true });
    const tmp = `${filePath}.tmp`;
    fs.writeFileSync(tmp, JSON.stringify(payload, null, 2) + "\n", "utf8");
    fs.renameSync(tmp, filePath);
  } catch {
  }
}
function loadUiState() {
  try {
    if (!fs.existsSync(UI_STATE_PATH)) {
      return { readIds: [], starredIds: [], lang: "zh" };
    }
    const raw = JSON.parse(fs.readFileSync(UI_STATE_PATH, "utf8"));
    return {
      readIds: Array.isArray(raw.readIds) ? raw.readIds.map(String).slice(-1e3) : [],
      starredIds: Array.isArray(raw.starredIds) ? raw.starredIds.map(String).slice(-1e3) : [],
      lang: raw.lang === "en" ? "en" : "zh"
    };
  } catch {
    return { readIds: [], starredIds: [], lang: "zh" };
  }
}
function saveUiState(next) {
  const normalized = {
    readIds: Array.from(new Set(next.readIds.map(String))).slice(-1e3),
    starredIds: Array.from(new Set(next.starredIds.map(String))).slice(-1e3),
    lang: next.lang === "en" ? "en" : "zh"
  };
  writeJsonAtomic(UI_STATE_PATH, normalized);
  return normalized;
}
function loadTranslationCache() {
  try {
    if (!fs.existsSync(TRANSLATION_CACHE_PATH)) return {};
    const parsed = JSON.parse(fs.readFileSync(TRANSLATION_CACHE_PATH, "utf8"));
    return parsed && typeof parsed === "object" ? parsed : {};
  } catch {
    return {};
  }
}
function saveTranslationCache(cache) {
  writeJsonAtomic(TRANSLATION_CACHE_PATH, cache);
}
function maskApiKey(key) {
  const k = key.trim();
  if (!k) return "";
  if (k.length <= 10) return "***";
  return `${k.slice(0, 4)}\u2026${k.slice(-4)}`;
}
function sanitizeGatewayBase(raw) {
  const cleaned = raw.trim().replace(/\/+$/, "");
  if (!cleaned) return "";
  try {
    const parsed = new URL(cleaned);
    if (parsed.protocol === "http:" || parsed.protocol === "https:") {
      return cleaned;
    }
  } catch {
  }
  return "";
}
function loadStoredLlmSettings() {
  try {
    if (!fs.existsSync(LLM_SETTINGS_PATH)) return {};
    const parsed = JSON.parse(fs.readFileSync(LLM_SETTINGS_PATH, "utf8"));
    return parsed && typeof parsed === "object" ? parsed : {};
  } catch {
    return {};
  }
}
function resolveLlmConfig(override) {
  const stored = loadStoredLlmSettings();
  const envProtocol = (process.env.AI_API_PROTOCOL || "").trim().toLowerCase();
  const envBase = (process.env.AI_API_BASE || "").trim().replace(/\/+$/, "");
  const envModel = (process.env.AI_MODEL || "").trim();
  const envKey = (process.env.AI_API_KEY || "").trim();
  const rawProto = override?.protocol ?? stored.protocol ?? (envProtocol === "anthropic" || envProtocol === "openai" ? envProtocol : "auto");
  const configuredProtocol = rawProto === "anthropic" || rawProto === "openai" ? rawProto : "auto";
  const model = (override?.model ?? stored.model ?? envModel ?? "claude-sonnet-5-5").trim() || "claude-sonnet-5-5";
  const rawBase = (override?.base ?? stored.base ?? envBase ?? "").trim().replace(/\/+$/, "");
  const protocol = configuredProtocol === "anthropic" || configuredProtocol === "openai" ? configuredProtocol : model.toLowerCase().includes("claude") || rawBase.endsWith("/api") && !rawBase.toLowerCase().includes("/openai") ? "anthropic" : "openai";
  const base = rawBase || (protocol === "anthropic" ? "https://api.anthropic.com" : "https://api.openai.com/v1");
  let apiKey = "";
  let source = "none";
  if (override?.apiKey !== void 0 && override.apiKey.trim()) {
    apiKey = override.apiKey.trim();
    source = "panel";
  } else if (stored.apiKey && stored.apiKey.trim()) {
    apiKey = stored.apiKey.trim();
    source = "panel";
  } else if (!stored.keyCleared && envKey) {
    apiKey = envKey;
    source = "env";
  }
  return { protocol, configuredProtocol, base, model, apiKey, source };
}
function getPublicLlmSettings() {
  const eff = resolveLlmConfig();
  return {
    protocol: eff.configuredProtocol,
    base: eff.base,
    model: eff.model,
    hasKey: Boolean(eff.apiKey),
    maskedKey: maskApiKey(eff.apiKey),
    source: eff.source
  };
}
function syncLlmSettingsToLocalEnv(updates) {
  const envPath = path.join(REPO_ROOT, ".env");
  try {
    const existingLines = fs.existsSync(envPath) ? fs.readFileSync(envPath, "utf8").split(/\r?\n/) : [];
    const seen = /* @__PURE__ */ new Set();
    const nextLines = existingLines.map((line) => {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith("#") || !trimmed.includes("=")) return line;
      const k = trimmed.slice(0, trimmed.indexOf("=")).trim();
      if (k in updates) {
        seen.add(k);
        return `${k}=${updates[k]}`;
      }
      return line;
    });
    for (const [k, v] of Object.entries(updates)) {
      if (!seen.has(k)) {
        nextLines.push(`${k}=${v}`);
      }
    }
    const content = nextLines.join("\n").replace(/\n*$/, "\n");
    const tmp = `${envPath}.tmp`;
    fs.writeFileSync(tmp, content, "utf8");
    fs.renameSync(tmp, envPath);
    for (const [k, v] of Object.entries(updates)) {
      process.env[k] = v;
    }
    return true;
  } catch {
    return false;
  }
}
function applyTranslationCache(items) {
  const cache = loadTranslationCache();
  return items.map((it) => {
    if (it.title_zh) return it;
    const cached = cache[it.id];
    if (!cached) return it;
    return {
      ...it,
      title_zh: cached.title_zh,
      summary_zh: cached.summary_zh,
      bullets_zh: cached.bullets_zh,
      content_zh: cached.content_zh,
      translated: true
    };
  });
}
async function translateTextMyMemory(text) {
  if (!text.trim()) return text;
  const trimmed = text.slice(0, 440);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 1e4);
  try {
    const url = "https://api.mymemory.translated.net/get?" + new URLSearchParams({ q: trimmed, langpair: "en|zh-CN" }).toString();
    const res = await fetch(url, {
      signal: controller.signal,
      headers: { "User-Agent": "Mozilla/5.0" }
    });
    if (!res.ok) return text;
    const data = await res.json();
    const tr = (data.responseData?.translatedText || "").trim();
    if (!tr || data.responseStatus === 429 || tr.toUpperCase().includes("MYMEMORY WARNING")) {
      return text;
    }
    return tr;
  } catch {
    return text;
  } finally {
    clearTimeout(timer);
  }
}
async function translateTextGtx(text) {
  if (!text.trim()) return text;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 1e4);
  try {
    const body = new URLSearchParams({ q: text });
    const res = await fetch(
      "https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=zh-CN&dt=t",
      {
        method: "POST",
        signal: controller.signal,
        headers: {
          "Content-Type": "application/x-www-form-urlencoded; charset=utf-8",
          "User-Agent": "Mozilla/5.0"
        },
        body: body.toString()
      }
    );
    if (!res.ok) return await translateTextMyMemory(text);
    const parsed = await res.json();
    if (!Array.isArray(parsed) || !Array.isArray(parsed[0])) return await translateTextMyMemory(text);
    const joined = parsed[0].map((seg) => Array.isArray(seg) && typeof seg[0] === "string" ? seg[0] : "").join("").trim();
    return joined || await translateTextMyMemory(text);
  } catch {
    return await translateTextMyMemory(text);
  } finally {
    clearTimeout(timer);
  }
}
async function translateLinesBisect(lines) {
  if (lines.length === 0) return [];
  if (lines.length === 1) return [await translateTextGtx(lines[0])];
  const blob = await translateTextGtx(lines.join("\n"));
  const parts = blob.split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
  if (parts.length === lines.length) return parts;
  const mid = Math.floor(lines.length / 2);
  const left = await translateLinesBisect(lines.slice(0, mid));
  const right = await translateLinesBisect(lines.slice(mid));
  return [...left, ...right];
}
function extractJsonArray(text) {
  if (!text) return null;
  let cleaned = text.trim();
  const fence = cleaned.match(/```(?:json)?\s*(\[[\s\S]*?\])\s*```/i);
  if (fence) {
    cleaned = fence[1];
  } else {
    const arrMatch = cleaned.match(/\[[\s\S]*\]/);
    if (arrMatch) cleaned = arrMatch[0];
  }
  try {
    const parsed = JSON.parse(cleaned);
    if (Array.isArray(parsed)) return parsed.map((x) => String(x).trim());
  } catch {
    return null;
  }
  return null;
}
var MODEL_TOKEN_RE = /\b(?:gpt|GPT|claude|Claude|gemini|Gemini)[-\s]?[0-9]+(?:[.\-][0-9a-zA-Z]+)*\b/g;
function maskModelTokens(texts) {
  const mapping = /* @__PURE__ */ new Map();
  const rev = /* @__PURE__ */ new Map();
  const masked = texts.map(
    (ln) => ln.replace(MODEL_TOKEN_RE, (tok) => {
      let ph = rev.get(tok);
      if (!ph) {
        ph = `__AURM${rev.size}__`;
        rev.set(tok, ph);
        mapping.set(ph, tok);
      }
      return ph;
    })
  );
  return { masked, mapping };
}
function unmaskModelTokens(texts, mapping) {
  if (mapping.size === 0) return texts;
  return texts.map((ln) => {
    let val = ln;
    for (const [ph, orig] of mapping.entries()) {
      val = val.split(ph).join(orig);
    }
    return val;
  });
}
async function callLlmTranslateRaw(texts, cfg, timeoutMs = 35e3) {
  if (!cfg.apiKey || texts.length === 0) {
    return { ok: false, error: "\u672A\u914D\u7F6E API Key" };
  }
  const safeBase = sanitizeGatewayBase(cfg.base);
  if (!safeBase) {
    return { ok: false, error: "API Base URL \u5FC5\u987B\u4E3A\u5408\u6CD5\u7684 http:// \u6216 https:// \u5730\u5740" };
  }
  const systemPrompt = "\u4F60\u662F\u8D44\u6DF1 AI \u4EA7\u54C1\u4E0E\u5F00\u53D1\u8005\u5DE5\u5177\u6280\u672F\u7FFB\u8BD1\u5B98\u3002\u5C06\u8F93\u5165\u7684 JSON \u5B57\u7B26\u4E32\u6570\u7EC4\u9010\u6761\u7CBE\u51C6\u7FFB\u8BD1\u4E3A\u81EA\u7136\u4E13\u4E1A\u7684\u7B80\u4F53\u4E2D\u6587\u3002\u539F\u6837\u4FDD\u7559\u6240\u6709\u5F62\u5982 __AURM0__ \u7684\u5360\u4F4D\u7B26\u4EE5\u53CA\u4EA7\u54C1\u540D/\u7248\u672C\u53F7/CLI\u547D\u4EE4/API\u8DEF\u5F84/\u4EE3\u7801\u6807\u8BC6\u7B26\uFF08[Improvements]\u8BD1\u4E3A[\u6539\u8FDB]\uFF0C[Fixes]\u8BD1\u4E3A[\u4FEE\u590D]\uFF0C[Feature]\u8BD1\u4E3A[\u65B0\u7279\u6027]\uFF09\u3002\u4EC5\u8FD4\u56DE\u4E25\u683C\u7B49\u957F\u7684 JSON \u5B57\u7B26\u4E32\u6570\u7EC4\uFF0C\u4E0D\u5F97\u589E\u5220\u5143\u7D20\u6216\u9644\u52A0\u89E3\u91CA\u3002";
  const { masked, mapping } = maskModelTokens(texts);
  const userPrompt = JSON.stringify(masked);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    let rawText = "";
    if (cfg.protocol === "anthropic") {
      const url = safeBase.endsWith("/v1/messages") ? safeBase : safeBase.endsWith("/v1") ? `${safeBase}/messages` : `${safeBase}/v1/messages`;
      const res = await fetch(url, {
        method: "POST",
        signal: controller.signal,
        headers: {
          Authorization: `Bearer ${cfg.apiKey}`,
          "x-api-key": cfg.apiKey,
          "anthropic-version": "2023-06-01",
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          model: cfg.model,
          max_tokens: 4096,
          temperature: 0.1,
          system: systemPrompt,
          messages: [{ role: "user", content: userPrompt }]
        })
      });
      if (!res.ok) return { ok: false, error: `HTTP ${res.status}` };
      const data = await res.json();
      rawText = (data.content || []).filter((b) => b.type === "text" && b.text).map((b) => b.text).join("");
    } else {
      const url = safeBase.endsWith("/chat/completions") ? safeBase : `${safeBase}/chat/completions`;
      const res = await fetch(url, {
        method: "POST",
        signal: controller.signal,
        headers: {
          Authorization: `Bearer ${cfg.apiKey}`,
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          model: cfg.model,
          temperature: 0.1,
          messages: [
            { role: "system", content: systemPrompt },
            { role: "user", content: userPrompt }
          ]
        })
      });
      if (!res.ok) return { ok: false, error: `HTTP ${res.status}` };
      const data = await res.json();
      rawText = data.choices?.[0]?.message?.content || "";
    }
    const arr = extractJsonArray(rawText);
    if (arr && arr.length === texts.length) {
      const restored = unmaskModelTokens(arr, mapping);
      return { ok: true, items: restored.map((tr, i) => tr || texts[i]) };
    }
    return { ok: false, error: "\u6A21\u578B\u8FD4\u56DE\u683C\u5F0F\u4E0E\u9884\u671F JSON \u6570\u7EC4\u4E0D\u4E00\u81F4" };
  } catch (err) {
    const msg = err instanceof Error && err.name === "AbortError" ? "\u8BF7\u6C42\u8D85\u65F6" : "\u7F51\u7EDC\u8BF7\u6C42\u5931\u8D25";
    return { ok: false, error: msg };
  } finally {
    clearTimeout(timer);
  }
}
async function translateBatchViaLlm(texts) {
  const cfg = resolveLlmConfig();
  if (!cfg.apiKey || texts.length === 0) return null;
  const res = await callLlmTranslateRaw(texts, cfg, 35e3);
  return res.ok && res.items ? res.items : null;
}
async function translateBatchGtx(texts) {
  if (texts.length === 0) return [];
  const llmRes = await translateBatchViaLlm(texts);
  if (llmRes) return llmRes;
  const out = [...texts];
  const normalized = texts.map((t) => (t || "").replace(/[\r\n]+/g, " ").trim());
  const chunks = [];
  let cur = [];
  let curLen = 0;
  for (let i = 0; i < normalized.length; i++) {
    const t = normalized[i];
    if (!t) continue;
    if (cur.length > 0 && (curLen + t.length + 1 > 2400 || cur.length >= 25)) {
      chunks.push(cur);
      cur = [];
      curLen = 0;
    }
    cur.push(i);
    curLen += t.length + 1;
  }
  if (cur.length > 0) chunks.push(cur);
  for (const chunk of chunks) {
    const translated = await translateLinesBisect(chunk.map((i) => normalized[i]));
    chunk.forEach((idx, pos) => {
      if (translated[pos]) out[idx] = translated[pos];
    });
  }
  return out;
}
function loadLocalUpdates() {
  try {
    if (fs.existsSync(LOCAL_DATA_PATH)) {
      return JSON.parse(fs.readFileSync(LOCAL_DATA_PATH, "utf8"));
    }
  } catch {
  }
  return { site_title: "AI Update Radar", generated_at: "", items: [] };
}
async function fetchUpdates(forceRefresh = false) {
  const now = Date.now();
  if (!forceRefresh && feedCache && now - feedCache.fetchedAtMs < CACHE_TTL_MS) {
    return { dataSource: feedCache.dataSource, data: feedCache.data };
  }
  if (REMOTE_DATA_URL) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 8e3);
    try {
      const sep = REMOTE_DATA_URL.includes("?") ? "&" : "?";
      const res = await fetch(`${REMOTE_DATA_URL}${sep}t=${now}`, {
        signal: controller.signal,
        headers: { Accept: "application/json" }
      });
      if (res.ok) {
        const parsed = await res.json();
        if (Array.isArray(parsed.items)) {
          parsed.items = applyTranslationCache(parsed.items);
          feedCache = { fetchedAtMs: now, dataSource: "remote", data: parsed };
          return { dataSource: "remote", data: parsed };
        }
      }
    } catch {
    } finally {
      clearTimeout(timer);
    }
  }
  const localData = loadLocalUpdates();
  localData.items = applyTranslationCache(Array.isArray(localData.items) ? localData.items : []);
  feedCache = { fetchedAtMs: now, dataSource: "local", data: localData };
  return { dataSource: "local", data: localData };
}
function resolveCategory(item) {
  const raw = String(item.category || "").trim();
  if (raw) {
    if (raw === "X \u52A8\u6001") return "X";
    if (raw === "Antigravity") return "Gemini";
    return raw;
  }
  const sid = String(item.source_id || "").toLowerCase();
  const prod = String(item.product || "").toLowerCase();
  if (sid.startsWith("x-") || prod.startsWith("x ") || prod === "x" || prod === "x \u52A8\u6001") return "X";
  if (sid.includes("antigravity") || sid.includes("gemini") || prod.includes("antigravity") || prod.includes("gemini")) {
    return "Gemini";
  }
  if (sid.includes("claude") || sid.includes("anthropic") || prod.includes("claude")) return "Claude";
  if (sid.includes("openai") || sid.includes("codex") || prod.includes("openai") || prod.includes("codex")) return "OpenAI";
  return "Gemini";
}
function compactItemsForApp(items, maxItems = 100) {
  const PREVIEW_BULLETS = 6;
  return items.slice(0, maxItems).map((it) => {
    const allBullets = Array.isArray(it.bullets) ? it.bullets : [];
    const allBulletsZh = Array.isArray(it.bullets_zh) ? it.bullets_zh : [];
    const totalBullets = Math.max(allBullets.length, allBulletsZh.length);
    const hasLongContent = Boolean(
      it.content && it.content.length > (it.summary?.length || 0) + 120 || it.content_zh && it.content_zh.length > (it.summary_zh?.length || 0) + 120
    );
    const hasMoreContent = totalBullets > PREVIEW_BULLETS || hasLongContent;
    return {
      id: it.id,
      category: resolveCategory(it),
      product: it.product,
      source_id: it.source_id,
      source_name: it.source_name,
      version: it.version || "",
      severity: it.severity === "major" ? "major" : "minor",
      title: it.title,
      title_zh: it.title_zh,
      summary: it.summary,
      summary_zh: it.summary_zh,
      bullets: allBullets.slice(0, PREVIEW_BULLETS),
      bullets_zh: allBulletsZh.slice(0, PREVIEW_BULLETS),
      totalBullets,
      hasMoreContent,
      translated: Boolean(it.title_zh),
      tags: Array.isArray(it.tags) ? it.tags.slice(0, 4) : [],
      published_at: it.published_at,
      url: it.url
    };
  });
}
function readAppHtml() {
  if (fs.existsSync(APP_HTML_PATH)) {
    return fs.readFileSync(APP_HTML_PATH, "utf8");
  }
  return "<!DOCTYPE html><html><body><p>AI Update Radar UI bundle missing. Run npm run build in plugin/.</p></body></html>";
}
var server = new McpServer(
  { name: "update-radar", version: "1.1.0" },
  { capabilities: { resources: {}, tools: {} } }
);
server.registerResource(
  "update-radar-app",
  APP_URI,
  {
    title: "AI Update Radar",
    description: "Minimalist tech timeline dashboard for AI product and model updates",
    mimeType: APP_MIME,
    _meta: {
      ui: {
        prefersBorder: false
      }
    }
  },
  async () => ({
    contents: [
      {
        uri: APP_URI,
        mimeType: APP_MIME,
        text: readAppHtml(),
        _meta: {
          ui: {
            prefersBorder: false
          }
        }
      }
    ]
  })
);
server.registerTool(
  "open_update_radar",
  {
    title: "AI Update Radar",
    description: "Open the AI Update Radar timeline dashboard showing recent Gemini, OpenAI, Claude, and X updates (including Desktop, CLI, and API).",
    inputSchema: {
      product: z.string().optional().describe("Optional category or client filter: Gemini, OpenAI, Claude, X (or specific client like Antigravity Desktop, Codex CLI, Claude Code CLI)"),
      majorOnly: z.boolean().optional().describe("Show only major updates"),
      query: z.string().optional().describe("Optional search keyword")
    },
    _meta: {
      ui: {
        resourceUri: APP_URI
      },
      "com.google.antigravity/ui": {
        entrypoints: [
          { type: "aux_pane", title: "AI Update Radar" },
          { type: "global", title: "AI Update Radar" }
        ]
      }
    }
  },
  async (args) => {
    const { dataSource, data } = await fetchUpdates(false);
    const items = compactItemsForApp(Array.isArray(data.items) ? data.items : [], 100);
    const uiState = loadUiState();
    const majorCount = items.filter((it) => it.severity === "major").length;
    const summaryText = `\u5DF2\u52A0\u8F7D AI Update Radar\uFF08\u5171 ${items.length} \u6761\u52A8\u6001\uFF0C\u5176\u4E2D\u91CD\u5927\u66F4\u65B0 ${majorCount} \u6761\uFF1B\u4E0A\u6B21\u5DE1\u68C0\uFF1A${data.generated_at || "\u672A\u77E5"}\uFF1B\u6570\u636E\u6E90\uFF1A${dataSource}\uFF09\u3002`;
    return {
      content: [{ type: "text", text: summaryText }],
      structuredContent: {
        siteTitle: data.site_title || "AI Update Radar",
        generatedAt: data.generated_at || "",
        dataSource,
        items,
        uiState,
        initialFilter: {
          product: args?.product,
          majorOnly: args?.majorOnly,
          query: args?.query
        }
      }
    };
  }
);
server.registerTool(
  "radar_refresh_updates",
  {
    title: "Refresh Update Radar Feed",
    description: "App-only tool to force-refresh updates from remote or local updates.json.",
    inputSchema: {},
    _meta: {
      ui: {
        visibility: ["app"]
      }
    }
  },
  async () => {
    const { dataSource, data } = await fetchUpdates(true);
    const items = compactItemsForApp(Array.isArray(data.items) ? data.items : [], 100);
    const uiState = loadUiState();
    return {
      content: [{ type: "text", text: `Refreshed ${items.length} updates (${dataSource}).` }],
      structuredContent: {
        siteTitle: data.site_title || "AI Update Radar",
        generatedAt: data.generated_at || "",
        dataSource,
        items,
        uiState
      }
    };
  }
);
server.registerTool(
  "radar_get_item_detail",
  {
    title: "Get Full Update Detail",
    description: "App-only tool returning the full untruncated bullets and content for a single update item.",
    inputSchema: {
      id: z.string()
    },
    _meta: {
      ui: {
        visibility: ["app"]
      }
    }
  },
  async (args) => {
    const { data } = await fetchUpdates(false);
    const item = (data.items || []).find((it) => it.id === args.id);
    if (!item) {
      return {
        content: [{ type: "text", text: `Item ${args.id} not found.` }],
        structuredContent: { item: null }
      };
    }
    return {
      content: [{ type: "text", text: `Loaded full detail for ${item.id}.` }],
      structuredContent: {
        item: {
          ...item,
          totalBullets: Math.max(item.bullets?.length || 0, item.bullets_zh?.length || 0),
          hasMoreContent: false
        }
      }
    };
  }
);
server.registerTool(
  "radar_translate_item",
  {
    title: "Translate Single Update Item",
    description: "App-only tool to translate (or retranslate) a single update item into Simplified Chinese and cache it.",
    inputSchema: {
      id: z.string(),
      force: z.boolean().optional()
    },
    _meta: {
      ui: {
        visibility: ["app"]
      }
    }
  },
  async (args) => {
    const { data } = await fetchUpdates(false);
    const item = (data.items || []).find((it) => it.id === args.id);
    if (!item) {
      return {
        content: [{ type: "text", text: `Item ${args.id} not found.` }],
        structuredContent: { item: null }
      };
    }
    if (args.force || !item.title_zh) {
      const bullets = Array.isArray(item.bullets) ? item.bullets : [];
      const contentParas = (item.content || "").split(/\n{2,}/).map((p) => p.trim()).filter(Boolean);
      const batch = [item.title, item.summary, ...bullets, ...contentParas];
      const translated = await translateBatchGtx(batch);
      const title_zh = translated[0] || item.title;
      const summary_zh = translated[1] || item.summary;
      const bullets_zh = translated.slice(2, 2 + bullets.length);
      const content_zh = translated.slice(2 + bullets.length).join("\n\n") || summary_zh;
      item.title_zh = title_zh;
      item.summary_zh = summary_zh;
      item.bullets_zh = bullets_zh;
      item.content_zh = content_zh;
      item.translated = true;
      const cache = loadTranslationCache();
      cache[item.id] = { title_zh, summary_zh, bullets_zh, content_zh };
      saveTranslationCache(cache);
    }
    return {
      content: [{ type: "text", text: `Translated item ${item.id}.` }],
      structuredContent: {
        item: {
          ...item,
          totalBullets: Math.max(item.bullets?.length || 0, item.bullets_zh?.length || 0),
          hasMoreContent: false
        }
      }
    };
  }
);
server.registerTool(
  "radar_get_llm_settings",
  {
    title: "Get Translation LLM Settings",
    description: "App-only tool returning masked local LLM translation settings (never exposes raw API keys).",
    inputSchema: {},
    _meta: {
      ui: {
        visibility: ["app"]
      }
    }
  },
  async () => {
    const settings = getPublicLlmSettings();
    return {
      content: [{ type: "text", text: "Loaded masked LLM settings." }],
      structuredContent: { settings }
    };
  }
);
server.registerTool(
  "radar_save_llm_settings",
  {
    title: "Save Translation LLM Settings",
    description: "App-only tool saving local LLM translation settings to plugin/.data and optionally local .env.",
    inputSchema: {
      protocol: z.enum(["auto", "anthropic", "openai"]).optional(),
      base: z.string().optional(),
      model: z.string().optional(),
      apiKey: z.string().optional(),
      clearKey: z.boolean().optional(),
      syncEnv: z.boolean().optional()
    },
    _meta: {
      ui: {
        visibility: ["app"]
      }
    }
  },
  async (args) => {
    const prev = loadStoredLlmSettings();
    const next = { ...prev };
    if (args.protocol) next.protocol = args.protocol;
    if (args.base !== void 0) {
      const trimmedBase = args.base.trim();
      if (trimmedBase && !sanitizeGatewayBase(trimmedBase)) {
        return {
          content: [{ type: "text", text: "Invalid API Base URL." }],
          structuredContent: {
            ok: false,
            error: "API Base URL \u5FC5\u987B\u4E3A\u5408\u6CD5\u7684 http:// \u6216 https:// \u5730\u5740",
            settings: getPublicLlmSettings()
          }
        };
      }
      next.base = trimmedBase.replace(/\/+$/, "");
    }
    if (args.model !== void 0) {
      next.model = args.model.trim();
    }
    if (args.clearKey) {
      next.apiKey = "";
      next.keyCleared = true;
    } else if (args.apiKey !== void 0 && args.apiKey.trim()) {
      next.apiKey = args.apiKey.trim();
      next.keyCleared = false;
    }
    writeJsonAtomic(LLM_SETTINGS_PATH, next);
    let syncedEnv = false;
    if (args.syncEnv !== false) {
      const eff = resolveLlmConfig();
      const envUpdates = {
        AI_API_PROTOCOL: eff.configuredProtocol === "auto" ? eff.protocol : eff.configuredProtocol,
        AI_API_BASE: eff.base,
        AI_MODEL: eff.model
      };
      if (args.clearKey) {
        envUpdates.AI_API_KEY = "";
      } else if (args.apiKey !== void 0 && args.apiKey.trim()) {
        envUpdates.AI_API_KEY = args.apiKey.trim();
      }
      syncedEnv = syncLlmSettingsToLocalEnv(envUpdates);
    }
    const settings = getPublicLlmSettings();
    return {
      content: [{ type: "text", text: "Saved LLM translation settings." }],
      structuredContent: { ok: true, syncedEnv, settings }
    };
  }
);
server.registerTool(
  "radar_test_llm_settings",
  {
    title: "Test Translation LLM Connectivity",
    description: "App-only tool testing connectivity of saved or candidate LLM translation settings.",
    inputSchema: {
      protocol: z.enum(["auto", "anthropic", "openai"]).optional(),
      base: z.string().optional(),
      model: z.string().optional(),
      apiKey: z.string().optional()
    },
    _meta: {
      ui: {
        visibility: ["app"]
      }
    }
  },
  async (args) => {
    const cfg = resolveLlmConfig({
      protocol: args.protocol,
      base: args.base !== void 0 && args.base.trim() ? args.base : void 0,
      model: args.model !== void 0 && args.model.trim() ? args.model : void 0,
      apiKey: args.apiKey !== void 0 && args.apiKey.trim() ? args.apiKey : void 0
    });
    const t0 = Date.now();
    const res = await callLlmTranslateRaw(["Release notes updated."], cfg, 15e3);
    const latencyMs = Date.now() - t0;
    return {
      content: [{ type: "text", text: res.ok ? `Connectivity OK (${latencyMs}ms)` : `Connectivity failed: ${res.error}` }],
      structuredContent: {
        ok: res.ok,
        latencyMs,
        protocol: cfg.protocol,
        model: cfg.model,
        sample: res.ok && res.items ? res.items[0] : "",
        error: res.error || ""
      }
    };
  }
);
server.registerTool(
  "radar_save_ui_state",
  {
    title: "Save Update Radar UI State",
    description: "App-only tool to persist read/starred IDs and language preference.",
    inputSchema: {
      readIds: z.array(z.string()).optional(),
      starredIds: z.array(z.string()).optional(),
      lang: z.enum(["zh", "en"]).optional()
    },
    _meta: {
      ui: {
        visibility: ["app"]
      }
    }
  },
  async (args) => {
    const cur = loadUiState();
    const saved = saveUiState({
      readIds: args?.readIds ?? cur.readIds,
      starredIds: args?.starredIds ?? cur.starredIds,
      lang: args?.lang ?? cur.lang
    });
    return {
      content: [{ type: "text", text: "UI state saved." }],
      structuredContent: { uiState: saved }
    };
  }
);
server.registerTool(
  "get_latest_updates",
  {
    title: "Get Latest AI Updates",
    description: "Query recent updates from Gemini, OpenAI, Claude, and X (Desktop, CLI, API) for summarization in chat.",
    inputSchema: {
      product: z.string().optional().describe("Filter by category (Gemini, OpenAI, Claude, X) or specific client label (e.g. Antigravity Desktop, Codex CLI, Claude Code CLI)"),
      severity: z.enum(["all", "major", "minor"]).optional().describe("Filter by severity"),
      query: z.string().optional().describe("Keyword search"),
      limit: z.number().int().min(1).max(50).optional().describe("Maximum items to return (default 10)")
    }
  },
  async (args) => {
    const { dataSource, data } = await fetchUpdates(false);
    let items = Array.isArray(data.items) ? data.items : [];
    if (args?.product && args.product !== "\u5168\u90E8") {
      const target = (args.product === "X \u52A8\u6001" ? "X" : args.product).trim().toLowerCase();
      items = items.filter((it) => {
        const cat = resolveCategory(it).toLowerCase();
        const prod = (it.product || "").toLowerCase();
        return cat === target || prod === target || prod.includes(target);
      });
    }
    if (args?.severity && args.severity !== "all") {
      items = items.filter((it) => it.severity === args.severity);
    }
    if (args?.query) {
      const q = args.query.toLowerCase();
      items = items.filter(
        (it) => `${it.title} ${it.title_zh || ""} ${it.summary} ${it.summary_zh || ""} ${(it.tags || []).join(" ")} ${(it.bullets || []).join(" ")} ${(it.bullets_zh || []).join(" ")}`.toLowerCase().includes(q)
      );
    }
    const limited = items.slice(0, args?.limit ?? 10);
    const lines = limited.map((it, idx) => {
      const ver = it.version ? ` (${it.version})` : "";
      const title = it.title_zh || it.title;
      const summary = it.summary_zh || it.summary;
      return `${idx + 1}. [${it.product}/${it.severity}]${ver} ${title} (${it.published_at.slice(0, 10)})
   ${summary}
   ${it.url}`;
    });
    const text = lines.length > 0 ? `\u5171\u5339\u914D ${limited.length} \u6761\u66F4\u65B0\uFF08\u4E0A\u6B21\u5DE1\u68C0\uFF1A${data.generated_at || "\u672A\u77E5"}\uFF0C\u6E90\uFF1A${dataSource}\uFF09\uFF1A

${lines.join("\n\n")}` : "\u5F53\u524D\u7B5B\u9009\u6761\u4EF6\u4E0B\u672A\u5339\u914D\u5230\u66F4\u65B0\u6761\u76EE\u3002";
    return {
      content: [{ type: "text", text }],
      structuredContent: {
        generatedAt: data.generated_at || "",
        dataSource,
        items: compactItemsForApp(limited, limited.length)
      }
    };
  }
);
var transport = new StdioServerTransport();
await server.connect(transport);
