import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { z } from "zod";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const APP_URI = "ui://update-radar/app.html";
const APP_MIME = "text/html;profile=mcp-app";

const REPO_ROOT = path.resolve(__dirname, "..", "..");

function loadLocalDotEnv(): void {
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
      if (v.length >= 2 && ((v.startsWith('"') && v.endsWith('"')) || (v.startsWith("'") && v.endsWith("'")))) {
        v = v.slice(1, -1);
      }
      if (k && !(k in process.env)) {
        process.env[k] = v;
      }
    }
  } catch {
    // Non-fatal
  }
}

loadLocalDotEnv();

const DEFAULT_LOCAL_DATA = path.resolve(REPO_ROOT, "data", "updates.json");
const LOCAL_DATA_PATH = process.env.UPDATE_RADAR_LOCAL_DATA || DEFAULT_LOCAL_DATA;
const REMOTE_DATA_URL = (process.env.UPDATE_RADAR_REMOTE_URL || "").trim();
const STATE_DIR = process.env.UPDATE_RADAR_STATE_DIR || path.resolve(__dirname, "..", ".data");
const UI_STATE_PATH = path.join(STATE_DIR, "ui-state.json");
const TRANSLATION_CACHE_PATH = path.join(STATE_DIR, "translations.json");
const LLM_SETTINGS_PATH = path.join(STATE_DIR, "llm-settings.json");
const APP_HTML_PATH = process.env.UPDATE_RADAR_APP_HTML || path.join(__dirname, "app.html");

interface UpdateItem {
  id: string;
  category?: string;
  product: string;
  source_id: string;
  source_name: string;
  version?: string;
  severity: "major" | "minor";
  title: string;
  title_zh?: string;
  summary: string;
  summary_zh?: string;
  bullets?: string[];
  bullets_zh?: string[];
  content?: string;
  content_zh?: string;
  translated?: boolean;
  tags?: string[];
  published_at: string;
  fetched_at?: string;
  url: string;
  doc_path?: string;
  mail_status?: string;
}

interface CompactUpdateItem extends UpdateItem {
  totalBullets: number;
  hasMoreContent: boolean;
}

interface UpdatesFile {
  generated_at?: string;
  site_title?: string;
  items?: UpdateItem[];
}

interface UiState {
  readIds: string[];
  starredIds: string[];
  lang: "zh" | "en";
}

interface TranslationRecord {
  title_zh: string;
  summary_zh: string;
  bullets_zh: string[];
  content_zh: string;
}

interface StoredLlmSettings {
  protocol?: "auto" | "anthropic" | "openai";
  base?: string;
  model?: string;
  apiKey?: string;
  keyCleared?: boolean;
}

interface EffectiveLlmConfig {
  protocol: "anthropic" | "openai";
  configuredProtocol: "auto" | "anthropic" | "openai";
  base: string;
  model: string;
  apiKey: string;
  source: "panel" | "env" | "none";
}

interface PublicLlmSettings {
  protocol: "auto" | "anthropic" | "openai";
  base: string;
  model: string;
  hasKey: boolean;
  maskedKey: string;
  source: "panel" | "env" | "none";
}

interface CachedFeed {
  fetchedAtMs: number;
  dataSource: string;
  data: UpdatesFile;
}

let feedCache: CachedFeed | null = null;
const CACHE_TTL_MS = 60_000;

function writeJsonAtomic(filePath: string, payload: unknown): void {
  try {
    fs.mkdirSync(path.dirname(filePath), { recursive: true });
    const tmp = `${filePath}.tmp`;
    fs.writeFileSync(tmp, JSON.stringify(payload, null, 2) + "\n", "utf8");
    fs.renameSync(tmp, filePath);
  } catch {
    // Non-fatal persistence error
  }
}

function loadUiState(): UiState {
  try {
    if (!fs.existsSync(UI_STATE_PATH)) {
      return { readIds: [], starredIds: [], lang: "zh" };
    }
    const raw = JSON.parse(fs.readFileSync(UI_STATE_PATH, "utf8"));
    return {
      readIds: Array.isArray(raw.readIds) ? raw.readIds.map(String).slice(-1000) : [],
      starredIds: Array.isArray(raw.starredIds) ? raw.starredIds.map(String).slice(-1000) : [],
      lang: raw.lang === "en" ? "en" : "zh",
    };
  } catch {
    return { readIds: [], starredIds: [], lang: "zh" };
  }
}

