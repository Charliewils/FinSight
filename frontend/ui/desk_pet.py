from __future__ import annotations

import base64
import json
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from frontend.api_client import API_BASE
from frontend.i18n import tr
from frontend.ui.agent_stream import stream_chat_events
from frontend.ui.chat_avatars import chat_avatar
from frontend.ui.chat_render import ThinkingPanel, normalize_message, render_assistant_message
from frontend.ui.kitty_svg import KITTY_SVG, KITTY_SVG_CSS
from frontend.ui.pet_signals import pop_pending_notification

# 保留给需要长时间等待动画的场景（如批量分析）；桌宠内部也用它标记「循环等待」态
LOADING_MOOD = "loading"

# 桌宠挂在 parent body 上，样式必须进主页面（components.html 的 <style> 只在 iframe 里）
_KITTY_PARENT_CSS = """
#fs-terminal-kitty {
  width: 132px !important;
  height: 132px !important;
  overflow: visible !important;
  touch-action: none !important;
  cursor: grab !important;
  user-select: none !important;
  -webkit-user-select: none !important;
  pointer-events: auto !important;
  /* 透明底也要吃满命中区，避免点到圆形外的四角穿透到下层页面 */
  background: transparent !important;
}
#fs-terminal-kitty.fs-kitty--dragging {
  cursor: grabbing !important;
  z-index: 1000002 !important;
}
#fs-terminal-kitty.fs-kitty--dragging .fs-kitty__crt {
  animation: none !important;
}
#fs-terminal-kitty .fs-kitty__shell {
  position: relative !important;
  filter: drop-shadow(0 6px 12px rgba(15, 23, 42, 0.14));
}
#fs-terminal-kitty .fs-kitty__crt {
  position: relative !important;
  box-sizing: border-box !important;
  width: 132px !important;
  height: 132px !important;
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  overflow: visible !important;
  background: transparent !important;
  border: none !important;
  border-radius: 0 !important;
  padding: 0 !important;
  box-shadow: none !important;
  animation: fsKittyBob 2.4s ease-in-out infinite;
  transform-origin: 50% 70%;
}
/* 待机小动作：盖过默认 bob */
#fs-terminal-kitty .fs-kitty__shell[data-fidget="tilt"] .fs-kitty__crt {
  animation: fsKittyFidgetTilt 0.85s ease-in-out !important;
}
#fs-terminal-kitty .fs-kitty__shell[data-fidget="bounce"] .fs-kitty__crt {
  animation: fsKittyFidgetBounce 0.7s cubic-bezier(0.34, 1.4, 0.64, 1) !important;
}
#fs-terminal-kitty .fs-kitty__shell[data-fidget="nod"] .fs-kitty__crt {
  animation: fsKittyFidgetNod 0.75s ease-in-out !important;
}
#fs-terminal-kitty .fs-kitty__shell[data-fidget="sway"] .fs-kitty__crt {
  animation: fsKittyFidgetSway 1s ease-in-out !important;
}
#fs-terminal-kitty .fs-kitty__shell[data-fidget="peek"] .fs-kitty__crt {
  animation: fsKittyFidgetPeek 0.9s ease-in-out !important;
}
#fs-terminal-kitty .fs-kitty__shell[data-fidget="sparkle"] .fs-kitty__crt {
  animation: fsKittyFidgetSparkle 0.85s ease !important;
}
#fs-terminal-kitty .fs-kitty__shell[data-fidget="stretch"] .fs-kitty__crt {
  animation: fsKittyFidgetStretch 0.95s ease-in-out !important;
}
#fs-terminal-kitty .fs-kitty__heart {
  position: absolute !important;
  z-index: 6 !important;
  top: 8px !important;
  right: 10px !important;
  font-size: 14px !important;
  line-height: 1 !important;
  opacity: 0;
  pointer-events: none !important;
  filter: drop-shadow(0 1px 2px rgba(244, 114, 182, 0.35));
}
#fs-terminal-kitty .fs-kitty__shell[data-fidget="sparkle"] .fs-kitty__heart {
  animation: fsKittyHeartPop 0.9s ease forwards !important;
}
#fs-terminal-kitty .fs-kitty__sprite,
#fs-terminal-kitty .fs-kitty__svg {
  width: 124px !important;
  height: 124px !important;
  max-width: 124px !important;
  max-height: 124px !important;
  object-fit: contain !important;
  object-position: center center !important;
  display: block !important;
  -webkit-user-drag: none !important;
  user-drag: none !important;
  pointer-events: none !important;
}
#fs-terminal-kitty .fs-kitty__avatar {
  width: 124px !important;
  height: 124px !important;
  min-width: 124px !important;
  min-height: 124px !important;
  display: flex !important;
  justify-content: center;
  align-items: center;
  flex-shrink: 0 !important;
  overflow: visible !important;
}
#fs-terminal-kitty .fs-kitty__tag { display: none !important; }
#fs-terminal-kitty .fs-kitty__bubble {
  position: absolute !important;
  right: 0 !important;
  top: auto !important;
  bottom: calc(100% + 8px) !important;
  width: auto !important;
  max-width: min(260px, calc(100vw - 32px)) !important;
  box-sizing: border-box !important;
  background: #fff;
  color: #0f172a;
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  padding: 7px 10px;
  font-size: 12px;
  line-height: 1.4;
  white-space: normal !important;
  overflow-wrap: anywhere;
  text-align: left;
  box-shadow: 0 8px 22px rgba(15, 23, 42, 0.12);
  opacity: 0;
  pointer-events: none;
  z-index: 5;
}
#fs-terminal-kitty .fs-kitty__shell:hover .fs-kitty__bubble[data-mode="hint"],
#fs-terminal-kitty .fs-kitty__bubble.is-show {
  opacity: 1;
}
#fs-terminal-kitty .fs-kitty__zzz,
#fs-terminal-kitty .fs-kitty__typing-dots,
#fs-terminal-kitty .fs-kitty__scan {
  position: absolute !important;
  pointer-events: none;
}
#fs-terminal-kitty .fs-kitty__zzz { display: none; }
#fs-terminal-kitty .fs-kitty__typing-dots { display: none; }
@keyframes fsKittyBob {
  0%,100% { transform: translateY(0) rotate(0deg); }
  35% { transform: translateY(-3px) rotate(-1.2deg); }
  70% { transform: translateY(-1px) rotate(1deg); }
}
@keyframes fsKittyFidgetTilt {
  0%, 100% { transform: rotate(0deg) translateY(0); }
  25% { transform: rotate(-10deg) translateY(-2px); }
  55% { transform: rotate(8deg) translateY(-1px); }
  75% { transform: rotate(-4deg) translateY(0); }
}
@keyframes fsKittyFidgetBounce {
  0%, 100% { transform: translateY(0) scale(1); }
  35% { transform: translateY(-12px) scale(1.05); }
  55% { transform: translateY(2px) scale(0.97); }
  70% { transform: translateY(-4px) scale(1.02); }
}
@keyframes fsKittyFidgetNod {
  0%, 100% { transform: translateY(0); }
  20% { transform: translateY(5px); }
  40% { transform: translateY(-3px); }
  60% { transform: translateY(4px); }
  80% { transform: translateY(-1px); }
}
@keyframes fsKittyFidgetSway {
  0%, 100% { transform: rotate(0deg) translateX(0); }
  20% { transform: rotate(-7deg) translateX(-3px); }
  50% { transform: rotate(7deg) translateX(3px); }
  80% { transform: rotate(-3deg) translateX(-1px); }
}
@keyframes fsKittyFidgetPeek {
  0%, 100% { transform: translateX(0) scale(1); }
  30% { transform: translateX(-6px) scale(1.04) rotate(-3deg); }
  60% { transform: translateX(5px) scale(1.04) rotate(3deg); }
}
@keyframes fsKittyFidgetSparkle {
  0% { transform: scale(1) rotate(0deg); }
  30% { transform: scale(1.1) rotate(-4deg); }
  55% { transform: scale(1.06) rotate(4deg); }
  100% { transform: scale(1) rotate(0deg); }
}
@keyframes fsKittyFidgetStretch {
  0%, 100% { transform: scaleY(1) scaleX(1) translateY(0); }
  35% { transform: scaleY(1.08) scaleX(0.94) translateY(-4px); }
  55% { transform: scaleY(0.94) scaleX(1.05) translateY(2px); }
}
@keyframes fsKittyHeartPop {
  0% { opacity: 0; transform: translateY(6px) scale(0.4); }
  35% { opacity: 1; transform: translateY(-2px) scale(1.15); }
  100% { opacity: 0; transform: translateY(-18px) scale(0.85); }
}
@media (prefers-reduced-motion: reduce) {
  #fs-terminal-kitty .fs-kitty__crt,
  #fs-terminal-kitty .fs-kitty__heart {
    animation: none !important;
  }
}
"""

