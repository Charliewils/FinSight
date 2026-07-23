# FinSight 架构

```
Streamlit :8600
├── panel              投研面板（风险 / Alpha / 模型实验室）
├── game               行情侦探社（静态 PVP，iframe 嵌入）
└── advisor            画像化财务顾问
        ↕ HTTP
FastAPI :8000
├── backend/panel/
├── backend/game/              # /game/* 人生模拟 API（backlog / 501）
├── /static/market_detective/  # 模块二首版可玩前端
├── backend/advisor/  (+ kb/)
└── data_service / db / config   （共享）
        ↕
data_cache/ + SQLite + 外部 LLM
```

演示动线建议：panel 看风险/模型 → game 玩一局行情侦探 → advisor 复盘并给出现实配置建议。

Alpha 日终：APScheduler `mon-fri 16:00` 增量更新 `universe` 行情并推理写入 `predictions`；
也可手动：`.venv/bin/python scripts/panel/refresh_alpha_daily.py`。
