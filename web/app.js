(() => {
  const CATEGORIES = ["全部", "Gemini", "OpenAI", "Claude", "X"];
  const PRODUCT_COLORS = {
    "Antigravity Desktop": "#2563eb",
    "Antigravity CLI": "#4f46e5",
    "Antigravity Blog": "#7c3aed",
    "Gemini CLI": "#0891b2",
    "Gemini API": "#0284c7",
    "Codex App": "#059669",
    "Codex CLI": "#0d9488",
    "OpenAI API": "#16a34a",
    "Claude Desktop": "#d97706",
    "Claude Code CLI": "#ea580c",
    "Claude API": "#b45309",
    Antigravity: "#2563eb",
    Gemini: "#0284c7",
    Claude: "#d97706",
    OpenAI: "#059669",
    X: "#475569",
    "X 动态": "#475569",
  };

  function resolveCategory(item) {
    const raw = String(item?.category || "").trim();
    if (raw) {
      if (raw === "X 动态") return "X";
      if (raw === "Antigravity") return "Gemini";
      return raw;
    }
    const sid = String(item?.source_id || "").toLowerCase();
    const prod = String(item?.product || "").toLowerCase();
    if (sid.startsWith("x-") || prod.startsWith("x ") || prod === "x" || prod === "x 动态") return "X";
    if (sid.includes("antigravity") || sid.includes("gemini") || prod.includes("antigravity") || prod.includes("gemini")) {
      return "Gemini";
    }
    if (sid.includes("claude") || sid.includes("anthropic") || prod.includes("claude")) return "Claude";
    if (sid.includes("openai") || sid.includes("codex") || prod.includes("openai") || prod.includes("codex")) return "OpenAI";
    return "Gemini";
  }

  function resolveColor(item) {
    const prod = String(item?.product || "");
    if (PRODUCT_COLORS[prod]) return PRODUCT_COLORS[prod];
    const cat = resolveCategory(item);
    if (prod.startsWith("X ") || cat === "X") return "#475569";
    return PRODUCT_COLORS[cat] || "#2563eb";
  }

  const STORAGE_KEYS = {
    theme: "aur_theme",
    lang: "aur_lang",
    read: "aur_read_ids",
    starred: "aur_starred_ids",
  };

  const state = {
    items: [],
    generatedAt: "",
    dataBasePrefix: "./",
    lang: loadString(STORAGE_KEYS.lang, "zh"),
    itemLangOverride: new Map(),
    product: "全部",
    majorOnly: false,
    unreadOnly: false,
    starredOnly: false,
    query: "",
    expandedIds: new Set(),
    readIds: new Set(loadJsonArray(STORAGE_KEYS.read)),
    starredIds: new Set(loadJsonArray(STORAGE_KEYS.starred)),
  };

  const els = {
    siteTitle: document.getElementById("site-title"),
    lastSync: document.getElementById("last-sync"),
    langToggle: document.getElementById("lang-toggle"),
    productPills: document.getElementById("product-pills"),
    searchInput: document.getElementById("search-input"),
    searchClear: document.getElementById("search-clear"),
    majorToggle: document.getElementById("major-only-toggle"),
    unreadBtn: document.getElementById("unread-filter-btn"),
    starredBtn: document.getElementById("starred-filter-btn"),
    markAllReadBtn: document.getElementById("mark-all-read-btn"),
    themeToggle: document.getElementById("theme-toggle"),
    themeIcon: document.getElementById("theme-icon"),
    resultCount: document.getElementById("result-count"),
    timelineRoot: document.getElementById("timeline-root"),
    toast: document.getElementById("toast"),
  };

  let toastTimer = null;

  function loadString(key, fallback) {
    try {
      return localStorage.getItem(key) || fallback;
    } catch {
      return fallback;
    }
  }

  function loadJsonArray(key) {
    try {
      const raw = localStorage.getItem(key);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  }

  function saveSet(key, setObj) {
    try {
      localStorage.setItem(key, JSON.stringify(Array.from(setObj).slice(-1000)));
    } catch {
      // Ignore storage quota errors
    }
  }

  function showToast(msg) {
    els.toast.textContent = msg;
    els.toast.hidden = false;
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      els.toast.hidden = true;
    }, 2000);
  }

  function updateLangButton() {
    if (!els.langToggle) return;
    els.langToggle.textContent = state.lang === "zh" ? "🌐 中文" : "🌐 EN";
  }

  function initTheme() {
    const saved = loadString(STORAGE_KEYS.theme, "");
    const prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
    applyTheme(saved || (prefersDark ? "dark" : "light"), false);

    if (window.matchMedia) {
      window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", (ev) => {
        if (!loadString(STORAGE_KEYS.theme, "")) {
          applyTheme(ev.matches ? "dark" : "light", false);
        }
      });
    }
  }

  function applyTheme(theme, persist = true) {
    document.documentElement.setAttribute("data-theme", theme);
    els.themeIcon.textContent = theme === "dark" ? "☀ 浅色" : "☾ 深色";
    if (persist) {
      try {
        localStorage.setItem(STORAGE_KEYS.theme, theme);
      } catch {
        // Ignore
      }
    }
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function safeHttpUrl(raw) {
    try {
      const parsed = new URL(String(raw || "").trim());
      if (parsed.protocol === "http:" || parsed.protocol === "https:") {
        return parsed.href;
      }
    } catch {
      // Invalid URL
    }
    return "";
  }

  function formatDateTime(iso) {
    if (!iso) return "未知";
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return String(iso).slice(0, 16).replace("T", " ");
    const pad = (n) => String(n).padStart(2, "0");
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
  }

  function formatDayKey(iso) {
    if (!iso) return "未知日期";
    return String(iso).slice(0, 10);
  }

  function formatTimeShort(iso) {
    if (!iso) return "";
    return String(iso).slice(11, 16);
  }

  function effectiveLang(item) {
    const chosen = state.itemLangOverride.get(item.id) || state.lang;
    if (chosen === "zh" && item.title_zh) return "zh";
    return "en";
  }

  function getDisplayFields(item) {
    const useZh = effectiveLang(item) === "zh";
    return {
      useZh,
      hasZh: Boolean(item.title_zh),
      title: useZh && item.title_zh ? item.title_zh : item.title,
      summary: useZh && item.summary_zh ? item.summary_zh : item.summary,
      bullets: useZh && Array.isArray(item.bullets_zh) && item.bullets_zh.length > 0 ? item.bullets_zh : (item.bullets || []),
      content: useZh && item.content_zh ? item.content_zh : (item.content || ""),
    };
  }

  function formatBulletHtml(rawBullet) {
    const m = String(rawBullet || "").match(/^\[([^\]]{1,30})\]\s*(.*)$/);
    if (m) {
      return `<li><span class="bullet-cat">${escapeHtml(m[1])}</span>${escapeHtml(m[2])}</li>`;
    }
    return `<li>${escapeHtml(rawBullet)}</li>`;
  }

  function buildMarkdown(item) {
    const f = getDisplayFields(item);
    const sev = item.severity === "major" ? "重大更新 (major)" : "常规动态 (minor)";
    const ver = item.version ? ` \`${item.version}\`` : "";
    const tags = (item.tags || []).join(", ") || "无";
    const lines = [
      `# ${f.title}${ver}`,
      "",
      ...(f.useZh && item.title !== f.title ? [`- **原文标题**：${item.title}`] : []),
      `- **分类**：${resolveCategory(item)}`,
      `- **产品**：${item.product}`,
      `- **来源**：${item.source_name}`,
      `- **重要度**：${sev}`,
      `- **发布时间**：${item.published_at}`,
      `- **标签**：${tags}`,
      `- **官方链接**：${item.url}`,
      "",
      "## 摘要",
      "",
      f.summary || f.title,
      "",
    ];
    if (f.bullets && f.bullets.length > 0) {
      lines.push("## 完整更新要点", "");
      for (const b of f.bullets) {
        lines.push(`- ${b}`);
      }
      lines.push("");
    } else if (f.content && f.content !== f.summary) {
      lines.push("## 完整正文", "", f.content, "");
    }
    return lines.join("\n").trim() + "\n";
  }

  async function copyItemMarkdown(item) {
    const md = buildMarkdown(item);
    try {
      await navigator.clipboard.writeText(md);
      showToast("已复制完整 Markdown 卡片");
    } catch {
      const ta = document.createElement("textarea");
      ta.value = md;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      ta.remove();
      showToast("已复制完整 Markdown 卡片");
    }
  }

  function getFilteredItems() {
    const q = state.query.trim().toLowerCase();
    return state.items.filter((item) => {
      if (state.product !== "全部" && resolveCategory(item) !== state.product) return false;
      if (state.majorOnly && item.severity !== "major") return false;
      if (state.unreadOnly && state.readIds.has(item.id)) return false;
      if (state.starredOnly && !state.starredIds.has(item.id)) return false;
      if (q) {
        const hay = [
          item.title,
          item.title_zh,
          item.summary,
          item.summary_zh,
          resolveCategory(item),
          item.product,
          item.source_name,
          item.version,
          item.content,
          item.content_zh,
          ...(item.tags || []),
          ...(item.bullets || []),
          ...(item.bullets_zh || []),
        ]
          .join(" ")
          .toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }

  function renderPills() {
    const counts = { 全部: state.items.length };
    for (const c of CATEGORIES.slice(1)) counts[c] = 0;
    for (const item of state.items) {
      const cat = resolveCategory(item);
      if (counts[cat] !== undefined) counts[cat] += 1;
    }

    els.productPills.innerHTML = CATEGORIES.map((cat) => {
      const active = state.product === cat ? " active" : "";
      return `
        <button type="button" class="pill${active}" data-product="${escapeHtml(cat)}" role="tab" aria-selected="${state.product === cat}">
          <span>${escapeHtml(cat)}</span>
          <span class="pill-count">${counts[cat] || 0}</span>
        </button>
      `;
    }).join("");
  }

  function renderExpandedBody(item, f) {
    const origSub =
      f.useZh && item.title && item.title !== f.title
        ? `<div class="orig-subtitle">原文：${escapeHtml(item.title)}</div>`
        : "";

    // Extract extra narrative paragraphs not already shown as bullets or summary
    const bulletSet = new Set((f.bullets || []).map((b) => b.trim()));
    const summaryTrim = (f.summary || "").trim();
    const extraParas = (f.content || "")
      .split(/\n{2,}/)
      .map((p) => p.replace(/^-\s+/, "").trim())
      .filter((p) => p && p !== summaryTrim && !bulletSet.has(p));

    const contentHtml =
      extraParas.length > 0
        ? `<div class="content-block">${extraParas.map((p) => `<p>${escapeHtml(p)}</p>`).join("")}</div>`
        : "";

    const bulletsHtml =
      f.bullets && f.bullets.length > 0
        ? `<div class="bullets-header">完整更新明细（共 ${f.bullets.length} 项）</div><ul class="bullets">${f.bullets.map(formatBulletHtml).join("")}</ul>`
        : "";

    const tagsHtml =
      item.tags && item.tags.length > 0
        ? `<div class="tag-list">${item.tags.map((t) => `<span class="tag"># ${escapeHtml(t)}</span>`).join("")}</div>`
        : "";

    const langToggleBtn = f.hasZh
      ? `<button type="button" class="btn" data-action="toggle-item-lang" data-id="${escapeHtml(item.id)}">${f.useZh ? "🌐 查看原文" : "🌐 切回中文"}</button>`
      : "";

    const isRead = state.readIds.has(item.id);
    const isStarred = state.starredIds.has(item.id);
    const safeUrl = safeHttpUrl(item.url);
    const openLinkHtml = safeUrl
      ? `<a class="btn btn-primary" href="${escapeHtml(safeUrl)}" target="_blank" rel="noopener noreferrer">官方原文 ↗</a>`
      : "";

    return `
      ${origSub}
      ${contentHtml}
      ${bulletsHtml}
      ${tagsHtml}
      <div class="card-actions">
        <div class="action-group">
          ${openLinkHtml}
          ${langToggleBtn}
          <button type="button" class="btn" data-action="copy-md" data-id="${escapeHtml(item.id)}">复制 Markdown</button>
          <button type="button" class="btn${isStarred ? " starred" : ""}" data-action="star" data-id="${escapeHtml(item.id)}">${isStarred ? "★ 已收藏" : "☆ 收藏"}</button>
          <button type="button" class="btn" data-action="toggle-read" data-id="${escapeHtml(item.id)}">${isRead ? "标为未读" : "标为已读"}</button>
        </div>
        <span class="source-label">${escapeHtml(item.source_name)}</span>
      </div>
    `;
  }

  function renderTimeline() {
    const filtered = getFilteredItems();
    const unreadCount = filtered.filter((it) => !state.readIds.has(it.id)).length;
    const majorCount = filtered.filter((it) => it.severity === "major").length;
    els.resultCount.textContent = `显示 ${filtered.length} 条动态（重大 ${majorCount} · 未读 ${unreadCount}）`;

    if (filtered.length === 0) {
      els.timelineRoot.innerHTML = `<div class="empty-state">当前筛选条件下暂无更新动态</div>`;
      return;
    }

    const groups = new Map();
    for (const item of filtered) {
      const day = formatDayKey(item.published_at);
      if (!groups.has(day)) groups.set(day, []);
      groups.get(day).push(item);
    }

    const htmlParts = [];
    for (const [day, groupItems] of groups.entries()) {
      const rows = groupItems
        .map((item) => {
          const color = resolveColor(item);
          const isRead = state.readIds.has(item.id);
          const isExpanded = state.expandedIds.has(item.id);
          const isMajor = item.severity === "major";
          const f = getDisplayFields(item);
          const bulletCount = f.bullets ? f.bullets.length : 0;

          return `
            <div class="card-row" style="--node-color:${color}">
              <span class="timeline-node${isMajor ? " major" : ""}" aria-hidden="true"></span>
              <article class="card${isRead ? " read" : ""}${isExpanded ? " expanded" : ""}" data-id="${escapeHtml(item.id)}">
                <div class="card-head" data-action="toggle" data-id="${escapeHtml(item.id)}">
                  <div class="card-meta">
                    <div class="badges">
                      ${isRead ? "" : '<span class="unread-dot" title="未读"></span>'}
                      <span class="badge badge-product">${escapeHtml(item.product)}</span>
                      ${item.version ? `<span class="badge badge-version">${escapeHtml(item.version)}</span>` : ""}
                      <span class="badge ${isMajor ? "badge-major" : "badge-minor"}">${isMajor ? "重大更新" : "常规动态"}</span>
                      ${bulletCount > 1 ? `<span class="badge badge-count">${bulletCount} 项明细</span>` : ""}
                    </div>
                    <span class="card-time">${escapeHtml(formatTimeShort(item.published_at))}</span>
                  </div>
                  <div class="card-title-row">
                    <h2 class="card-title">${escapeHtml(f.title)}</h2>
                    <span class="card-chevron" aria-hidden="true">▾</span>
                  </div>
                  <p class="card-summary">${escapeHtml(f.summary)}</p>
                </div>

                <div class="card-body">
                  ${isExpanded ? renderExpandedBody(item, f) : ""}
                </div>
              </article>
            </div>
          `;
        })
        .join("");

      htmlParts.push(`
        <div class="date-group">
          <div class="date-heading">${escapeHtml(day)}</div>
          <div class="timeline-list">${rows}</div>
        </div>
      `);
    }

    els.timelineRoot.innerHTML = htmlParts.join("");
  }

  async function loadData() {
    const candidates = [
      { url: "./data/updates.json", prefix: "./" },
      { url: "../data/updates.json", prefix: "../" },
    ];
    let payload = null;
    for (const c of candidates) {
      try {
        const res = await fetch(`${c.url}?t=${Date.now()}`, { cache: "no-store" });
        if (res.ok) {
          payload = await res.json();
          state.dataBasePrefix = c.prefix;
          break;
        }
      } catch {
        // Try next path
      }
    }

    if (!payload) {
      els.lastSync.textContent = "等待数据初始化";
      els.resultCount.textContent = "未找到 updates.json";
      els.timelineRoot.innerHTML = `<div class="empty-state">暂未读取到更新数据，请先运行 <code>python monitor/run.py</code> 生成 <code>data/updates.json</code>。</div>`;
      return;
    }

    if (payload.site_title) {
      els.siteTitle.textContent = payload.site_title;
      document.title = payload.site_title;
    }
    state.generatedAt = payload.generated_at || "";
    state.items = Array.isArray(payload.items) ? payload.items : [];
    els.lastSync.textContent = `上次云端巡检：${formatDateTime(state.generatedAt)}`;

    renderPills();
    renderTimeline();
    focusItemFromUrl();
  }

  function focusItemFromUrl() {
    let targetId = "";
    try {
      targetId = new URLSearchParams(window.location.search).get("item") || "";
    } catch {
      return;
    }
    if (!targetId) return;
    const exists = state.items.some((it) => it.id === targetId);
    if (!exists) return;

    state.product = "全部";
    state.majorOnly = false;
    state.unreadOnly = false;
    state.starredOnly = false;
    state.query = "";
    state.expandedIds.add(targetId);
    if (!state.readIds.has(targetId)) {
      state.readIds.add(targetId);
      saveSet(STORAGE_KEYS.read, state.readIds);
    }
    renderPills();
    renderTimeline();

    window.requestAnimationFrame(() => {
      const cards = els.timelineRoot.querySelectorAll("article.card");
      for (const card of cards) {
        if (card.dataset.id === targetId) {
          card.scrollIntoView({ behavior: "smooth", block: "center" });
          card.classList.add("card-focus");
          window.setTimeout(() => card.classList.remove("card-focus"), 2400);
          break;
        }
      }
    });
  }

  function bindEvents() {
    if (els.langToggle) {
      els.langToggle.addEventListener("click", () => {
        state.lang = state.lang === "zh" ? "en" : "zh";
        state.itemLangOverride.clear();
        try {
          localStorage.setItem(STORAGE_KEYS.lang, state.lang);
        } catch {
          // Ignore
        }
        updateLangButton();
        renderTimeline();
        showToast(state.lang === "zh" ? "已切换为中文视图" : "已切换为英文原文");
      });
    }

    els.productPills.addEventListener("click", (ev) => {
      const btn = ev.target.closest("[data-product]");
      if (!btn) return;
      state.product = btn.dataset.product;
      renderPills();
      renderTimeline();
    });

    els.searchInput.addEventListener("input", (ev) => {
      state.query = ev.target.value;
      els.searchClear.hidden = !state.query;
      renderTimeline();
    });

    els.searchClear.addEventListener("click", () => {
      state.query = "";
      els.searchInput.value = "";
      els.searchClear.hidden = true;
      renderTimeline();
      els.searchInput.focus();
    });

    els.majorToggle.addEventListener("change", (ev) => {
      state.majorOnly = ev.target.checked;
      renderTimeline();
    });

    els.unreadBtn.addEventListener("click", () => {
      state.unreadOnly = !state.unreadOnly;
      els.unreadBtn.setAttribute("aria-pressed", String(state.unreadOnly));
      renderTimeline();
    });

    els.starredBtn.addEventListener("click", () => {
      state.starredOnly = !state.starredOnly;
      els.starredBtn.setAttribute("aria-pressed", String(state.starredOnly));
      renderTimeline();
    });

    els.markAllReadBtn.addEventListener("click", () => {
      for (const item of getFilteredItems()) {
        state.readIds.add(item.id);
      }
      saveSet(STORAGE_KEYS.read, state.readIds);
      renderTimeline();
      showToast("当前列表已全部标为已读");
    });

    els.themeToggle.addEventListener("click", () => {
      const current = document.documentElement.getAttribute("data-theme") || "light";
      applyTheme(current === "dark" ? "light" : "dark", true);
    });

    els.timelineRoot.addEventListener("click", (ev) => {
      const target = ev.target.closest("[data-action]");
      if (!target) return;
      const action = target.dataset.action;
      const id = target.dataset.id;
      const item = state.items.find((it) => it.id === id);
      if (!item) return;

      if (action === "toggle") {
        if (state.expandedIds.has(id)) {
          state.expandedIds.delete(id);
        } else {
          state.expandedIds.add(id);
          if (!state.readIds.has(id)) {
            state.readIds.add(id);
            saveSet(STORAGE_KEYS.read, state.readIds);
          }
        }
        renderTimeline();
      } else if (action === "toggle-item-lang") {
        const cur = effectiveLang(item);
        state.itemLangOverride.set(id, cur === "zh" ? "en" : "zh");
        renderTimeline();
      } else if (action === "copy-md") {
        copyItemMarkdown(item);
      } else if (action === "star") {
        if (state.starredIds.has(id)) {
          state.starredIds.delete(id);
        } else {
          state.starredIds.add(id);
        }
        saveSet(STORAGE_KEYS.starred, state.starredIds);
        renderTimeline();
      } else if (action === "toggle-read") {
        if (state.readIds.has(id)) {
          state.readIds.delete(id);
        } else {
          state.readIds.add(id);
        }
        saveSet(STORAGE_KEYS.read, state.readIds);
        renderTimeline();
      }
    });

    document.addEventListener("keydown", (ev) => {
      if (ev.key === "/" && document.activeElement !== els.searchInput) {
        ev.preventDefault();
        els.searchInput.focus();
      }
    });
  }

  initTheme();
  updateLangButton();
  bindEvents();
  loadData();
})();