_SPRITE_DIR = Path(__file__).resolve().parents[1] / "static" / "desk_pet"

# Official FinSight advisor art used by the floating pet (mood → file stem).
_PET_ART_FILES = {
    "idle": "finsight_idle",
    "blink": "finsight_idle",
    "sleeping": "finsight_idle",
    "thinking": "finsight_thinking",
    "typing": "finsight_thinking",
    "loading": "finsight_thinking",
    "curious": "finsight_thinking",
    "happy": "finsight_happy",
    "excited": "finsight_happy",
    "waving": "finsight_happy",
    "surprised": "finsight_confused",
    "confused": "finsight_confused",
}


def _sprite_cache_version() -> int:
    """基于素材目录最近修改时间生成缓存版本号：换图后浏览器会自动拉新图，无需手动改版本号。"""
    try:
        return int(max((p.stat().st_mtime for p in _SPRITE_DIR.glob("*.png")), default=0))
    except OSError:
        return 0


@st.cache_data(show_spinner=False)
def _sprite_data_uris(version: int) -> dict[str, str]:
    """Embed official PNGs so phones do not fall back to the pink SVG when API_BASE is unreachable.

    ``version`` is only a cache key (mtime); sprites are read from disk.
    """
    _ = version
    stems = sorted({stem for stem in _PET_ART_FILES.values()})
    out: dict[str, str] = {}
    for stem in stems:
        path = _SPRITE_DIR / f"{stem}.png"
        if not path.is_file():
            continue
        payload = base64.b64encode(path.read_bytes()).decode("ascii")
        out[stem] = f"data:image/png;base64,{payload}"
    return out

_QUICK_COMMANDS = [
    ("今日推荐", "Today's picks", "今天推荐哪几只股票？"),
    ("我的风险", "My risk", "我的组合现在风险怎样？"),
    ("解释术语", "Explain term", "RankIC 是什么？说人话。"),
    ("查新闻", "News", "600519 最近有什么新闻？"),
]


def _ensure_state() -> None:
    st.session_state.setdefault("_fs_pet_open", False)
    st.session_state.setdefault("_fs_pet_mood", "idle")
    st.session_state.setdefault("_fs_pet_chat", [])
    st.session_state.setdefault("chat_history", [])
    st.session_state.setdefault("_fs_pet_dialog_session", False)


def _history_for_api(messages: list) -> list[dict]:
    out = []
    for item in messages:
        msg = normalize_message(item)
        out.append({"role": msg["role"], "content": msg["content"]})
    return out[-8:]


def push_pet_mood(mood: str, slot=None) -> None:
    """更新桌宠情绪；若给了占位容器，立即重绘悬浮组件（用于流式过程中的中间态）。"""
    st.session_state._fs_pet_mood = mood
    if slot is not None:
        with slot:
            _inject_kitty_widget(mood)


def _ask_agent(prompt: str) -> dict:
    """流式调用后端（SSE）；边收边切换桌宠表情，返回结构化助手消息 dict。"""
    history = _history_for_api(st.session_state.get("_fs_pet_chat") or [])
    if history and history[-1]["role"] == "user" and history[-1]["content"] == prompt:
        history = history[:-1]
    profile = st.session_state.get("_fs_llm_profile") or "chat"
    # 弹窗内不要注入桌宠 iframe（会撑破竖框）；只更新 session 情绪
    push_pet_mood("thinking")
    panel = ThinkingPanel(compact=True)

    answer = ""
    cards: list = []
    tools: list = []
    engine = "rules"
    llm_profile_used = None
    llm_model_used = None
    mood_final = "happy"
    try:
        for event in stream_chat_events(
            prompt, history=history, page_context=None, llm_profile=profile
        ):
            etype = event.get("event")
            if etype == "thinking":
                push_pet_mood("thinking")
                panel.on_thinking(event.get("message"))
            elif etype == "tool_start":
                push_pet_mood("thinking")
                panel.on_tool_start(event.get("tool"))
            elif etype == "tool_done":
                panel.on_tool_done(event.get("tool"), event.get("status"))
            elif etype == "token":
                push_pet_mood("typing")
                panel.on_typing()
                answer += event.get("delta") or ""
            elif etype == "done":
                answer = event.get("answer") or answer
                cards = event.get("cards") or []
                tools = event.get("tools_used") or []
                engine = event.get("engine") or "rules"
                llm_profile_used = event.get("llm_profile")
                llm_model_used = event.get("llm_model")
                mood_final = event.get("mood") or "happy"
            elif etype == "error":
                raise RuntimeError(event.get("error") or "unknown stream error")

        panel.on_done(engine=engine, model=llm_model_used or profile)
        push_pet_mood(mood_final)
        return {
            "role": "assistant",
            "content": answer or tr("没有查到。", "No data."),
            "cards": cards,
            "tools_used": tools,
            "engine": engine,
            "llm_profile": llm_profile_used,
            "llm_model": llm_model_used,
        }
    except Exception as exc:
        err = tr(f"后端异常：{exc}", f"Backend error: {exc}")
        panel.on_error(err)
        push_pet_mood("confused")
        return {
            "role": "assistant",
            "content": err,
            "cards": [],
            "tools_used": [],
            "engine": "error",
        }


def _dialog_rerun() -> None:
    """弹窗内重跑：只刷 dialog fragment，避免整页 rerun 关掉弹窗。"""
    _keep_dialog_open()
    st.rerun(scope="fragment")