function saveUiState(next: UiState): UiState {
  const normalized: UiState = {
    readIds: Array.from(new Set(next.readIds.map(String))).slice(-1000),
    starredIds: Array.from(new Set(next.starredIds.map(String))).slice(-1000),
    lang: next.lang === "en" ? "en" : "zh",
  };
  writeJsonAtomic(UI_STATE_PATH, normalized);
  return normalized;
}

function loadTranslationCache(): Record<string, TranslationRecord> {
  try {
    if (!fs.existsSync(TRANSLATION_CACHE_PATH)) return {};
    const parsed = JSON.parse(fs.readFileSync(TRANSLATION_CACHE_PATH, "utf8"));
    return parsed && typeof parsed === "object" ? (parsed as Record<string, TranslationRecord>) : {};
  } catch {
    return {};
  }
}

function saveTranslationCache(cache: Record<string, TranslationRecord>): void {
  writeJsonAtomic(TRANSLATION_CACHE_PATH, cache);
}

function maskApiKey(key: string): string {
  const k = key.trim();
  if (!k) return "";
  if (k.length <= 10) return "***";
  return `${k.slice(0, 4)}…${k.slice(-4)}`;
}

function sanitizeGatewayBase(raw: string): string {
  const cleaned = raw.trim().replace(/\/+$/, "");
  if (!cleaned) return "";
  try {
    const parsed = new URL(cleaned);
    if (parsed.protocol === "http:" || parsed.protocol === "https:") {
      return cleaned;
    }
  } catch {
    // Invalid URL
  }
  return "";
}

function loadStoredLlmSettings(): StoredLlmSettings {
  try {
    if (!fs.existsSync(LLM_SETTINGS_PATH)) return {};
    const parsed = JSON.parse(fs.readFileSync(LLM_SETTINGS_PATH, "utf8")) as StoredLlmSettings;
    return parsed && typeof parsed === "object" ? parsed : {};
  } catch {
    return {};
  }
}

