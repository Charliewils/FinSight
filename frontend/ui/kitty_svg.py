"""桌宠卡通形象：原创「Anya」Q版（可爱粉色小特工，非任何版权角色）。

如需换成你自己的授权立绘，可把 PNG 放到 frontend/static/desk_pet/：
  idle.png / thinking.png / happy.png / curious.png / confused.png / blink.png
后端已挂载 /static/desk_pet/，存在对应文件时会优先用图。
"""

# 原创 Q 版：圆脸、粉短发、大眼睛、小耳机；刻意避免还原任何现有 IP。
KITTY_SVG = """
<svg class="fs-kitty__svg" viewBox="0 0 120 120" width="86" height="86" aria-hidden="true">
  <defs>
    <linearGradient id="fsHair" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#ffd1e8"/>
      <stop offset="55%" stop-color="#ff9ec8"/>
      <stop offset="100%" stop-color="#f472b6"/>
    </linearGradient>
    <linearGradient id="fsSkin" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#fff7f2"/>
      <stop offset="100%" stop-color="#ffe4d6"/>
    </linearGradient>
    <linearGradient id="fsHood" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#fecdd3"/>
      <stop offset="100%" stop-color="#fda4af"/>
    </linearGradient>
    <radialGradient id="fsAura" cx="50%" cy="40%" r="55%">
      <stop offset="0%" stop-color="#fff1f2" stop-opacity="0.9"/>
      <stop offset="70%" stop-color="#fb7185" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#0f172a" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <ellipse cx="60" cy="62" rx="48" ry="42" fill="url(#fsAura)"/>

  <!-- hoodie / shoulders -->
  <path d="M28 98 C34 78, 46 72, 60 72 C74 72, 86 78, 92 98 Z" fill="url(#fsHood)" stroke="#e11d48" stroke-width="1.2" stroke-linejoin="round"/>
  <circle cx="60" cy="86" r="7" fill="#fff" stroke="#e11d48" stroke-width="1.1"/>
  <text x="60" y="89.5" text-anchor="middle" font-size="7" font-family="ui-rounded, system-ui" font-weight="700" fill="#e11d48">FS</text>

  <!-- hair back -->
  <ellipse cx="60" cy="58" rx="34" ry="32" fill="url(#fsHair)"/>
  <!-- side locks -->
  <path d="M28 58 C24 72, 26 88, 34 94 C30 78, 30 66, 32 56 Z" fill="#f472b6"/>
  <path d="M92 58 C96 72, 94 88, 86 94 C90 78, 90 66, 88 56 Z" fill="#f472b6"/>

  <!-- face -->
  <ellipse cx="60" cy="62" rx="26" ry="24" fill="url(#fsSkin)" stroke="#fdba74" stroke-width="1"/>

  <!-- bangs -->
  <path d="M36 54 C42 40, 52 36, 60 38 C68 36, 78 40, 84 54 C76 46, 68 44, 60 46 C52 44, 44 46, 36 54 Z" fill="url(#fsHair)"/>
  <path d="M48 42 C52 48, 56 50, 60 48 C58 44, 54 42, 48 42 Z" fill="#fb7185" opacity="0.35"/>

  <!-- tiny headset -->
  <path d="M86 58 Q96 58 96 68" fill="none" stroke="#64748b" stroke-width="2.2" stroke-linecap="round"/>
  <circle cx="96" cy="70" r="5" fill="#94a3b8" stroke="#475569" stroke-width="1"/>
  <circle cx="96" cy="70" r="2" fill="#e2e8f0"/>

  <!-- blush -->
  <ellipse class="fs-kitty__blush fs-kitty__blush--l" cx="44" cy="70" rx="5.5" ry="3.2" fill="#fb7185" opacity="0.28"/>
  <ellipse class="fs-kitty__blush fs-kitty__blush--r" cx="76" cy="70" rx="5.5" ry="3.2" fill="#fb7185" opacity="0.28"/>

  <!-- mouths -->
  <path class="fs-kitty__mouth fs-kitty__mouth--idle" d="M55 76 Q60 80 65 76" fill="none" stroke="#e11d48" stroke-width="1.6" stroke-linecap="round"/>
  <path class="fs-kitty__mouth fs-kitty__mouth--happy" d="M53 74 Q60 84 67 74" fill="#fb7185" stroke="#e11d48" stroke-width="1.2" stroke-linejoin="round"/>
  <path class="fs-kitty__mouth fs-kitty__mouth--thinking" d="M57 78 H64" fill="none" stroke="#e11d48" stroke-width="1.6" stroke-linecap="round"/>
  <path class="fs-kitty__mouth fs-kitty__mouth--confused" d="M55 78 Q60 75 65 78" fill="none" stroke="#e11d48" stroke-width="1.6" stroke-linecap="round"/>

  <!-- eyes idle -->
  <g class="fs-kitty__eyes fs-kitty__eyes--idle">
    <ellipse cx="50" cy="64" rx="6.2" ry="7.2" fill="#1e293b"/>
    <ellipse cx="70" cy="64" rx="6.2" ry="7.2" fill="#1e293b"/>
    <circle cx="52.2" cy="61.8" r="2.2" fill="#fff"/>
    <circle cx="72.2" cy="61.8" r="2.2" fill="#fff"/>
    <circle cx="48.6" cy="66.4" r="1" fill="#93c5fd" opacity="0.9"/>
  </g>
  <!-- blink -->
  <g class="fs-kitty__eyes fs-kitty__eyes--blink">
    <path d="M44 65 H56" stroke="#1e293b" stroke-width="2.4" stroke-linecap="round"/>
    <path d="M64 65 H76" stroke="#1e293b" stroke-width="2.4" stroke-linecap="round"/>
  </g>
  <!-- thinking -->
  <g class="fs-kitty__eyes fs-kitty__eyes--thinking">
    <path d="M44 67 Q50 61 56 67" fill="none" stroke="#1e293b" stroke-width="2.4" stroke-linecap="round"/>
    <path d="M64 67 Q70 61 76 67" fill="none" stroke="#1e293b" stroke-width="2.4" stroke-linecap="round"/>
  </g>
  <!-- happy -->
  <g class="fs-kitty__eyes fs-kitty__eyes--happy">
    <path d="M44 67 Q50 58 56 67" fill="none" stroke="#1e293b" stroke-width="2.6" stroke-linecap="round"/>
    <path d="M64 67 Q70 58 76 67" fill="none" stroke="#1e293b" stroke-width="2.6" stroke-linecap="round"/>
  </g>
  <!-- curious -->
  <g class="fs-kitty__eyes fs-kitty__eyes--curious">
    <circle cx="50" cy="64" r="7.4" fill="#1e293b"/>
    <circle cx="70" cy="64" r="7.4" fill="#1e293b"/>
    <circle cx="52.5" cy="61.5" r="2.6" fill="#fff"/>
    <circle cx="72.5" cy="61.5" r="2.6" fill="#fff"/>
    <circle cx="48" cy="67" r="1.2" fill="#f9a8d4"/>
  </g>
  <!-- confused -->
  <g class="fs-kitty__eyes fs-kitty__eyes--confused">
    <path d="M45 59 L55 69 M55 59 L45 69" stroke="#1e293b" stroke-width="2.2" stroke-linecap="round"/>
    <path d="M65 59 L75 69 M75 59 L65 69" stroke="#1e293b" stroke-width="2.2" stroke-linecap="round"/>
  </g>

  <!-- thinking dots -->
  <g class="fs-kitty__dots">
    <circle cx="92" cy="34" r="2.6" fill="#fda4af"/>
    <circle cx="99" cy="26" r="2" fill="#fda4af"/>
    <circle cx="104" cy="18" r="1.4" fill="#fda4af"/>
  </g>
  <!-- happy sparkles -->
  <g class="fs-kitty__spark">
    <path d="M20 28 l1.4 3 3 1.4 -3 1.4 -1.4 3 -1.4 -3 -3 -1.4 3 -1.4 z" fill="#fbbf24"/>
    <path d="M98 40 l1.1 2.3 2.3 1.1 -2.3 1.1 -1.1 2.3 -1.1 -2.3 -2.3 -1.1 2.3 -1.1 z" fill="#fbbf24"/>
  </g>
</svg>
"""