# 在 parent 页面执行的拖拽/点击运行时（不能放在 components.html 的 iframe 里：
# Streamlit 每次 rerun 会销毁 iframe，iframe realm 里的监听会失效）。
_PET_PARENT_RUNTIME_JS = r"""
(function () {
  if (window.__fsPetCtlFactory) return;
  window.__fsPetCtlFactory = function (POS_KEY, W, H, MARGIN, SNAP) {
    const doc = document;
    const win = window;
    const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
    const isTriggerLabel = (text) => {
      const t = (text || "").trim();
      return (
        t.includes("打开智能投资助手") ||
        t.includes("打开Anya") ||
        t.includes("打开终端") ||
        t.includes("Open Your Stock Advisor") ||
        t.includes("Open Ning")
      );
    };
    const findTriggerBtn = () => {
      const tagged = doc.querySelector('button[data-fs-pet-trigger="1"]');
      if (tagged && doc.body.contains(tagged) && isTriggerLabel(tagged.innerText || "")) {
        return tagged;
      }
      const candidates = Array.from(doc.querySelectorAll("button")).filter((b) =>
        isTriggerLabel(b.innerText || "")
      );
      return (
        candidates.find((b) => {
          const r = b.getBoundingClientRect();
          return r.width > 0 && r.height > 0;
        }) ||
        candidates[0] ||
        null
      );
    };
    const syncTrigger = (left, top) => {
      const btn = findTriggerBtn();
      if (!btn) return;
      doc.querySelectorAll('button[data-fs-pet-trigger="1"]').forEach((b) => {
        if (b !== btn) b.removeAttribute("data-fs-pet-trigger");
      });
      btn.setAttribute("data-fs-pet-trigger", "1");
      Object.assign(btn.style, {
        position: "fixed",
        left: left + "px",
        top: top + "px",
        right: "auto",
        bottom: "auto",
        width: W + "px",
        height: H + "px",
        zIndex: "1",
        opacity: "0.01",
        pointerEvents: "none",
      });
    };
    const savePos = (left, top) => {
      try { win.localStorage.setItem(POS_KEY, JSON.stringify({ left, top })); } catch (e) {}
    };
    const snapEdge = (left, top, width, height) => {
      const maxL = win.innerWidth - width - MARGIN;
      const maxT = win.innerHeight - height - MARGIN;
      let L = clamp(left, MARGIN, maxL);
      let T = clamp(top, MARGIN, maxT);
      if (L - MARGIN < SNAP) L = MARGIN;
      if (maxL - L < SNAP) L = maxL;
      if (T - MARGIN < SNAP) T = MARGIN;
      if (maxT - T < SNAP) T = maxT;
      return { left: L, top: T };
    };
    const applyPos = (node, left, top, width, height) => {
      const s = snapEdge(left, top, width, height);
      node.style.left = s.left + "px";
      node.style.top = s.top + "px";
      node.style.right = "auto";
      node.style.bottom = "auto";
      savePos(s.left, s.top);
      syncTrigger(s.left, s.top);
      return s;
    };
    const openChat = () => {
      const btn = findTriggerBtn();
      if (!btn) return;
      const prev = btn.style.pointerEvents;
      btn.style.pointerEvents = "auto";
      try { btn.click(); } catch (err) {}
      btn.style.pointerEvents = prev || "none";
    };
    const ctl = {
      ver: 10,
      el: null,
      dragging: false,
      moved: false,
      sx: 0, sy: 0, ox: 0, oy: 0,
      activePtr: null,
    };
    ctl.isDragging = () => !!ctl.dragging;
    ctl.syncTrigger = syncTrigger;
    ctl.applyPos = applyPos;
    ctl.onPointerDown = (e) => {
      const node = ctl.el;
      if (!node || !doc.body.contains(node)) return;
      if (e.button != null && e.button !== 0) return;
      ctl.dragging = true;
      ctl.moved = false;
      ctl.activePtr = e.pointerId;
      ctl.sx = e.clientX;
      ctl.sy = e.clientY;
      const rect = node.getBoundingClientRect();
      ctl.ox = rect.left;
      ctl.oy = rect.top;
      node.classList.add("fs-kitty--dragging");
      node.style.cursor = "grabbing";
      node.style.transition = "none";
      try { node.setPointerCapture(e.pointerId); } catch (err) {}
      e.preventDefault();
      e.stopPropagation();
    };
    ctl.onPointerMove = (e) => {
      const node = ctl.el;
      if (!ctl.dragging || !node) return;
      if (ctl.activePtr != null && e.pointerId !== ctl.activePtr) return;
      const dx = e.clientX - ctl.sx, dy = e.clientY - ctl.sy;
      if (Math.abs(dx) + Math.abs(dy) > 4) ctl.moved = true;
      node.style.left = clamp(ctl.ox + dx, MARGIN, win.innerWidth - W - MARGIN) + "px";
      node.style.top = clamp(ctl.oy + dy, MARGIN, win.innerHeight - H - MARGIN) + "px";
      node.style.right = "auto";
      node.style.bottom = "auto";
      e.preventDefault();
    };
    ctl.onPointerUp = (e) => {
      const node = ctl.el;
      if (!ctl.dragging) return;
      if (ctl.activePtr != null && e.pointerId !== ctl.activePtr) return;
      ctl.dragging = false;
      ctl.activePtr = null;
      if (node) {
        node.classList.remove("fs-kitty--dragging");
        node.style.cursor = "grab";
        try { node.releasePointerCapture(e.pointerId); } catch (err) {}
        const rect = node.getBoundingClientRect();
        applyPos(node, rect.left, rect.top, W, H);
      }
      if (!ctl.moved) openChat();
    };
    ctl.onDragStart = (e) => e.preventDefault();
    doc.addEventListener("pointermove", ctl.onPointerMove, { passive: false });
    doc.addEventListener("pointerup", ctl.onPointerUp);
    doc.addEventListener("pointercancel", ctl.onPointerUp);
    ctl.destroy = () => {
      doc.removeEventListener("pointermove", ctl.onPointerMove);
      doc.removeEventListener("pointerup", ctl.onPointerUp);
      doc.removeEventListener("pointercancel", ctl.onPointerUp);
      if (ctl.el) {
        ctl.el.removeEventListener("pointerdown", ctl.onPointerDown);
        ctl.el.removeEventListener("dragstart", ctl.onDragStart);
      }
      if (win.__fsPetCtl === ctl) delete win.__fsPetCtl;
    };
    return ctl;
  };
})();
"""


