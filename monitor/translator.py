"""Zero-dependency multi-backend Chinese translator (Anthropic/OpenAI LLM -> Gemini -> gtx -> MyMemory)."""

from __future__ import annotations

import concurrent.futures
import json
import os
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from .utils import clean_text

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
MODEL_TOKEN_RE = re.compile(r"\b(?:gpt|GPT|claude|Claude|gemini|Gemini)[-\s]?[0-9]+(?:[.\-][0-9a-zA-Z]+)*\b")


def _mask_model_tokens(lines: List[str]) -> Tuple[List[str], Dict[str, str]]:
    """Replace model identifiers with placeholders so API gateways cannot rewrite them."""
    mapping: Dict[str, str] = {}
    rev: Dict[str, str] = {}
    masked: List[str] = []

    def _repl(match: re.Match) -> str:
        tok = match.group(0)
        if tok not in rev:
            ph = f"__AURM{len(rev)}__"
            rev[tok] = ph
            mapping[ph] = tok
        return rev[tok]

    for ln in lines:
        masked.append(MODEL_TOKEN_RE.sub(_repl, ln))
    return masked, mapping


def _unmask_model_tokens(lines: List[str], mapping: Dict[str, str]) -> List[str]:
    if not mapping:
        return lines
    out: List[str] = []
    for ln in lines:
        val = ln
        for ph, orig in mapping.items():
            val = val.replace(ph, orig)
        out.append(val)
    return out

# Process-local circuit breakers so we never hammer rate-limited endpoints
_GTX_BLOCKED = False
_MYMEMORY_BLOCKED = False


def is_mostly_chinese(text: str) -> bool:
    if not text:
        return True
    cjk_count = len(CJK_RE.findall(text))
    latin_count = len(re.findall(r"[A-Za-z]", text))
    return cjk_count >= 4 and cjk_count >= latin_count * 0.4


def get_llm_config() -> Optional[Dict[str, str]]:
    api_key = os.environ.get("AI_API_KEY", "").strip()
    if not api_key:
        return None
    model = os.environ.get("AI_MODEL", "claude-sonnet-5-5").strip()
    raw_base = os.environ.get("AI_API_BASE", "").strip().rstrip("/")
    protocol = os.environ.get("AI_API_PROTOCOL", "").strip().lower()
    if protocol not in ("anthropic", "openai"):
        if "claude" in model.lower() or (raw_base.endswith("/api") and "/openai" not in raw_base.lower()):
            protocol = "anthropic"
        else:
            protocol = "openai"
    base = raw_base or ("https://api.anthropic.com" if protocol == "anthropic" else "https://api.openai.com/v1")
    return {
        "api_key": api_key,
        "base": base,
        "model": model,
        "protocol": protocol,
    }


def _extract_json_array(text: str) -> Optional[List[str]]:
    if not text:
        return None
    cleaned = text.strip()
    # Strip markdown code fence if present
    fence_m = re.search(r"```(?:json)?\s*(\[[\s\S]*?\])\s*```", cleaned, flags=re.IGNORECASE)
    if fence_m:
        cleaned = fence_m.group(1)
    else:
        arr_m = re.search(r"\[[\s\S]*\]", cleaned)
        if arr_m:
            cleaned = arr_m.group(0)
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, list):
            return [str(x).strip() for x in parsed]
    except json.JSONDecodeError:
        return None
    return None


def _call_anthropic_messages(
    cfg: Dict[str, str],
    system_prompt: str,
    user_prompt: str,
    timeout: int = 35,
) -> Optional[str]:
    base = cfg["base"]
    if base.endswith("/v1/messages"):
        url = base
    elif base.endswith("/v1"):
        url = f"{base}/messages"
    else:
        url = f"{base}/v1/messages"

    payload = json.dumps(
        {
            "model": cfg["model"],
            "max_tokens": 4096,
            "temperature": 0.1,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Authorization": f"Bearer {cfg['api_key']}",
            "x-api-key": cfg["api_key"],
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
            "User-Agent": "AI-Update-Radar/1.0",
        },
        method="POST",
    )
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    blocks = data.get("content", [])
    return "".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text").strip()


