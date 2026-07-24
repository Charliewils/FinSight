# Market Detective Society / 行情侦探社

Two-player A-share style chart-reading duel. It ships with offline Q1 2024 historical OHLCV samples for four A-share case stocks; it has no live market API and no real trading.

UI defaults to **English**, with an **EN / 中文** toggle (persisted in this browser). Hosted by the FinSight backend; use the root `README.md` start flow.

## 启动

推荐在仓库根目录一键启动整站：

```bash
python scripts/start.py
```

然后任选：
- Streamlit 顶栏「行情侦探」：`http://127.0.0.1:8600`
- 直开对局页：`http://127.0.0.1:8000/static/market_detective/`

仅预览本目录静态页（不经过 FinSight）时：

```bash
python3 -m http.server 8765
```

打开 `http://localhost:8765`。

## 玩法

1. 开局先写下侦探代号，选择复苏期、高波动期或行业轮动期案件，并选择同屏好友或 AI 侦探作为对手。
2. 每局 6 回合，双方初始各有 ¥100,000 虚拟资金。所有线索对同屏双方公开，玩家依次封存自己的选择。
3. 每回合可在四张股票便签之间切换，查看任一股票的过去走势，再自行输入买入、卖出股数或选择持有。
4. 只有案件目标股票参与上涨、下跌或震荡的猜测。封存时可随时回到行情板，未提交的选择会暂存。每人有 3 次下战书，双方猜得不同时，发起交锋会让猜对的人获得 1 枚交锋章。
5. 下战书本身不直接加分，它负责开启交锋。交锋章才会计入最终的交锋分，最多 6 枚换 10 分。最终成绩由账户表现 65%、猜中次数 25% 与交锋 10% 构成。本机战绩榜只保存在当前浏览器。

买入数量由玩家输入，必须不少于 100 股且为 100 股的整数倍。首版为了保持规则清晰，卖出也按 100 股整数倍执行，并按当期价格结算。内置的四只股票价格图使用 2024 年一季度的前复权日线 OHLCV 样本，并按回合从真实历史窗口中揭示后续三日；数据已离线打包，前端不会请求实时行情。剧情线索与解释为玩法演示而手工编排，不能视为真实历史事件、投资建议或交易依据。

设计说明见同目录 `market_detective_pvp_game_design.md`。