def _inject_kitty_widget(mood: str, one_shot: dict | None = None) -> None:
    """

    one_shot: 可选 {"mood": "surprised", "message": "...", "ms": 3600}，
    用于一次性提醒（不改变桌宠的「真实」表情，展示后自动恢复）。
    """
    label = tr("智能投资助手", "Your Stock Advisor")
    hint = tr("拖我换位 · 点我提问", "Drag me · tap to ask")
    tips = [
        tr("按住我可以拖到任意位置", "Hold and drag me anywhere"),
        tr("要看今日 Alpha 吗？", "Check today's Alpha?"),
        tr("问问组合风险？", "Ask about portfolio risk?"),
        tr("术语不懂可以问我", "Ask me about terms"),
        tr("查查股票新闻？", "Look up stock news?"),
    ]
    greet = tr("智能投资助手上线啦，找我聊聊吧！", "Your Stock Advisor is online — say hi!")
    asset_base = f"{API_BASE.rstrip('/')}/static/desk_pet"
    sprite_version = _sprite_cache_version()
    sprite_data = _sprite_data_uris(sprite_version)
    components.html(
        """
        <script>
        (function () {
          const doc = window.parent.document;
          const win = window.parent;
          const ID = "fs-terminal-kitty";
          const POS_KEY = "fs_kitty_pos_v2";
          const GREETED_KEY = "fs_kitty_greeted_v1";
          const SNAP = 16;
          const MARGIN = 8;
          // 相对上一版 84×66 再放大约 1.3 倍
          // 圆形粉框直径约 96px；外层略留边方便拖拽命中
          const W = 132;
          const H = 132;
          const IDLE_SLEEP_MS = 90000;

          const label = """ + json.dumps(label) + """;
          const hint = """ + json.dumps(hint) + """;
          const mood = """ + json.dumps(mood) + """;
          const tips = """ + json.dumps(tips) + """;
          const greet = """ + json.dumps(greet) + """;
          const oneShot = """ + json.dumps(one_shot) + """;
          const kittySvg = """ + json.dumps(KITTY_SVG) + """;
          const assetBase = """ + json.dumps(asset_base) + """;
          const spriteVersion = """ + json.dumps(sprite_version) + """;
          const spriteData = """ + json.dumps(sprite_data) + """;
          const kittyCss = """ + json.dumps(KITTY_SVG_CSS) + """;
          const parentCss = """ + json.dumps(_KITTY_PARENT_CSS) + """;
          const SPRITE_PX = 124;

          function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
          function ensureParentStyles() {
            // 桌宠挂在 parent.document，components.html 的 <style> 只在 iframe 里生效——必须手动注入父页
            const STYLE_ID = "fs-kitty-parent-style";
            let styleEl = doc.getElementById(STYLE_ID);
            if (!styleEl) {
              styleEl = doc.createElement("style");
              styleEl.id = STYLE_ID;
              doc.head.appendChild(styleEl);
            }
            styleEl.textContent = kittyCss + "\\n" + parentCss;
          }
          ensureParentStyles();
          function dialogOpen() {
            return !!(
              doc.querySelector('[data-testid="stDialog"]') ||
              doc.querySelector('[role="dialog"]') ||
              doc.querySelector('div[aria-modal="true"]')
            );
          }
          function loadPos() {
            try {
              const raw = win.localStorage.getItem(POS_KEY);
              if (!raw) return null;
              const p = JSON.parse(raw);
              if (typeof p.left === "number" && typeof p.top === "number") return p;
            } catch (e) {}
            return null;
          }
          function savePos(left, top) {
            try { win.localStorage.setItem(POS_KEY, JSON.stringify({ left, top })); } catch (e) {}
          }
          function snapEdge(left, top, width, height) {
            const maxL = win.innerWidth - width - MARGIN;
            const maxT = win.innerHeight - height - MARGIN;
            let L = clamp(left, MARGIN, maxL);
            let T = clamp(top, MARGIN, maxT);
            if (L - MARGIN < SNAP) L = MARGIN;
            if (maxL - L < SNAP) L = maxL;
            if (T - MARGIN < SNAP) T = MARGIN;
            if (maxT - T < SNAP) T = maxT;
            return { left: L, top: T };
          }
          function isTriggerLabel(text) {
            const t = (text || "").trim();
            return (
              t.includes("打开智能投资助手") ||
              t.includes("打开Anya") ||
              t.includes("打开终端") ||
              t.includes("Open Your Stock Advisor") ||
              t.includes("Open Ning")
            );
          }
          function findTriggerBtn() {
            const tagged = doc.querySelector('button[data-fs-pet-trigger="1"]');
            if (tagged && doc.body.contains(tagged) && isTriggerLabel(tagged.innerText || "")) {
              return tagged;
            }
            const candidates = Array.from(doc.querySelectorAll("button")).filter((b) =>
              isTriggerLabel(b.innerText || "")
            );
            // 优先可点击的非零尺寸按钮（Streamlit 重跑时可能残留 0×0 旧节点）
            return (
              candidates.find((b) => {
                const r = b.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
              }) ||
              candidates[0] ||
              null
            );
          }
          function syncTrigger(left, top) {
            const btn = findTriggerBtn();
            if (!btn) return;
            doc.querySelectorAll('button[data-fs-pet-trigger="1"]').forEach((b) => {
              if (b !== btn) b.removeAttribute("data-fs-pet-trigger");
            });
            btn.setAttribute("data-fs-pet-trigger", "1");
            Object.assign(btn.style, {
              position: "fixed",
              left: left + "px",
              top: top + "px",
              right: "auto",
              bottom: "auto",
              width: W + "px",
              height: H + "px",
              zIndex: "1",
              opacity: "0.01",
              pointerEvents: "none",
            });
          }
          function applyPos(node, left, top, width, height) {
            const s = snapEdge(left, top, width, height);
            node.style.left = s.left + "px";
            node.style.top = s.top + "px";
            node.style.right = "auto";
            node.style.bottom = "auto";
            savePos(s.left, s.top);
            syncTrigger(s.left, s.top);
            return s;
          }
          function openChat() {
            const btn = findTriggerBtn();
            if (!btn) return;
            // 程序化 click 不依赖 pointer-events；仍短暂打开，避免个别浏览器拦截
            const prev = btn.style.pointerEvents;
            btn.style.pointerEvents = "auto";
            try { btn.click(); } catch (err) {}
            btn.style.pointerEvents = prev || "none";
          }
          function ensurePetController() {
            // 把拖拽运行时注入 parent：iframe 销毁后监听仍然有效
            if (win.__fsPetCtl && win.__fsPetCtl.ver === 10) return win.__fsPetCtl;
            if (win.__fsPetCtl && typeof win.__fsPetCtl.destroy === "function") {
              try { win.__fsPetCtl.destroy(); } catch (err) {}
            }
            if (!win.__fsPetCtlFactory) {
              const RUNTIME_ID = "fs-kitty-parent-runtime";
              let runtime = doc.getElementById(RUNTIME_ID);
              if (!runtime) {
                runtime = doc.createElement("script");
                runtime.id = RUNTIME_ID;
                runtime.textContent = """ + json.dumps(_PET_PARENT_RUNTIME_JS) + """;
                doc.head.appendChild(runtime);
              }
            }
            if (typeof win.__fsPetCtlFactory !== "function") {
              throw new Error("fs pet parent runtime missing");
            }
            const ctl = win.__fsPetCtlFactory(POS_KEY, W, H, MARGIN, SNAP);
            win.__fsPetCtl = ctl;
            return ctl;
          }
          function bindPetInteractions(el) {
            const ctl = ensurePetController();
            if (ctl.el && ctl.el !== el) {
              ctl.el.removeEventListener("pointerdown", ctl.onPointerDown);
              ctl.el.removeEventListener("dragstart", ctl.onDragStart);
              ctl.el._fsIsDragging = null;
              ctl.el._fsUnbindDrag = null;
            }
            ctl.el = el;
            el.removeEventListener("pointerdown", ctl.onPointerDown);
            el.removeEventListener("dragstart", ctl.onDragStart);
            el.addEventListener("pointerdown", ctl.onPointerDown);
            el.addEventListener("dragstart", ctl.onDragStart);
            el._fsIsDragging = ctl.isDragging;
            el._fsUnbindDrag = () => {
              el.removeEventListener("pointerdown", ctl.onPointerDown);
              el.removeEventListener("dragstart", ctl.onDragStart);
              if (ctl.el === el) ctl.el = null;
            };
          }
          const PET_ART = """ + json.dumps(_PET_ART_FILES) + """;
          function artStem(name) {
            return PET_ART[name] || PET_ART.idle;
          }
          function resolveAssetBase() {
            // Phone/LAN: page host is 192.168.x.x but API_BASE may still be 127.0.0.1.
            try {
              const u = new URL(assetBase, win.location.href);
              const pageHost = win.location.hostname;
              const localApi = u.hostname === "127.0.0.1" || u.hostname === "localhost";
              const localPage = pageHost === "127.0.0.1" || pageHost === "localhost";
              if (localApi && !localPage) {
                return win.location.protocol + "//" + pageHost + ":" + (u.port || "8000") + "/static/desk_pet";
              }
            } catch (err) {}
            return assetBase;
          }
          const resolvedAssetBase = resolveAssetBase();
          function spriteUrl(name) {
            const stem = artStem(name);
            if (spriteData && spriteData[stem]) return spriteData[stem];
            return resolvedAssetBase + "/" + stem + ".png?v=" + spriteVersion;
          }
          function probeSprite(name) {
            const stem = artStem(name);
            if (spriteData && spriteData[stem]) return Promise.resolve(true);
            return new Promise((resolve) => {
              const img = new Image();
              img.onload = () => resolve(true);
              img.onerror = () => resolve(false);
              img.src = spriteUrl(name);
            });
          }
          function stopLoadingAnim(el) {
            if (el._fsLoadingTimer) {
              win.clearInterval(el._fsLoadingTimer);
              el._fsLoadingTimer = null;
            }
          }
          async function startLoadingAnim(el, img) {
            stopLoadingAnim(el);
            const ok = await probeSprite("loading");
            if (!ok) return false;
            img.src = spriteUrl("loading");
            return true;
          }
          async function applyArt(shell, currentMood) {
            if (!shell) return;
            const hasIdle = await probeSprite("idle");
            const avatar = shell.querySelector(".fs-kitty__avatar");
            if (!avatar) return;
            if (!hasIdle) {
              shell.setAttribute("data-art", "svg");
              if (!avatar.querySelector(".fs-kitty__svg")) avatar.innerHTML = kittySvg;
              const svg = avatar.querySelector(".fs-kitty__svg");
              if (svg) {
                svg.setAttribute("width", String(SPRITE_PX));
                svg.setAttribute("height", String(SPRITE_PX));
                svg.style.width = SPRITE_PX + "px";
                svg.style.height = SPRITE_PX + "px";
              }
              stopLoadingAnim(el);
              return;
            }
            shell.setAttribute("data-art", "sprite");
            let img = avatar.querySelector(".fs-kitty__sprite");
            if (!img) {
              avatar.innerHTML = '<img class="fs-kitty__sprite" alt="" draggable="false" />';
              img = avatar.querySelector(".fs-kitty__sprite");
            }
            img.draggable = false;
            img.style.width = SPRITE_PX + "px";
            img.style.height = SPRITE_PX + "px";
            img.style.maxWidth = SPRITE_PX + "px";
            img.style.maxHeight = SPRITE_PX + "px";
            img.style.objectFit = "contain";
            img.style.display = "block";
            const blink = shell.getAttribute("data-blink") === "1";
            let key = blink ? "blink" : (currentMood || "idle");
            if (key === "loading") {
              const started = await startLoadingAnim(el, img);
              if (started) return;
              key = "idle";
            } else {
              stopLoadingAnim(el);
            }
            const ok = await probeSprite(key);
            if (!ok) key = "idle";
            img.src = spriteUrl(key);
          }
          function showOneShot(shell, oneMood, message, ms) {
            if (!shell || !oneMood) return;
            shell.setAttribute("data-mood", oneMood);
            applyArt(shell, oneMood);
            const bubble = el.querySelector(".fs-kitty__bubble");
            if (bubble && message) {
              bubble.textContent = message;
              bubble.setAttribute("data-mode", "tip");
              bubble.classList.add("is-show");
            }
            win.setTimeout(() => {
              const base = shell.getAttribute("data-base-mood") || "idle";
              shell.setAttribute("data-mood", base);
              applyArt(shell, base);
              if (bubble) {
                bubble.classList.remove("is-show");
                bubble.setAttribute("data-mode", "hint");
                bubble.textContent = hint;
              }
            }, ms || 3200);
          }

          let el = doc.getElementById(ID);
          // 旧版脚本可能还挂着「自动缩角」定时器；尺寸大改版时直接重建，避免缩到角落/消失
          if (el && (el.dataset.fsPetVer !== "11" || el._fsCompactTimer)) {
            try {
              if (typeof el._fsUnbindDrag === "function") el._fsUnbindDrag();
              if (el._fsBlinkTimer) {
                win.clearTimeout(el._fsBlinkTimer);
                win.clearInterval(el._fsBlinkTimer);
              }
              if (el._fsFidgetTimer) {
                win.clearTimeout(el._fsFidgetTimer);
                win.clearInterval(el._fsFidgetTimer);
              }
              if (el._fsTipTimer) win.clearInterval(el._fsTipTimer);
              if (el._fsCompactTimer) win.clearInterval(el._fsCompactTimer);
              if (el._fsIdleTimer) win.clearInterval(el._fsIdleTimer);
              if (el._fsLoadingTimer) win.clearInterval(el._fsLoadingTimer);
            } catch (e) {}
            el.remove();
            el = null;
          }
          if (!el) {
            el = doc.createElement("div");
            el.id = ID;
            el.dataset.fsPetVer = "11";
            el.innerHTML = `
              <div class="fs-kitty__shell" title="${hint}" data-art="svg">
                <div class="fs-kitty__crt">
                  <div class="fs-kitty__scan"></div>
                  <div class="fs-kitty__avatar">${kittySvg}</div>
                  <div class="fs-kitty__zzz">Zzz</div>
                  <div class="fs-kitty__typing-dots"><span></span><span></span><span></span></div>
                  <div class="fs-kitty__heart" aria-hidden="true">♥</div>
                  <div class="fs-kitty__tag"></div>
                </div>
                <div class="fs-kitty__bubble" data-mode="hint">${hint}</div>
              </div>
            `;
            Object.assign(el.style, {
              position: "fixed",
              zIndex: "1000001",
              width: W + "px",
              height: H + "px",
              cursor: "grab",
              userSelect: "none",
              webkitUserSelect: "none",
              touchAction: "none",
              pointerEvents: "auto",
              fontFamily: "ui-rounded, ui-sans-serif, system-ui, sans-serif",
              transition: "none",
            });
            doc.body.appendChild(el);

            // 眨眼更勤：约 1.6–2.4s 一次（比原先 4.2s 更有生气）
            const scheduleBlink = () => {
              const delay = 1600 + Math.floor(Math.random() * 800);
              el._fsBlinkTimer = win.setTimeout(() => {
                if (!((el._fsIsDragging && el._fsIsDragging()) || dialogOpen())) {
                  const shell = el.querySelector(".fs-kitty__shell");
                  // 小动作进行中不抢眨眼
                  if (
                    shell &&
                    shell.getAttribute("data-mood") === "idle" &&
                    !shell.getAttribute("data-fidget")
                  ) {
                    shell.setAttribute("data-blink", "1");
                    applyArt(shell, "idle");
                    win.setTimeout(() => {
                      if (shell.getAttribute("data-mood") === "idle") {
                        shell.removeAttribute("data-blink");
                        applyArt(shell, "idle");
                      }
                    }, 140);
                  }
                }
                scheduleBlink();
              }, delay);
            };
            scheduleBlink();

            // 待机可爱小动作：歪头 / 蹦跳 / 点头 / 摇摆 / 偷看 / 开心跳 / 伸懒腰 / 连眨
            const FIDGETS = [
              { id: "tilt", ms: 900 },
              { id: "bounce", ms: 780 },
              { id: "nod", ms: 820 },
              { id: "sway", ms: 1050 },
              { id: "peek", ms: 980, face: "curious" },
              { id: "sparkle", ms: 920, face: "happy" },
              { id: "stretch", ms: 1000 },
              { id: "wink2", ms: 520 },
            ];
            const canFidget = (shell) => {
              if (!shell) return false;
              if ((el._fsIsDragging && el._fsIsDragging()) || dialogOpen()) return false;
              if (shell.getAttribute("data-base-mood") !== "idle") return false;
              if (shell.getAttribute("data-mood") === "sleeping") return false;
              if (shell.getAttribute("data-fidget")) return false;
              return true;
            };
            const playFidget = (shell) => {
              if (!canFidget(shell)) return;
              const act = FIDGETS[Math.floor(Math.random() * FIDGETS.length)];
              if (act.id === "wink2") {
                const blinkOnce = (done) => {
                  shell.setAttribute("data-blink", "1");
                  applyArt(shell, "idle");
                  win.setTimeout(() => {
                    shell.removeAttribute("data-blink");
                    applyArt(shell, "idle");
                    if (done) done();
                  }, 120);
                };
                blinkOnce(() => win.setTimeout(() => blinkOnce(null), 160));
                return;
              }
              shell.setAttribute("data-fidget", act.id);
              if (act.face) {
                shell.setAttribute("data-mood", act.face);
                applyArt(shell, act.face);
              }
              win.setTimeout(() => {
                shell.removeAttribute("data-fidget");
                const base = shell.getAttribute("data-base-mood") || "idle";
                if (base === "idle" && shell.getAttribute("data-mood") !== "sleeping") {
                  shell.setAttribute("data-mood", "idle");
                  applyArt(shell, "idle");
                }
              }, act.ms);
            };
            const scheduleFidget = () => {
              const delay = 3800 + Math.floor(Math.random() * 4200);
              el._fsFidgetTimer = win.setTimeout(() => {
                const shell = el.querySelector(".fs-kitty__shell");
                playFidget(shell);
                scheduleFidget();
              }, delay);
            };
            scheduleFidget();

            let tipIdx = 0;
            el._fsTipTimer = win.setInterval(() => {
              if ((el._fsIsDragging && el._fsIsDragging()) || dialogOpen()) return;
              const shell = el.querySelector(".fs-kitty__shell");
              const bubble = el.querySelector(".fs-kitty__bubble");
              if (!shell || !bubble) return;
              if (shell.getAttribute("data-mood") !== "idle") return;
              tipIdx = (tipIdx + 1) % tips.length;
              bubble.textContent = tips[tipIdx];
              bubble.setAttribute("data-mode", "tip");
              bubble.classList.add("is-show");
              win.setTimeout(() => {
                bubble.classList.remove("is-show");
                bubble.setAttribute("data-mode", "hint");
                bubble.textContent = hint;
              }, 3800);
            }, 28000);

            win.addEventListener("resize", () => {
              if (el._fsIsDragging && el._fsIsDragging()) return;
              const rect = el.getBoundingClientRect();
              applyPos(el, rect.left, rect.top, rect.width, rect.height);
            });

            // 长时间无操作 → 睡觉（纯前端视觉态，不影响真实 mood）
            let lastActive = Date.now();
            const markActive = () => { lastActive = Date.now(); };
            doc.addEventListener("mousemove", markActive, {passive: true});
            doc.addEventListener("mousedown", markActive, {passive: true});
            doc.addEventListener("keydown", markActive, {passive: true});
            doc.addEventListener("touchstart", markActive, {passive: true});
            doc.addEventListener("scroll", markActive, {passive: true});
            el._fsIdleTimer = win.setInterval(() => {
              const shell = el.querySelector(".fs-kitty__shell");
              if (!shell || (el._fsIsDragging && el._fsIsDragging()) || dialogOpen()) {
                lastActive = Date.now();
                return;
              }
              const base = shell.getAttribute("data-base-mood") || "idle";
              const idleFor = Date.now() - lastActive;
              const nowSleeping = shell.getAttribute("data-mood") === "sleeping";
              if (base === "idle" && idleFor > IDLE_SLEEP_MS) {
                if (!nowSleeping) { shell.setAttribute("data-mood", "sleeping"); applyArt(shell, "sleeping"); }
              } else if (nowSleeping) {
                shell.setAttribute("data-mood", base);
                applyArt(shell, base);
              }
            }, 3000);

            const saved = loadPos();
            if (saved) applyPos(el, saved.left, saved.top, W, H);
            else applyPos(el, win.innerWidth - W - 16, win.innerHeight - H - 16, W, H);

            // 首次挂载：挥手打招呼（每个浏览器会话只播一次）
            try {
              if (!win.sessionStorage.getItem(GREETED_KEY)) {
                win.sessionStorage.setItem(GREETED_KEY, "1");
                win.setTimeout(() => {
                  const shell = el.querySelector(".fs-kitty__shell");
                  if (shell && !dialogOpen()) showOneShot(shell, "waving", greet, 2600);
                }, 600);
              }
            } catch (e) {}
          }

          // 每次 iframe 脚本重跑都重绑：旧 iframe 销毁后监听会失效
          bindPetInteractions(el);

          const tagEl = el.querySelector(".fs-kitty__tag");
          const shell = el.querySelector(".fs-kitty__shell");
          const bubble = el.querySelector(".fs-kitty__bubble");
          if (tagEl) tagEl.textContent = label;
          if (shell) {
            shell.setAttribute("title", hint);
            shell.setAttribute("data-base-mood", mood);
            shell.setAttribute("data-mood", mood);
            shell.removeAttribute("data-blink");
            // 强制刷新默认 SVG（覆盖旧绿猫）
            const avatar = shell.querySelector(".fs-kitty__avatar");
            if (avatar && shell.getAttribute("data-art") !== "sprite") {
              avatar.innerHTML = kittySvg;
            }
            applyArt(shell, mood);
            if (oneShot && oneShot.mood) {
              showOneShot(shell, oneShot.mood, oneShot.message, oneShot.ms);
            }
          }
          if (bubble && bubble.getAttribute("data-mode") !== "tip") bubble.textContent = hint;
          // 每次脚本重跑时同步隐形点击热区到当前拖拽位置
          {
            const rect = el.getBoundingClientRect();
            syncTrigger(rect.left, rect.top);
          }

          if ((mood === "happy" || mood === "excited") && !dialogOpen()) {
            el.classList.add("fs-kitty--cheer");
            win.setTimeout(() => el.classList.remove("fs-kitty--cheer"), 1600);
          }
        })();
        </script>
        <style>
        """ + KITTY_SVG_CSS + """
          #fs-terminal-kitty.fs-kitty--cheer .fs-kitty__crt {
            animation: fsKittyCheer 0.7s ease !important;
          }
          .fs-kitty__shell {
            position: relative;
            filter: drop-shadow(0 4px 8px rgba(15, 23, 42, 0.14));
          }
          .fs-kitty__crt {
            position: relative;
            box-sizing: border-box;
            width: 96px;
            height: 96px;
            display: flex;
            align-items: center;
            justify-content: center;
            overflow: hidden;
            background: linear-gradient(165deg, #ffffff 0%, #f1f5f9 52%, #e2e8f0 100%);
            border: 1px solid #cbd5e1;
            border-radius: 50%;
            padding: 5px;
            box-shadow: inset 0 0 0 1px rgba(255,255,255,.75);
            animation: fsKittyBob 2.4s ease-in-out infinite;
            transform-origin: 50% 70%;
          }
          .fs-kitty__heart {
            position: absolute;
            z-index: 6;
            top: 8px;
            right: 10px;
            font-size: 14px;
            opacity: 0;
            pointer-events: none;
          }
          .fs-kitty__scan {
            pointer-events: none;
            position: absolute;
            inset: 0;
            z-index: 2;
            background: repeating-linear-gradient(
              to bottom,
              rgba(255,255,255,0.18) 0px,
              rgba(255,255,255,0.18) 1px,
              transparent 2px,
              transparent 5px
            );
            opacity: 0.2;
          }
          .fs-kitty__tag {
            display: none;
          }
          .fs-kitty__bubble {
            position: absolute;
            right: 0;
            top: auto;
            bottom: calc(100% + 8px);
            width: auto;
            box-sizing: border-box;
            background: #fff;
            color: #0f172a;
            border: 1px solid #e2e8f0;
            border-radius: 14px;
            padding: 7px 10px;
            font-size: 12px;
            line-height: 1.4;
            white-space: normal;
            opacity: 0;
            transform: translateY(4px);
            transition: .2s ease;
            pointer-events: none;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.1);
            max-width: min(260px, calc(100vw - 32px));
            overflow-wrap: anywhere;
          }
          .fs-kitty__shell:hover .fs-kitty__bubble[data-mode="hint"],
          .fs-kitty__bubble.is-show {
            opacity: 1;
            transform: translateY(0);
          }
          .fs-kitty__bubble[data-mode="tip"] {
            background: #0f172a;
            color: #f8fafc;
            border-color: #1e293b;
          }
          .fs-kitty__shell[data-mood="thinking"] .fs-kitty__crt,
          .fs-kitty__shell[data-mood="loading"] .fs-kitty__crt {
            animation: fsKittyFlicker 0.55s steps(2) infinite;
          }
          .fs-kitty__shell[data-mood="thinking"] .fs-kitty__scan,
          .fs-kitty__shell[data-mood="loading"] .fs-kitty__scan {
            opacity: 0.55;
            animation: fsKittyScan 0.9s linear infinite;
          }
          .fs-kitty__shell[data-mood="typing"] .fs-kitty__crt {
            animation: fsKittyFlicker 0.7s steps(2) infinite;
          }
          .fs-kitty__shell[data-mood="surprised"] .fs-kitty__crt {
            animation: fsKittySurprise 0.45s ease 1;
          }
          .fs-kitty__shell[data-mood="waving"] .fs-kitty__crt {
            animation: fsKittyWave 0.55s ease-in-out 3;
          }
          .fs-kitty__shell[data-mood="sleeping"] .fs-kitty__crt {
            animation: fsKittyBreathe 3.4s ease-in-out infinite;
            filter: brightness(0.93) saturate(0.85);
          }
          .fs-kitty__shell[data-mood="sleeping"] .fs-kitty__bubble[data-mode="hint"] {
            opacity: 0 !important;
          }
          .fs-kitty__zzz {
            display: none;
            position: absolute;
            z-index: 3;
            top: -6px;
            left: -2px;
            font-size: 8px;
            font-weight: 800;
            color: #94a3b8;
            letter-spacing: 0;
          }
          .fs-kitty__shell[data-mood="sleeping"] .fs-kitty__zzz {
            display: block;
            animation: fsKittyZzz 2.6s ease-in-out infinite;
          }
          .fs-kitty__typing-dots {
            display: none;
            position: absolute;
            z-index: 3;
            bottom: -2px;
            right: 8px;
            gap: 3px;
          }
          .fs-kitty__shell[data-mood="typing"] .fs-kitty__typing-dots {
            display: flex;
          }
          .fs-kitty__typing-dots span {
            width: 5px;
            height: 5px;
            border-radius: 50%;
            background: #2563eb;
            display: inline-block;
            animation: fsKittyDot 1s ease-in-out infinite;
          }
          .fs-kitty__typing-dots span:nth-child(2) { animation-delay: 0.15s; }
          .fs-kitty__typing-dots span:nth-child(3) { animation-delay: 0.3s; }
          @keyframes fsKittyDot {
            0%, 100% { opacity: 0.35; transform: translateY(0); }
            50% { opacity: 1; transform: translateY(-2px); }
          }
          @keyframes fsKittyBob {
            0%,100% { transform: translateY(0) rotate(0deg); }
            35% { transform: translateY(-3px) rotate(-1.2deg); }
            70% { transform: translateY(-1px) rotate(1deg); }
          }
          @keyframes fsKittyFlicker {
            0%,100% { filter: brightness(1); }
            50% { filter: brightness(1.12) saturate(1.08); }
          }
          @keyframes fsKittyScan {
            0% { transform: translateY(-8%); }
            100% { transform: translateY(8%); }
          }
          @keyframes fsKittyCheer {
            0% { transform: scale(1); }
            40% { transform: scale(1.08); }
            100% { transform: scale(1); }
          }
          @keyframes fsKittySurprise {
            0% { transform: translateY(0) scale(1); }
            30% { transform: translateY(-10px) scale(1.08); }
            60% { transform: translateY(2px) scale(0.97); }
            100% { transform: translateY(0) scale(1); }
          }
          @keyframes fsKittyWave {
            0%, 100% { transform: rotate(0deg); }
            25% { transform: rotate(-6deg); }
            75% { transform: rotate(6deg); }
          }
          @keyframes fsKittyBreathe {
            0%, 100% { transform: scale(1); opacity: 1; }
            50% { transform: scale(0.985); opacity: 0.9; }
          }
          @keyframes fsKittyZzz {
            0% { opacity: 0; transform: translateY(4px); }
            30% { opacity: 1; transform: translateY(-2px); }
            100% { opacity: 0; transform: translateY(-10px); }
          }
          @media (prefers-reduced-motion: reduce) {
            .fs-kitty__crt, .fs-kitty__scan, .fs-kitty__dots circle, .fs-kitty__typing-dots span, .fs-kitty__zzz {
              animation: none !important;
            }
          }
        </style>
        """,
        height=0,
        width=0,
    )
