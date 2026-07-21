# API 契约

改接口前先在本组内同步，并更新本文件。

## panel


| 方法      | 路径                         | 说明                        |
| ------- | -------------------------- | ------------------------- |
| GET/PUT | `/portfolio`               | 持仓                        |
| POST    | `/risk/report`             | 风险报告                      |
| GET     | `/risk/metrics/history`    | 指标历史                      |
| GET     | `/alerts/history`          | 告警历史                      |
| GET     | `/alpha/daily_picks`       | 每日推荐                      |
| GET     | `/alpha/explain/{ts_code}` | 特征解释                      |
| GET     | `/models`                  | 模型注册表                     |
| POST    | `/models/train`            | 启动训练                      |
| GET     | `/models/train/status`     | 训练进度                      |
| GET     | `/market/overview`         | 市场概览（桩）                   |
| POST    | `/simulator/backtest`      | 策略回测（桩）                   |
| POST    | `/ai/chat`                 | AI 分析师（桩，后续可由 advisor 承接） |


## game

### 首版可玩：行情侦探社（静态，无 REST）

| 方法  | 路径 | 说明 |
| --- | --- | --- |
| GET | `/static/market_detective/` | 双人 PVP 读图游戏（`frontend/static/market_detective/`） |
| GET | `/static/market_detective/index.html` | 同上入口页 |

内置历史行情切片，浏览器端结算；不依赖 `/game/*`。

### 人生模拟 API（backlog，当前 501）


| 方法   | 路径                     |
| ---- | ---------------------- |
| POST | `/game/new`            |
| GET  | `/game/{id}/state`     |
| POST | `/game/{id}/action`    |
| POST | `/game/{id}/next_year` |
| GET  | `/game/{id}/summary`   |


Schema：`backend/game/schemas.py`（暂缓实现）

## advisor（骨架，当前 501）


| 方法   | 路径                     |
| ---- | ---------------------- |
| POST | `/advisor/classify`    |
| POST | `/advisor/advice`      |
| POST | `/advisor/chat`        |
| POST | `/advisor/review_game` |


Schema：`backend/advisor/schemas.py`
