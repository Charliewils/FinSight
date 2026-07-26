"""FinSight's reusable ribbon-shaped brand mark."""
from __future__ import annotations


def finsight_wordmark() -> str:
    """Return the FinSight wordmark with the signature green second-i dot."""
    return (
        '<span class="fs-brand-wordmark" aria-label="FinSight">'
        'FinS<span class="fs-brand-wordmark__accent-i" aria-hidden="true">ı</span>ght'
        '</span>'
    )


def finsight_mark(size: int = 36, *, title: str = "FinSight") -> str:
    """Return the compact blue-to-teal FinSight F mark as inline SVG."""
    return f'''
    <svg class="fs-brand-mark__svg" width="{size}" height="{size}" viewBox="0 0 306 360"
         role="img" aria-label="{title}" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="fs-brand-ribbon" x1="4" y1="111" x2="288" y2="4" gradientUnits="userSpaceOnUse">
          <stop stop-color="#0876FA"/>
          <stop offset=".48" stop-color="#079FE6"/>
          <stop offset="1" stop-color="#09C994"/>
        </linearGradient>
        <linearGradient id="fs-brand-fold" x1="2" y1="92" x2="78" y2="150" gradientUnits="userSpaceOnUse">
          <stop stop-color="#00458D"/>
          <stop offset=".48" stop-color="#0569DA"/>
          <stop offset="1" stop-color="#087BFA"/>
        </linearGradient>
        <linearGradient id="fs-brand-stem" x1="5" y1="348" x2="88" y2="224" gradientUnits="userSpaceOnUse">
          <stop stop-color="#087BFA"/>
          <stop offset=".55" stop-color="#086EF0"/>
          <stop offset="1" stop-color="#0051AA"/>
        </linearGradient>
      </defs>
      <path d="M0 222h105c-14 9-22 27-22 53v12c0 41-32 73-74 73H0Z" fill="url(#fs-brand-stem)"/>
      <path d="M0 92h105c-42 0-75 24-105 72Z" fill="url(#fs-brand-fold)"/>
      <path d="M0 92v-1C0 40 46 0 104 0h199c2 0 3 1 3 3v8c0 47-34 81-74 81Z" fill="url(#fs-brand-ribbon)"/>
      <path d="M0 222h105c-42 0-75 24-105 61Z" fill="url(#fs-brand-fold)"/>
      <path d="M0 222v-1c0-51 46-93 104-93h153v9c0 47-33 85-73 85Z" fill="url(#fs-brand-ribbon)"/>
    </svg>'''