def _call_openai_chat(
    cfg: Dict[str, str],
    system_prompt: str,
    user_prompt: str,
    timeout: int = 35,
) -> Optional[str]:
    base = cfg["base"]
    if base.endswith("/chat/completions"):
        url = base
    else:
        url = f"{base}/chat/completions"

    payload = json.dumps(
        {
            "model": cfg["model"],
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Authorization": f"Bearer {cfg['api_key']}",
            "Content-Type": "application/json",
            "User-Agent": "AI-Update-Radar/1.0",
        },
        method="POST",
    )
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    choices = data.get("choices", [])
    if not choices:
        return None
    return str(choices[0].get("message", {}).get("content", "")).strip()


def _translate_via_configured_llm(
    lines: List[str],
    timeout: int = 35,
) -> Optional[Tuple[List[str], str]]:
    """Translate a list of strings via user-configured Anthropic/OpenAI compatible LLM."""
    cfg = get_llm_config()
    if not cfg or not lines:
        return None

    system_prompt = (
        "你是资深 AI 产品与开发者工具技术翻译官。"
        "任务：将输入的 JSON 字符串数组逐条精准翻译为自然、专业、简洁的简体中文。"
        "严格要求：\n"
        "1. 原样保留所有形如 __AURM0__ 的占位符以及产品名、版本号、CLI命令、API路径、参数名和代码标识符（可将 [Improvements] 译为 [改进]，[Fixes] 译为 [修复]，[Feature] 译为 [新特性]）。\n"
        "2. 必须返回严格合法的 JSON 字符串数组，元素个数必须与输入完全一致（1 对 1 对应，不得合并或拆分元素）。\n"
        "3. 仅输出 JSON 数组本身，不要输出任何额外说明或 Markdown 以外的文字。"
    )
    masked_lines, token_map = _mask_model_tokens(lines)
    user_prompt = json.dumps(masked_lines, ensure_ascii=False)

    try:
        if cfg["protocol"] == "anthropic":
            raw = _call_anthropic_messages(cfg, system_prompt, user_prompt, timeout=timeout)
        else:
            raw = _call_openai_chat(cfg, system_prompt, user_prompt, timeout=timeout)
    except Exception:  # noqa: BLE001
        return None

    arr = _extract_json_array(raw or "")
    if arr is not None and len(arr) == len(lines):
        restored = _unmask_model_tokens(arr, token_map)
        return [tr or orig for tr, orig in zip(restored, lines)], cfg["model"]

    # If model slightly drifted element count on a large chunk, bisect cleanly
    if len(lines) > 1:
        mid = len(lines) // 2
        left = _translate_via_configured_llm(lines[:mid], timeout=timeout)
        right = _translate_via_configured_llm(lines[mid:], timeout=timeout)
        if left is not None and right is not None:
            return left[0] + right[0], cfg["model"]

    return None