def _keep_dialog_open() -> None:
    st.session_state._fs_pet_open = True
    st.session_state._fs_pet_dialog_session = True


def _on_dialog_dismiss() -> None:
    st.session_state._fs_pet_dialog_session = False
    st.session_state._fs_pet_open = False
    # 下次打开时按当前档位重新同步控件，并回写完整对话页的档位展示
    st.session_state.pop("_fs_llm_profile_pet", None)
    st.session_state._fs_llm_profile_page = st.session_state.get("_fs_llm_profile", "chat")
    if st.session_state.get("_fs_pet_mood") in {"thinking", "typing", "happy", "excited"}:
        st.session_state._fs_pet_mood = "idle"


@st.dialog(
    tr("智能投资助手", "Your Stock Advisor"),
    width="small",
    on_dismiss=_on_dialog_dismiss,
)
def _chat_dialog() -> None:
    """桌宠旁的竖立问答框：窄而高，消息纵向堆叠，输入钉在底部。"""
    st.html('<div class="fs-pet-chat-root" aria-hidden="true"></div>')
    st.html(
        """
        <style>
        /* 竖立问答框：贴右下；对话框本身可滚动，避免回答被裁切后“对话框没了” */
        div[data-testid="stDialog"] {
          align-items: flex-end !important;
          justify-content: flex-end !important;
          padding: 12px 18px 96px 12px !important;
          background: rgba(15, 23, 42, 0.18) !important;
          overflow-y: auto !important;
        }
        div[data-testid="stDialog"] [role="dialog"],
        div[data-testid="stDialog"] > div:not([data-testid]) {
          width: min(392px, calc(100vw - 28px)) !important;
          max-width: 392px !important;
          height: auto !important;
          max-height: min(72vh, 680px) !important;
          display: flex !important;
          flex-direction: column !important;
          border-radius: 22px !important;
          border: 1px solid #e2e8f0 !important;
          background:
            linear-gradient(180deg, #f8fafc 0%, #ffffff 22%, #ffffff 100%) !important;
          box-shadow:
            0 18px 48px rgba(15, 23, 42, 0.14),
            0 4px 14px rgba(15, 23, 42, 0.06) !important;
          overflow-x: hidden !important;
          overflow-y: auto !important;
          overscroll-behavior: contain;
          -webkit-overflow-scrolling: touch;
          animation: fsPetChatIn 0.28s cubic-bezier(0.22, 1, 0.36, 1) both;
        }
        @keyframes fsPetChatIn {
          from { opacity: 0; transform: translateY(18px) scale(0.98); }
          to { opacity: 1; transform: translateY(0) scale(1); }
        }
        @media (prefers-reduced-motion: reduce) {
          div[data-testid="stDialog"] [role="dialog"],
          div[data-testid="stDialog"] > div:not([data-testid]) {
            animation: none !important;
          }
        }
        div[data-testid="stDialog"] [data-testid="stDialogHeader"] {
          position: sticky !important;
          top: 0 !important;
          z-index: 2 !important;
          border-bottom: 1px solid #e2e8f0 !important;
          background: linear-gradient(180deg, #f1f5f9 0%, #f8fafc 100%) !important;
          padding: 12px 14px !important;
        }
        div[data-testid="stDialog"] [data-testid="stMarkdownContainer"] p {
          margin-bottom: 0.35rem;
        }
        div[data-testid="stDialog"] [data-testid="stChatMessage"] {
          background: transparent !important;
          padding: 4px 0 !important;
          gap: 0.45rem !important;
        }
        div[data-testid="stDialog"] [data-testid="stChatMessageContent"] {
          max-width: 100% !important;
          min-width: 0 !important;
          overflow-wrap: anywhere;
          word-break: break-word;
        }
        div[data-testid="stDialog"] [data-testid="stMarkdownContainer"],
        div[data-testid="stDialog"] [data-testid="stMarkdownContainer"] * {
          overflow-wrap: anywhere;
          word-break: break-word;
          max-width: 100%;
        }
        div[data-testid="stDialog"] [data-testid="stMarkdownContainer"] pre,
        div[data-testid="stDialog"] [data-testid="stMarkdownContainer"] code {
          white-space: pre-wrap !important;
          word-break: break-word !important;
        }
        div[data-testid="stDialog"] .stButton > button {
          border-radius: 999px !important;
          border: 1px solid #cbd5e1 !important;
          background: #fff !important;
          color: #1e293b !important;
          font-size: 12.5px !important;
          font-weight: 560 !important;
          min-height: 34px !important;
          box-shadow: none !important;
        }
        div[data-testid="stDialog"] .stButton > button:hover {
          background: #eff6ff !important;
          border-color: #93c5fd !important;
          color: #1d4ed8 !important;
        }
        div[data-testid="stDialog"] [data-testid="stChatInput"] {
          border-color: #cbd5e1 !important;
          background: #fff !important;
        }
        div[data-testid="stDialog"] .fs-chat-think {
          margin: 2px 0 8px;
          padding: 10px 10px 9px;
          border-radius: 12px;
        }
        div[data-testid="stDialog"] .fs-chat-think__head {
          flex-wrap: wrap;
          align-items: flex-start;
          gap: 8px;
        }
        div[data-testid="stDialog"] .fs-chat-think__orb {
          width: 32px;
          height: 32px;
          flex: 0 0 32px;
        }
        div[data-testid="stDialog"] .fs-chat-think__glyph {
          width: 15px;
          height: 15px;
        }
        div[data-testid="stDialog"] .fs-chat-think__orb::before,
        div[data-testid="stDialog"] .fs-chat-think__orb::after {
          display: none;
        }
        div[data-testid="stDialog"] .fs-chat-think__copy {
          flex: 1 1 calc(100% - 50px);
          min-width: 0;
        }
        div[data-testid="stDialog"] .fs-chat-think__copy strong {
          font-size: 13px;
          line-height: 1.3;
        }
        div[data-testid="stDialog"] .fs-chat-think__copy small {
          font-size: 11px;
          line-height: 1.35;
        }
        div[data-testid="stDialog"] .fs-chat-think__live {
          margin-left: 0;
          order: 3;
          width: 100%;
          justify-content: flex-start;
          font-size: 10.5px;
          padding: 2px 7px;
        }
        div[data-testid="stDialog"] .fs-chat-think__steps {
          margin-top: 10px;
          gap: 6px;
        }
        div[data-testid="stDialog"] .fs-chat-think__step {
          grid-template-columns: 14px 1fr;
          gap: 8px;
          min-height: 24px;
          padding: 6px 8px;
          font-size: 11.5px;
          border-radius: 8px;
        }
        div[data-testid="stDialog"] .fs-chat-think__step em {
          display: none;
        }
        div[data-testid="stDialog"] .fs-chat-think__compose {
          margin-top: 8px;
          padding-top: 8px;
          gap: 6px;
        }
        div[data-testid="stDialog"] .fs-chat-tags {
          gap: 4px;
          margin: 0 0 8px;
        }
        div[data-testid="stDialog"] .fs-chat-tag {
          font-size: 10.5px;
          padding: 2px 6px;
        }
        div[data-testid="stDialog"] .fs-chat-cards {
          gap: 8px;
          margin: 8px 0 2px;
        }
        div[data-testid="stDialog"] .fs-chat-card {
          padding: 9px 10px;
          border-radius: 10px;
        }
        div[data-testid="stDialog"] .fs-chat-card h4 {
          font-size: 12.5px;
          margin: 3px 0 4px;
        }
        div[data-testid="stDialog"] .fs-chat-card p,
        div[data-testid="stDialog"] .fs-chat-card__plain {
          font-size: 12px !important;
        }
        div[data-testid="stDialog"] .fs-chat-card__meta {
          gap: 5px;
          font-size: 10.5px;
        }
        </style>
        """
    )

    st.session_state.setdefault("_fs_dialog_pending", None)
    st.session_state.setdefault("_fs_dialog_stream", None)
    pending = st.session_state.pop("_fs_dialog_pending", None)
    stream_payload = st.session_state.pop("_fs_dialog_stream", None)
    messages = st.session_state.get("_fs_pet_chat") or []
    # 提问中或已有对话：收起介绍，把竖框留给思考/回答
    compact_chrome = bool(messages) or bool(pending)

    if not compact_chrome:
        st.html(
            f"""
            <div class="fs-pet-chat__intro">
              <div class="fs-pet-chat__eyebrow">{tr("提问小tips:", "Desk chat")}</div>
              <p>{tr("可问今日推荐、组合风险、术语大白话、股票新闻。", "Ask about picks, risk, terms, or stock news.")}</p>
            </div>
            """
        )
        st.html(
            f'<div class="fs-kitty-quick-label">{tr("快捷指令", "Quick commands")}</div>'
        )
        for row in (_QUICK_COMMANDS[:2], _QUICK_COMMANDS[2:]):
            cols = st.columns(2)
            for col, (zh, en, prompt) in zip(cols, row):
                with col:
                    if st.button(tr(zh, en), use_container_width=True, key=f"_fs_quick_{zh}"):
                        st.session_state._fs_dialog_pending = tr(prompt, prompt)
                        _dialog_rerun()
    else:
        with st.expander(tr("快捷指令", "Quick commands"), expanded=False):
            for row in (_QUICK_COMMANDS[:2], _QUICK_COMMANDS[2:]):
                cols = st.columns(2)
                for col, (zh, en, prompt) in zip(cols, row):
                    with col:
                        if st.button(
                            tr(zh, en),
                            use_container_width=True,
                            key=f"_fs_quick_open_{zh}",
                        ):
                            st.session_state._fs_dialog_pending = tr(prompt, prompt)
                            _dialog_rerun()

    # 与完整对话页可能同屏，控件 key 必须唯一；档位值统一写回 _fs_llm_profile。
    st.session_state.setdefault("_fs_llm_profile", "chat")
    if "_fs_llm_profile_pet" not in st.session_state:
        st.session_state._fs_llm_profile_pet = st.session_state._fs_llm_profile
    st.segmented_control(
        tr("模型档位", "LLM profile"),
        options=["chat", "reasoner"],
        key="_fs_llm_profile_pet",
        format_func=lambda v: tr(
            "快速对话" if v == "chat" else "强推理",
            "Fast" if v == "chat" else "Reasoner",
        ),
        width="stretch",
        label_visibility="collapsed",
    )
    st.session_state._fs_llm_profile = st.session_state.get("_fs_llm_profile_pet") or "chat"
    if st.session_state.get("_fs_pet_dialog_session"):
        _keep_dialog_open()

    # 同一次 dialog fragment 内完成问答并渲染，避免整页 rerun 关掉弹窗
    if pending:
        st.session_state._fs_pet_chat.append({"role": "user", "content": pending})
        assistant = _ask_agent(pending)
        st.session_state._fs_pet_chat.append(assistant)
        st.session_state.chat_history = list(st.session_state._fs_pet_chat)
        stream_payload = assistant
        _keep_dialog_open()

    messages = st.session_state.get("_fs_pet_chat") or []
    if not messages:
        st.html(
            f"""
            <div class="fs-pet-chat__empty">
              <strong>{tr("还没有对话", "No messages yet")}</strong>
              <span>{tr("点上面的快捷指令，或在下方直接提问。", "Tap a quick command, or type below.")}</span>
            </div>
            """
        )
    for i, raw in enumerate(messages):
        msg = normalize_message(raw)
        with st.chat_message(msg["role"], avatar=chat_avatar(msg["role"])):
            if msg["role"] == "assistant":
                is_latest = (
                    stream_payload is not None
                    and i == len(messages) - 1
                    and msg.get("content") == (stream_payload or {}).get("content")
                )
                render_assistant_message(msg, stream=bool(is_latest))
            else:
                st.markdown(msg["content"])

    # 回答后滚到文字底部（components.html 才能在 parent 执行脚本）
    if messages:
        components.html(
            """
            <script>
            (function () {
              const doc = window.parent.document;
              const pick = () =>
                doc.querySelector('[data-testid="stDialog"] [role="dialog"]') ||
                doc.querySelector('[data-testid="stDialog"] > div:not([data-testid])');
              const scrollBottom = () => {
                const box = pick();
                if (!box) return;
                box.scrollTop = box.scrollHeight;
              };
              scrollBottom();
              window.parent.setTimeout(scrollBottom, 60);
              window.parent.setTimeout(scrollBottom, 220);
              window.parent.setTimeout(scrollBottom, 600);
            })();
            </script>
            """,
            height=0,
        )

    prompt = st.chat_input(tr("问一句…", "Ask something…"))
    if prompt:
        st.session_state._fs_dialog_pending = prompt
        _dialog_rerun()

    c1, c2 = st.columns(2)
    with c1:
        if st.button(tr("清空对话", "Clear"), use_container_width=True):
            st.session_state._fs_pet_chat = []
            st.session_state.chat_history = []
            st.session_state._fs_pet_mood = "idle"
            _dialog_rerun()
    with c2:
        if st.button(tr("完整对话页", "Full chat"), use_container_width=True):
            st.session_state["_fs_page"] = "ai_analyst"
            st.session_state["fs_page_pills"] = "ai_analyst"
            st.session_state["_fs_module"] = "panel"
            st.session_state["fs_module_seg"] = "panel"
            st.session_state["_fs_pet_open"] = False
            st.session_state["_fs_pet_dialog_session"] = False
            st.rerun(scope="app")