KITTY_SVG_CSS = """
  .fs-kitty__avatar {
    position: relative;
    display: flex;
    justify-content: center;
    align-items: center;
    min-height: 86px;
  }
  .fs-kitty__svg { display: block; overflow: visible; width: 86px; height: 86px; filter: drop-shadow(0 1px 0 rgba(244,114,182,.15)); }
  .fs-kitty__sprite {
    width: 86px;
    height: 86px;
    object-fit: contain;
    display: none;
    image-rendering: auto;
  }
  .fs-kitty__shell[data-art="sprite"] .fs-kitty__svg { display: none; }
  .fs-kitty__shell[data-art="sprite"] .fs-kitty__sprite { display: block; }
  .fs-kitty__eyes,
  .fs-kitty__mouth,
  .fs-kitty__dots,
  .fs-kitty__spark { display: none; }
  .fs-kitty__shell[data-mood="idle"] .fs-kitty__eyes--idle,
  .fs-kitty__shell[data-mood="idle"] .fs-kitty__mouth--idle { display: inline; }
  .fs-kitty__shell[data-mood="idle"] .fs-kitty__blush {
    animation: fsKittyBlush 3.2s ease-in-out infinite;
  }
  @keyframes fsKittyBlush {
    0%, 100% { opacity: 0.28; }
    50% { opacity: 0.42; }
  }
  .fs-kitty__shell[data-mood="thinking"] .fs-kitty__eyes--thinking,
  .fs-kitty__shell[data-mood="thinking"] .fs-kitty__mouth--thinking,
  .fs-kitty__shell[data-mood="thinking"] .fs-kitty__dots { display: inline; }
  .fs-kitty__shell[data-mood="happy"] .fs-kitty__eyes--happy,
  .fs-kitty__shell[data-mood="happy"] .fs-kitty__mouth--happy,
  .fs-kitty__shell[data-mood="happy"] .fs-kitty__spark { display: inline; }
  .fs-kitty__shell[data-mood="happy"] .fs-kitty__blush { opacity: 0.55; }
  .fs-kitty__shell[data-mood="curious"] .fs-kitty__eyes--curious,
  .fs-kitty__shell[data-mood="curious"] .fs-kitty__mouth--idle { display: inline; }
  .fs-kitty__shell[data-mood="confused"] .fs-kitty__eyes--confused,
  .fs-kitty__shell[data-mood="confused"] .fs-kitty__mouth--confused { display: inline; }
  /* 拓展情绪暂无专属 SVG 表情，无自定义立绘时借用相近的既有表情，避免空脸 */
  .fs-kitty__shell[data-mood="excited"] .fs-kitty__eyes--happy,
  .fs-kitty__shell[data-mood="excited"] .fs-kitty__mouth--happy,
  .fs-kitty__shell[data-mood="excited"] .fs-kitty__spark,
  .fs-kitty__shell[data-mood="waving"] .fs-kitty__eyes--happy,
  .fs-kitty__shell[data-mood="waving"] .fs-kitty__mouth--happy,
  .fs-kitty__shell[data-mood="surprised"] .fs-kitty__eyes--curious,
  .fs-kitty__shell[data-mood="surprised"] .fs-kitty__mouth--happy,
  .fs-kitty__shell[data-mood="typing"] .fs-kitty__eyes--thinking,
  .fs-kitty__shell[data-mood="typing"] .fs-kitty__mouth--thinking,
  .fs-kitty__shell[data-mood="typing"] .fs-kitty__dots,
  .fs-kitty__shell[data-mood="loading"] .fs-kitty__eyes--thinking,
  .fs-kitty__shell[data-mood="loading"] .fs-kitty__mouth--thinking,
  .fs-kitty__shell[data-mood="loading"] .fs-kitty__dots { display: inline; }
  .fs-kitty__shell[data-mood="sleeping"] .fs-kitty__eyes--blink,
  .fs-kitty__shell[data-mood="sleeping"] .fs-kitty__mouth--idle { display: inline; }
  .fs-kitty__shell[data-blink="1"] .fs-kitty__eyes { display: none !important; }
  .fs-kitty__shell[data-blink="1"] .fs-kitty__eyes--blink { display: inline !important; }
  .fs-kitty__shell[data-mood="thinking"] .fs-kitty__dots circle:nth-child(1),
  .fs-kitty__shell[data-mood="typing"] .fs-kitty__dots circle:nth-child(1),
  .fs-kitty__shell[data-mood="loading"] .fs-kitty__dots circle:nth-child(1) {
    animation: fsKittyDot 1s ease-in-out infinite;
  }
  .fs-kitty__shell[data-mood="thinking"] .fs-kitty__dots circle:nth-child(2),
  .fs-kitty__shell[data-mood="typing"] .fs-kitty__dots circle:nth-child(2),
  .fs-kitty__shell[data-mood="loading"] .fs-kitty__dots circle:nth-child(2) {
    animation: fsKittyDot 1s ease-in-out 0.15s infinite;
  }
  .fs-kitty__shell[data-mood="thinking"] .fs-kitty__dots circle:nth-child(3),
  .fs-kitty__shell[data-mood="typing"] .fs-kitty__dots circle:nth-child(3),
  .fs-kitty__shell[data-mood="loading"] .fs-kitty__dots circle:nth-child(3) {
    animation: fsKittyDot 1s ease-in-out 0.3s infinite;
  }
  @keyframes fsKittyDot {
    0%, 100% { opacity: 0.35; transform: translateY(0); }
    50% { opacity: 1; transform: translateY(-2px); }
  }
"""