def _translate_via_gemini(lines: List[str], timeout: int = 18) -> Optional[List[str]]:
    """Optional high-quality batch translation when GEMINI_API_KEY is configured."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key or not lines:
        return None
    endpoint = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    prompt = (
        "将以下 JSON 字符串数组逐条精准翻译为简体中文，保留产品名/模型名/版本号/API路径/代码标识符原文。"
        "仅返回等长的 JSON 字符串数组，不要输出任何额外解释：\n"
        + json.dumps(lines, ensure_ascii=False)
    )
    payload = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )
    try:
        ctx = ssl.create_default_context()
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        arr = _extract_json_array(text)
        if arr is not None and len(arr) == len(lines):
            return [x or orig for x, orig in zip(arr, lines)]
    except Exception:  # noqa: BLE001
        return None
    return None


def _translate_via_gtx(text: str, timeout: int = 10) -> Optional[str]:
    global _GTX_BLOCKED
    if _GTX_BLOCKED or not text or not text.strip():
        return None
    if is_mostly_chinese(text):
        return text

    endpoint = "https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=zh-CN&dt=t"
    body = urllib.parse.urlencode({"q": text}).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=body,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Content-Type": "application/x-www-form-urlencoded; charset=utf-8",
        },
        method="POST",
    )
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        if exc.code in (429, 403):
            _GTX_BLOCKED = True
        return None
    except Exception:  # noqa: BLE001
        return None

    try:
        parsed = json.loads(raw)
        if not isinstance(parsed, list) or not parsed or not isinstance(parsed[0], list):
            return None
        parts = [seg[0] for seg in parsed[0] if isinstance(seg, list) and seg and isinstance(seg[0], str)]
        return "".join(parts).strip() or None
    except Exception:  # noqa: BLE001
        return None


def _translate_via_mymemory_single(text: str, timeout: int = 8) -> Optional[str]:
    global _MYMEMORY_BLOCKED
    if _MYMEMORY_BLOCKED or not text or not text.strip():
        return None
    if is_mostly_chinese(text):
        return text

    if len(text) > 450:
        segments = re.split(r"(?<=[.!?。！？])\s+", text)
        pieces: List[str] = []
        buf = ""
        for seg in segments:
            if buf and len(buf) + len(seg) + 1 > 440:
                tr = _translate_via_mymemory_single(buf, timeout=timeout)
                pieces.append(tr or buf)
                buf = seg
            else:
                buf = f"{buf} {seg}".strip() if buf else seg
        if buf:
            tr = _translate_via_mymemory_single(buf[:440], timeout=timeout)
            pieces.append(tr or buf)
        joined = " ".join(pieces).strip()
        return joined if joined != text else None

    url = (
        "https://api.mymemory.translated.net/get?"
        + urllib.parse.urlencode({"q": text, "langpair": "en|zh-CN"})
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}, method="GET")
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as exc:
        if exc.code in (429, 403):
            _MYMEMORY_BLOCKED = True
        return None
    except Exception:  # noqa: BLE001
        return None

    status = data.get("responseStatus")
    if status == 429 or "MYMEMORY WARNING" in str(data.get("responseDetails", "")).upper():
        _MYMEMORY_BLOCKED = True
        return None
    tr = str((data.get("responseData") or {}).get("translatedText") or "").strip()
    if not tr or "MYMEMORY WARNING" in tr.upper():
        if "MYMEMORY WARNING" in tr.upper():
            _MYMEMORY_BLOCKED = True
        return None
    return tr


def _translate_chunk_gtx(lines: List[str], timeout: int) -> Optional[List[str]]:
    if not lines or _GTX_BLOCKED:
        return None
    if len(lines) == 1:
        tr = _translate_via_gtx(lines[0], timeout=timeout)
        return [tr] if tr else None
    blob = _translate_via_gtx("\n".join(lines), timeout=timeout)
    if not blob:
        return None
    out = [ln.strip() for ln in blob.splitlines() if ln.strip()]
    if len(out) == len(lines):
        return out
    mid = len(lines) // 2
    left = _translate_chunk_gtx(lines[:mid], timeout)
    right = _translate_chunk_gtx(lines[mid:], timeout)
    if left is not None and right is not None:
        return left + right
    return None


def translate_texts_batch(
    texts: List[str],
    timeout: int = 35,
    deadline: Optional[float] = None,
) -> List[str]:
    """Translate a list of strings to zh-CN using Configured LLM -> Gemini -> gtx -> MyMemory."""
    if not texts:
        return []

    results = list(texts)
    pending_indices: List[int] = []
    normalized_lines: Dict[int, str] = {}
    for idx, t in enumerate(texts):
        single = re.sub(r"[\r\n]+", " ", t or "").strip()
        if single and not is_mostly_chinese(single):
            pending_indices.append(idx)
            normalized_lines[idx] = single

    if not pending_indices:
        return results

    has_llm = get_llm_config() is not None
    max_chunk_chars = 5000 if has_llm else 2400
    max_chunk_lines = 45 if has_llm else 25

    chunks: List[List[int]] = []
    cur_chunk: List[int] = []
    cur_len = 0
    for idx in pending_indices:
        line = normalized_lines[idx]
        add_len = len(line) + 1
        if cur_chunk and (cur_len + add_len > max_chunk_chars or len(cur_chunk) >= max_chunk_lines):
            chunks.append(cur_chunk)
            cur_chunk = []
            cur_len = 0
        cur_chunk.append(idx)
        cur_len += add_len
    if cur_chunk:
        chunks.append(cur_chunk)

    for chunk in chunks:
        if deadline is not None and time.monotonic() >= deadline:
            break
        batch_in = [normalized_lines[i] for i in chunk]

        # 1. Primary: User-configured Anthropic / OpenAI-compatible LLM
        if has_llm:
            llm_res = _translate_via_configured_llm(batch_in, timeout=timeout)
            if llm_res is not None:
                for i, tr in zip(chunk, llm_res[0]):
                    results[i] = tr
                continue

        # 2. Secondary: Optional Gemini API key
        gem_out = _translate_via_gemini(batch_in, timeout=min(timeout, 20))
        if gem_out is not None:
            for i, tr in zip(chunk, gem_out):
                results[i] = tr
            continue

        # 3. Fallback: Keyless Google gtx
        if not _GTX_BLOCKED:
            gtx_out = _translate_chunk_gtx(batch_in, timeout=min(timeout, 10))
            if gtx_out is not None:
                for i, tr in zip(chunk, gtx_out):
                    results[i] = tr
                continue

        # 4. Fallback: Keyless MyMemory
        if not _MYMEMORY_BLOCKED:
            for i in chunk:
                if _MYMEMORY_BLOCKED or (deadline is not None and time.monotonic() >= deadline):
                    break
                if i >= 6 and len(texts) > 8:
                    continue
                tr = _translate_via_mymemory_single(normalized_lines[i], timeout=6)
                if tr:
                    results[i] = tr

    return results


def translate_item_inplace(
    item: Dict[str, Any],
    *,
    timeout: int = 35,
    deadline: Optional[float] = None,
    force: bool = False,
) -> bool:
    """Populate title_zh, summary_zh, bullets_zh, content_zh on an update item."""
    if os.environ.get("UPDATE_RADAR_DISABLE_TRANSLATE", "").strip() in ("1", "true", "yes"):
        return False
    if not force and item.get("translated") and item.get("title_zh"):
        return True
    if deadline is not None and time.monotonic() >= deadline:
        return False

    title = str(item.get("title") or "")
    summary = str(item.get("summary") or "")
    bullets = [str(b) for b in (item.get("bullets") or [])]
    content = str(item.get("content") or "")
    content_paras = [p.strip() for p in content.split("\n\n") if p.strip()] if content else []

    batch: List[str] = [title, summary] + bullets
    extra_paras: List[str] = []
    known = {clean_text(title), clean_text(summary)} | {clean_text(b) for b in bullets}
    for p in content_paras:
        cp = clean_text(re.sub(r"^-\s+", "", p))
        if cp and cp not in known:
            extra_paras.append(cp)
            known.add(cp)
    batch.extend(extra_paras)

    translated = translate_texts_batch(batch, timeout=timeout, deadline=deadline)
    title_zh = translated[0]
    summary_zh = translated[1]
    if title_zh == title and summary_zh == summary and not is_mostly_chinese(title):
        return False

    bullets_zh = translated[2 : 2 + len(bullets)]
    extra_zh_map = {
        clean_text(orig): tr
        for orig, tr in zip(extra_paras, translated[2 + len(bullets) :])
    }
    bullet_zh_map = {clean_text(orig): tr for orig, tr in zip(bullets, bullets_zh)}
    bullet_zh_map[clean_text(title)] = title_zh
    bullet_zh_map[clean_text(summary)] = summary_zh

    if content_paras:
        content_zh_parts = []
        for p in content_paras:
            is_bullet_line = p.startswith("- ")
            key = clean_text(p[2:] if is_bullet_line else p)
            tr_val = extra_zh_map.get(key) or bullet_zh_map.get(key) or (p[2:] if is_bullet_line else p)
            content_zh_parts.append(f"- {tr_val}" if is_bullet_line else tr_val)
        content_zh = "\n\n".join(content_zh_parts)
    else:
        content_zh = summary_zh

    llm_cfg = get_llm_config()
    item["title_zh"] = title_zh
    item["summary_zh"] = summary_zh
    item["bullets_zh"] = bullets_zh
    item["content_zh"] = content_zh
    item["translated"] = True
    item["translator"] = llm_cfg["model"] if llm_cfg else "fallback"
    return True


def translate_items_batch(
    items: List[Dict[str, Any]],
    *,
    timeout: int = 35,
    max_items: int = 100,
    time_budget_seconds: float = 180.0,
    force_retranslate: bool = False,
) -> int:
    """Translate untranslated items (concurrently when an LLM key is configured)."""
    if os.environ.get("UPDATE_RADAR_DISABLE_TRANSLATE", "").strip() in ("1", "true", "yes"):
        return 0
    llm_cfg = get_llm_config()
    target_model = llm_cfg["model"] if llm_cfg else ""

    if force_retranslate and target_model:
        pending = [it for it in items if it.get("translator") != target_model][:max_items]
    else:
        pending = [it for it in items if not (it.get("translated") and it.get("title_zh"))][:max_items]
    if not pending:
        return 0

    budget = time_budget_seconds if llm_cfg else min(time_budget_seconds, 35.0)
    deadline = time.monotonic() + budget

    if llm_cfg:
        def _work(it: Dict[str, Any]) -> bool:
            try:
                return translate_item_inplace(it, timeout=timeout, deadline=deadline, force=force_retranslate)
            except Exception:  # noqa: BLE001
                return False

        ok_count = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(5, len(pending))) as pool:
            for ok in pool.map(_work, pending):
                if ok:
                    ok_count += 1
        return ok_count

    ok_count = 0
    for item in pending:
        if time.monotonic() >= deadline:
            break
        if _GTX_BLOCKED and _MYMEMORY_BLOCKED and not os.environ.get("GEMINI_API_KEY", "").strip():
            break
        try:
            if translate_item_inplace(item, timeout=min(timeout, 10), deadline=deadline):
                ok_count += 1
        except Exception:  # noqa: BLE001
            continue
    return ok_count


def summarize_items_for_email(
    items: List[Dict[str, Any]],
    *,
    timeout: int = 40,
) -> Dict[str, str]:
    """Generate concise Chinese email briefs for a batch of items using the configured LLM.

    Returns a mapping of {item_id: brief_zh}. Falls back to {} when no LLM key is
    configured or if the request fails, allowing the renderer to use summary_zh cleanly.
    """
    if not items or os.environ.get("UPDATE_RADAR_DISABLE_TRANSLATE", "").strip() in ("1", "true", "yes"):
        return {}
    cfg = get_llm_config()
    if not cfg:
        return {}

    raw_inputs: List[str] = []
    item_ids: List[str] = []
    for it in items:
        iid = str(it.get("id") or "")
        if not iid:
            continue
        title = str(it.get("title_zh") or it.get("title") or "").strip()
        summary = str(it.get("summary_zh") or it.get("summary") or "").strip()
        bullets = [str(b).strip() for b in (it.get("bullets_zh") or it.get("bullets") or []) if str(b).strip()]
        content = str(it.get("content_zh") or it.get("content") or "").strip()
        parts = [f"产品: {it.get('product', '')}"]
        if it.get("version"):
            parts.append(f"版本: {it['version']}")
        parts.append(f"标题: {title}")
        if summary:
            parts.append(f"摘要: {summary}")
        if bullets:
            bullet_block = "\n".join(f"- {b}" for b in bullets[:25])
            parts.append(f"明细:\n{bullet_block}")
        elif content and content != summary:
            parts.append(f"正文:\n{content[:1200]}")
        raw_inputs.append("\n".join(parts)[:2200])
        item_ids.append(iid)

    if not raw_inputs:
        return {}

    masked_inputs, token_map = _mask_model_tokens(raw_inputs)
    system_prompt = (
        "你是 AI 产品更新邮件编辑。请为输入 JSON 数组中的每条官方更新分别提炼一段中文梗概。\n"
        "严格要求：\n"
        "1. 尽可能精简、惜字如金，但必须完整涵盖本次更新的核心大头特性与重要变更，果断略去零碎小修复和次要细节。\n"
        "2. 使用自然流畅的纯文本中文陈述，不要添加项目符号、序号、引号或 Markdown 标记。\n"
        "3. 原样保留所有形如 __AURM0__ 的占位符，以及产品名、版本号、CLI 命令、API 名称等专有名词。\n"
        "4. 返回严格合法的 JSON 字符串数组，元素个数与顺序必须和输入完全一致；除 JSON 数组外不要输出任何多余文字。"
    )
    user_prompt = json.dumps(masked_inputs, ensure_ascii=False)

    try:
        if cfg["protocol"] == "anthropic":
            raw = _call_anthropic_messages(cfg, system_prompt, user_prompt, timeout=timeout)
        else:
            raw = _call_openai_chat(cfg, system_prompt, user_prompt, timeout=timeout)
    except Exception:  # noqa: BLE001
        return {}

    arr = _extract_json_array(raw or "")
    if not arr or len(arr) != len(item_ids):
        return {}

    restored = _unmask_model_tokens(arr, token_map)
    return {
        iid: clean_text(brief)
        for iid, brief in zip(item_ids, restored)
        if clean_text(brief)
    }