function resolveLlmConfig(override?: {
  protocol?: "auto" | "anthropic" | "openai";
  base?: string;
  model?: string;
  apiKey?: string;
}): EffectiveLlmConfig {
  const stored = loadStoredLlmSettings();
  const envProtocol = (process.env.AI_API_PROTOCOL || "").trim().toLowerCase();
  const envBase = (process.env.AI_API_BASE || "").trim().replace(/\/+$/, "");
  const envModel = (process.env.AI_MODEL || "").trim();
  const envKey = (process.env.AI_API_KEY || "").trim();

  const rawProto = override?.protocol ?? stored.protocol ?? (envProtocol === "anthropic" || envProtocol === "openai" ? envProtocol : "auto");
  const configuredProtocol: "auto" | "anthropic" | "openai" =
    rawProto === "anthropic" || rawProto === "openai" ? rawProto : "auto";

  const model = (override?.model ?? stored.model ?? envModel ?? "claude-sonnet-5-5").trim() || "claude-sonnet-5-5";
  const rawBase = (override?.base ?? stored.base ?? envBase ?? "").trim().replace(/\/+$/, "");

  const protocol: "anthropic" | "openai" =
    configuredProtocol === "anthropic" || configuredProtocol === "openai"
      ? configuredProtocol
      : model.toLowerCase().includes("claude") || (rawBase.endsWith("/api") && !rawBase.toLowerCase().includes("/openai"))
        ? "anthropic"
        : "openai";

  const base = rawBase || (protocol === "anthropic" ? "https://api.anthropic.com" : "https://api.openai.com/v1");

  let apiKey = "";
  let source: "panel" | "env" | "none" = "none";
  if (override?.apiKey !== undefined && override.apiKey.trim()) {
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

function getPublicLlmSettings(): PublicLlmSettings {
  const eff = resolveLlmConfig();
  return {
    protocol: eff.configuredProtocol,
    base: eff.base,
    model: eff.model,
    hasKey: Boolean(eff.apiKey),
    maskedKey: maskApiKey(eff.apiKey),
    source: eff.source,
  };
}

function syncLlmSettingsToLocalEnv(updates: Record<string, string>): boolean {
  const envPath = path.join(REPO_ROOT, ".env");
  try {
    const existingLines = fs.existsSync(envPath)
      ? fs.readFileSync(envPath, "utf8").split(/\r?\n/)
      : [];
    const seen = new Set<string>();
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

function applyTranslationCache(items: UpdateItem[]): UpdateItem[] {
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
      translated: true,
    };
  });
}

async function translateTextMyMemory(text: string): Promise<string> {
  if (!text.trim()) return text;
  const trimmed = text.slice(0, 440);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 10_000);
  try {
    const url =
      "https://api.mymemory.translated.net/get?" +
      new URLSearchParams({ q: trimmed, langpair: "en|zh-CN" }).toString();
    const res = await fetch(url, {
      signal: controller.signal,
      headers: { "User-Agent": "Mozilla/5.0" },
    });
    if (!res.ok) return text;
    const data = (await res.json()) as {
      responseStatus?: number;
      responseData?: { translatedText?: string };
    };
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

async function translateTextGtx(text: string): Promise<string> {
  if (!text.trim()) return text;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 10_000);
  try {
    const body = new URLSearchParams({ q: text });
    const res = await fetch(
      "https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=zh-CN&dt=t",
      {
        method: "POST",
        signal: controller.signal,
        headers: {
          "Content-Type": "application/x-www-form-urlencoded; charset=utf-8",
          "User-Agent": "Mozilla/5.0",
        },
        body: body.toString(),
      },
    );
    if (!res.ok) return await translateTextMyMemory(text);
    const parsed = (await res.json()) as unknown[];
    if (!Array.isArray(parsed) || !Array.isArray(parsed[0])) return await translateTextMyMemory(text);
    const joined = (parsed[0] as unknown[])
      .map((seg) => (Array.isArray(seg) && typeof seg[0] === "string" ? seg[0] : ""))
      .join("")
      .trim();
    return joined || (await translateTextMyMemory(text));
  } catch {
    return await translateTextMyMemory(text);
  } finally {
    clearTimeout(timer);
  }
}

async function translateLinesBisect(lines: string[]): Promise<string[]> {
  if (lines.length === 0) return [];
  if (lines.length === 1) return [await translateTextGtx(lines[0])];
  const blob = await translateTextGtx(lines.join("\n"));
  const parts = blob
    .split(/\r?\n/)
    .map((s) => s.trim())
    .filter(Boolean);
  if (parts.length === lines.length) return parts;
  const mid = Math.floor(lines.length / 2);
  const left = await translateLinesBisect(lines.slice(0, mid));
  const right = await translateLinesBisect(lines.slice(mid));
  return [...left, ...right];
}

function extractJsonArray(text: string): string[] | null {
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

const MODEL_TOKEN_RE = /\b(?:gpt|GPT|claude|Claude|gemini|Gemini)[-\s]?[0-9]+(?:[.\-][0-9a-zA-Z]+)*\b/g;

function maskModelTokens(texts: string[]): { masked: string[]; mapping: Map<string, string> } {
  const mapping = new Map<string, string>();
  const rev = new Map<string, string>();
  const masked = texts.map((ln) =>
    ln.replace(MODEL_TOKEN_RE, (tok) => {
      let ph = rev.get(tok);
      if (!ph) {
        ph = `__AURM${rev.size}__`;
        rev.set(tok, ph);
        mapping.set(ph, tok);
      }
      return ph;
    }),
  );
  return { masked, mapping };
}

function unmaskModelTokens(texts: string[], mapping: Map<string, string>): string[] {
  if (mapping.size === 0) return texts;
  return texts.map((ln) => {
    let val = ln;
    for (const [ph, orig] of mapping.entries()) {
      val = val.split(ph).join(orig);
    }
    return val;
  });
}

async function callLlmTranslateRaw(
  texts: string[],
  cfg: EffectiveLlmConfig,
  timeoutMs = 35_000,
): Promise<{ ok: boolean; items?: string[]; error?: string }> {
  if (!cfg.apiKey || texts.length === 0) {
    return { ok: false, error: "未配置 API Key" };
  }
  const safeBase = sanitizeGatewayBase(cfg.base);
  if (!safeBase) {
    return { ok: false, error: "API Base URL 必须为合法的 http:// 或 https:// 地址" };
  }

  const systemPrompt =
    "你是资深 AI 产品与开发者工具技术翻译官。将输入的 JSON 字符串数组逐条精准翻译为自然专业的简体中文。" +
    "原样保留所有形如 __AURM0__ 的占位符以及产品名/版本号/CLI命令/API路径/代码标识符（[Improvements]译为[改进]，[Fixes]译为[修复]，[Feature]译为[新特性]）。" +
    "仅返回严格等长的 JSON 字符串数组，不得增删元素或附加解释。";
  const { masked, mapping } = maskModelTokens(texts);
  const userPrompt = JSON.stringify(masked);

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    let rawText = "";
    if (cfg.protocol === "anthropic") {
      const url = safeBase.endsWith("/v1/messages")
        ? safeBase
        : safeBase.endsWith("/v1")
          ? `${safeBase}/messages`
          : `${safeBase}/v1/messages`;
      const res = await fetch(url, {
        method: "POST",
        signal: controller.signal,
        headers: {
          Authorization: `Bearer ${cfg.apiKey}`,
          "x-api-key": cfg.apiKey,
          "anthropic-version": "2023-06-01",
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          model: cfg.model,
          max_tokens: 4096,
          temperature: 0.1,
          system: systemPrompt,
          messages: [{ role: "user", content: userPrompt }],
        }),
      });
      if (!res.ok) return { ok: false, error: `HTTP ${res.status}` };
      const data = (await res.json()) as { content?: Array<{ type?: string; text?: string }> };
      rawText = (data.content || [])
        .filter((b) => b.type === "text" && b.text)
        .map((b) => b.text)
        .join("");
    } else {
      const url = safeBase.endsWith("/chat/completions") ? safeBase : `${safeBase}/chat/completions`;
      const res = await fetch(url, {
        method: "POST",
        signal: controller.signal,
        headers: {
          Authorization: `Bearer ${cfg.apiKey}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          model: cfg.model,
          temperature: 0.1,
          messages: [
            { role: "system", content: systemPrompt },
            { role: "user", content: userPrompt },
          ],
        }),
      });
      if (!res.ok) return { ok: false, error: `HTTP ${res.status}` };
      const data = (await res.json()) as { choices?: Array<{ message?: { content?: string } }> };
      rawText = data.choices?.[0]?.message?.content || "";
    }

    const arr = extractJsonArray(rawText);
    if (arr && arr.length === texts.length) {
      const restored = unmaskModelTokens(arr, mapping);
      return { ok: true, items: restored.map((tr, i) => tr || texts[i]) };
    }
    return { ok: false, error: "模型返回格式与预期 JSON 数组不一致" };
  } catch (err) {
    const msg = err instanceof Error && err.name === "AbortError" ? "请求超时" : "网络请求失败";
    return { ok: false, error: msg };
  } finally {
    clearTimeout(timer);
  }
}

async function translateBatchViaLlm(texts: string[]): Promise<string[] | null> {
  const cfg = resolveLlmConfig();
  if (!cfg.apiKey || texts.length === 0) return null;
  const res = await callLlmTranslateRaw(texts, cfg, 35_000);
  return res.ok && res.items ? res.items : null;
}

async function translateBatchGtx(texts: string[]): Promise<string[]> {
  if (texts.length === 0) return [];
  const llmRes = await translateBatchViaLlm(texts);
  if (llmRes) return llmRes;

  const out = [...texts];
  const normalized = texts.map((t) => (t || "").replace(/[\r\n]+/g, " ").trim());

  const chunks: number[][] = [];
  let cur: number[] = [];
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

function loadLocalUpdates(): UpdatesFile {
  try {
    if (fs.existsSync(LOCAL_DATA_PATH)) {
      return JSON.parse(fs.readFileSync(LOCAL_DATA_PATH, "utf8")) as UpdatesFile;
    }
  } catch {
    // Fall through to empty payload
  }
  return { site_title: "AI Update Radar", generated_at: "", items: [] };
}

async function fetchUpdates(forceRefresh = false): Promise<{ dataSource: string; data: UpdatesFile }> {
  const now = Date.now();
  if (!forceRefresh && feedCache && now - feedCache.fetchedAtMs < CACHE_TTL_MS) {
    return { dataSource: feedCache.dataSource, data: feedCache.data };
  }

  if (REMOTE_DATA_URL) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 8000);
    try {
      const sep = REMOTE_DATA_URL.includes("?") ? "&" : "?";
      const res = await fetch(`${REMOTE_DATA_URL}${sep}t=${now}`, {
        signal: controller.signal,
        headers: { Accept: "application/json" },
      });
      if (res.ok) {
        const parsed = (await res.json()) as UpdatesFile;
        if (Array.isArray(parsed.items)) {
          parsed.items = applyTranslationCache(parsed.items);
          feedCache = { fetchedAtMs: now, dataSource: "remote", data: parsed };
          return { dataSource: "remote", data: parsed };
        }
      }
    } catch {
      // Seamless fallback to local updates.json
    } finally {
      clearTimeout(timer);
    }
  }

  const localData = loadLocalUpdates();
  localData.items = applyTranslationCache(Array.isArray(localData.items) ? localData.items : []);
  feedCache = { fetchedAtMs: now, dataSource: "local", data: localData };
  return { dataSource: "local", data: localData };
}

function resolveCategory(item: UpdateItem): string {
  const raw = String(item.category || "").trim();
  if (raw) {
    if (raw === "X 动态") return "X";
    if (raw === "Antigravity") return "Gemini";
    return raw;
  }
  const sid = String(item.source_id || "").toLowerCase();
  const prod = String(item.product || "").toLowerCase();
  if (sid.startsWith("x-") || prod.startsWith("x ") || prod === "x" || prod === "x 动态") return "X";
  if (sid.includes("antigravity") || sid.includes("gemini") || prod.includes("antigravity") || prod.includes("gemini")) {
    return "Gemini";
  }
  if (sid.includes("claude") || sid.includes("anthropic") || prod.includes("claude")) return "Claude";
  if (sid.includes("openai") || sid.includes("codex") || prod.includes("openai") || prod.includes("codex")) return "OpenAI";
  return "Gemini";
}

function compactItemsForApp(items: UpdateItem[], maxItems = 100): CompactUpdateItem[] {
  const PREVIEW_BULLETS = 6;
  return items.slice(0, maxItems).map((it) => {
    const allBullets = Array.isArray(it.bullets) ? it.bullets : [];
    const allBulletsZh = Array.isArray(it.bullets_zh) ? it.bullets_zh : [];
    const totalBullets = Math.max(allBullets.length, allBulletsZh.length);
    const hasLongContent = Boolean(
      (it.content && it.content.length > (it.summary?.length || 0) + 120) ||
        (it.content_zh && it.content_zh.length > (it.summary_zh?.length || 0) + 120),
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
      url: it.url,
    };
  });
}

function readAppHtml(): string {
  if (fs.existsSync(APP_HTML_PATH)) {
    return fs.readFileSync(APP_HTML_PATH, "utf8");
  }
  return "<!DOCTYPE html><html><body><p>AI Update Radar UI bundle missing. Run npm run build in plugin/.</p></body></html>";
}

const server = new McpServer(
  { name: "update-radar", version: "1.1.0" },
  { capabilities: { resources: {}, tools: {} } },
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
        prefersBorder: false,
      },
    },
  },
  async () => ({
    contents: [
      {
        uri: APP_URI,
        mimeType: APP_MIME,
        text: readAppHtml(),
        _meta: {
          ui: {
            prefersBorder: false,
          },
        },
      },
    ],
  }),
);

server.registerTool(
  "open_update_radar",
  {
    title: "AI Update Radar",
    description: "Open the AI Update Radar timeline dashboard showing recent Gemini, OpenAI, Claude, and X updates (including Desktop, CLI, and API).",
    inputSchema: {
      product: z.string().optional().describe("Optional category or client filter: Gemini, OpenAI, Claude, X (or specific client like Antigravity Desktop, Codex CLI, Claude Code CLI)"),
      majorOnly: z.boolean().optional().describe("Show only major updates"),
      query: z.string().optional().describe("Optional search keyword"),
    },
    _meta: {
      ui: {
        resourceUri: APP_URI,
      },
      "com.google.antigravity/ui": {
        entrypoints: [
          { type: "aux_pane", title: "AI Update Radar" },
          { type: "global", title: "AI Update Radar" },
        ],
      },
    },
  },
  async (args) => {
    const { dataSource, data } = await fetchUpdates(false);
    const items = compactItemsForApp(Array.isArray(data.items) ? data.items : [], 100);
    const uiState = loadUiState();
    const majorCount = items.filter((it) => it.severity === "major").length;
    const summaryText = `已加载 AI Update Radar（共 ${items.length} 条动态，其中重大更新 ${majorCount} 条；上次巡检：${data.generated_at || "未知"}；数据源：${dataSource}）。`;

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
          query: args?.query,
        },
      },
    };
  },
);

server.registerTool(
  "radar_refresh_updates",
  {
    title: "Refresh Update Radar Feed",
    description: "App-only tool to force-refresh updates from remote or local updates.json.",
    inputSchema: {},
    _meta: {
      ui: {
        visibility: ["app"],
      },
    },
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
        uiState,
      },
    };
  },
);

server.registerTool(
  "radar_get_item_detail",
  {
    title: "Get Full Update Detail",
    description: "App-only tool returning the full untruncated bullets and content for a single update item.",
    inputSchema: {
      id: z.string(),
    },
    _meta: {
      ui: {
        visibility: ["app"],
      },
    },
  },
  async (args) => {
    const { data } = await fetchUpdates(false);
    const item = (data.items || []).find((it) => it.id === args.id);
    if (!item) {
      return {
        content: [{ type: "text", text: `Item ${args.id} not found.` }],
        structuredContent: { item: null },
      };
    }
    return {
      content: [{ type: "text", text: `Loaded full detail for ${item.id}.` }],
      structuredContent: {
        item: {
          ...item,
          totalBullets: Math.max(item.bullets?.length || 0, item.bullets_zh?.length || 0),
          hasMoreContent: false,
        },
      },
    };
  },
);

server.registerTool(
  "radar_translate_item",
  {
    title: "Translate Single Update Item",
    description: "App-only tool to translate (or retranslate) a single update item into Simplified Chinese and cache it.",
    inputSchema: {
      id: z.string(),
      force: z.boolean().optional(),
    },
    _meta: {
      ui: {
        visibility: ["app"],
      },
    },
  },
  async (args) => {
    const { data } = await fetchUpdates(false);
    const item = (data.items || []).find((it) => it.id === args.id);
    if (!item) {
      return {
        content: [{ type: "text", text: `Item ${args.id} not found.` }],
        structuredContent: { item: null },
      };
    }
    if (args.force || !item.title_zh) {
      const bullets = Array.isArray(item.bullets) ? item.bullets : [];
      const contentParas = (item.content || "")
        .split(/\n{2,}/)
        .map((p) => p.trim())
        .filter(Boolean);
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
          hasMoreContent: false,
        },
      },
    };
  },
);

server.registerTool(
  "radar_get_llm_settings",
  {
    title: "Get Translation LLM Settings",
    description: "App-only tool returning masked local LLM translation settings (never exposes raw API keys).",
    inputSchema: {},
    _meta: {
      ui: {
        visibility: ["app"],
      },
    },
  },
  async () => {
    const settings = getPublicLlmSettings();
    return {
      content: [{ type: "text", text: "Loaded masked LLM settings." }],
      structuredContent: { settings },
    };
  },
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
      syncEnv: z.boolean().optional(),
    },
    _meta: {
      ui: {
        visibility: ["app"],
      },
    },
  },
  async (args) => {
    const prev = loadStoredLlmSettings();
    const next: StoredLlmSettings = { ...prev };

    if (args.protocol) next.protocol = args.protocol;
    if (args.base !== undefined) {
      const trimmedBase = args.base.trim();
      if (trimmedBase && !sanitizeGatewayBase(trimmedBase)) {
        return {
          content: [{ type: "text", text: "Invalid API Base URL." }],
          structuredContent: {
            ok: false,
            error: "API Base URL 必须为合法的 http:// 或 https:// 地址",
            settings: getPublicLlmSettings(),
          },
        };
      }
      next.base = trimmedBase.replace(/\/+$/, "");
    }
    if (args.model !== undefined) {
      next.model = args.model.trim();
    }
    if (args.clearKey) {
      next.apiKey = "";
      next.keyCleared = true;
    } else if (args.apiKey !== undefined && args.apiKey.trim()) {
      next.apiKey = args.apiKey.trim();
      next.keyCleared = false;
    }

    writeJsonAtomic(LLM_SETTINGS_PATH, next);

    let syncedEnv = false;
    if (args.syncEnv !== false) {
      const eff = resolveLlmConfig();
      const envUpdates: Record<string, string> = {
        AI_API_PROTOCOL: eff.configuredProtocol === "auto" ? eff.protocol : eff.configuredProtocol,
        AI_API_BASE: eff.base,
        AI_MODEL: eff.model,
      };
      if (args.clearKey) {
        envUpdates.AI_API_KEY = "";
      } else if (args.apiKey !== undefined && args.apiKey.trim()) {
        envUpdates.AI_API_KEY = args.apiKey.trim();
      }
      syncedEnv = syncLlmSettingsToLocalEnv(envUpdates);
    }

    const settings = getPublicLlmSettings();
    return {
      content: [{ type: "text", text: "Saved LLM translation settings." }],
      structuredContent: { ok: true, syncedEnv, settings },
    };
  },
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
      apiKey: z.string().optional(),
    },
    _meta: {
      ui: {
        visibility: ["app"],
      },
    },
  },
  async (args) => {
    const cfg = resolveLlmConfig({
      protocol: args.protocol,
      base: args.base !== undefined && args.base.trim() ? args.base : undefined,
      model: args.model !== undefined && args.model.trim() ? args.model : undefined,
      apiKey: args.apiKey !== undefined && args.apiKey.trim() ? args.apiKey : undefined,
    });
    const t0 = Date.now();
    const res = await callLlmTranslateRaw(["Release notes updated."], cfg, 15_000);
    const latencyMs = Date.now() - t0;
    return {
      content: [{ type: "text", text: res.ok ? `Connectivity OK (${latencyMs}ms)` : `Connectivity failed: ${res.error}` }],
      structuredContent: {
        ok: res.ok,
        latencyMs,
        protocol: cfg.protocol,
        model: cfg.model,
        sample: res.ok && res.items ? res.items[0] : "",
        error: res.error || "",
      },
    };
  },
);

server.registerTool(
  "radar_save_ui_state",
  {
    title: "Save Update Radar UI State",
    description: "App-only tool to persist read/starred IDs and language preference.",
    inputSchema: {
      readIds: z.array(z.string()).optional(),
      starredIds: z.array(z.string()).optional(),
      lang: z.enum(["zh", "en"]).optional(),
    },
    _meta: {
      ui: {
        visibility: ["app"],
      },
    },
  },
  async (args) => {
    const cur = loadUiState();
    const saved = saveUiState({
      readIds: args?.readIds ?? cur.readIds,
      starredIds: args?.starredIds ?? cur.starredIds,
      lang: args?.lang ?? cur.lang,
    });
    return {
      content: [{ type: "text", text: "UI state saved." }],
      structuredContent: { uiState: saved },
    };
  },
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
      limit: z.number().int().min(1).max(50).optional().describe("Maximum items to return (default 10)"),
    },
  },
  async (args) => {
    const { dataSource, data } = await fetchUpdates(false);
    let items = Array.isArray(data.items) ? data.items : [];
    if (args?.product && args.product !== "全部") {
      const target = (args.product === "X 动态" ? "X" : args.product).trim().toLowerCase();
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
      items = items.filter((it) =>
        `${it.title} ${it.title_zh || ""} ${it.summary} ${it.summary_zh || ""} ${(it.tags || []).join(" ")} ${(it.bullets || []).join(" ")} ${(it.bullets_zh || []).join(" ")}`
          .toLowerCase()
          .includes(q),
      );
    }
    const limited = items.slice(0, args?.limit ?? 10);
    const lines = limited.map((it, idx) => {
      const ver = it.version ? ` (${it.version})` : "";
      const title = it.title_zh || it.title;
      const summary = it.summary_zh || it.summary;
      return `${idx + 1}. [${it.product}/${it.severity}]${ver} ${title} (${it.published_at.slice(0, 10)})\n   ${summary}\n   ${it.url}`;
    });
    const text =
      lines.length > 0
        ? `共匹配 ${limited.length} 条更新（上次巡检：${data.generated_at || "未知"}，源：${dataSource}）：\n\n${lines.join("\n\n")}`
        : "当前筛选条件下未匹配到更新条目。";

    return {
      content: [{ type: "text", text }],
      structuredContent: {
        generatedAt: data.generated_at || "",
        dataSource,
        items: compactItemsForApp(limited, limited.length),
      },
    };
  },
);

const transport = new StdioServerTransport();
await server.connect(transport);