def render_desk_pet() -> None:
    _ensure_state()
    mood = st.session_state.get("_fs_pet_mood") or "idle"

    if st.session_state.get("_fs_pet_open"):
        st.session_state._fs_pet_dialog_session = True

    _inject_kitty_widget(mood, one_shot=pop_pending_notification())

    # 开心/兴奋展示一轮后回到待机（弹层会话中保留表情直到下次提问）
    if mood in {"happy", "excited"} and not st.session_state.get("_fs_pet_dialog_session"):
        st.session_state._fs_pet_mood = "idle"

    # Streamlit 1.5x+ 会把 markdown 里的 <style> 当纯文本渲染；用 st.html 注入。
    st.html(f"<style>{_KITTY_PARENT_CSS}</style>")
    with st.container():
        st.markdown('<div class="fs-pet-trigger">', unsafe_allow_html=True)
        if st.button(
            "打开智能投资助手",
            key="_fs_pet_trigger_btn",
            help=tr(
                "拖动智能投资助手换位置，点击打开对话",
                "Drag Your Stock Advisor to move; click to chat",
            ),
        ):
            st.session_state._fs_pet_open = True
            st.session_state._fs_pet_dialog_session = True
        st.markdown("</div>", unsafe_allow_html=True)

    if st.session_state.get("_fs_pet_dialog_session"):
        st.session_state._fs_pet_open = False
        _chat_dialog()
