# FinSight

统一理财教育与投研演示平台：**投研面板（panel）+ 行情侦探社（game）**。

技术栈：FastAPI `:8000` + Streamlit `:8600` + SQLite / `data_cache`。

| 模块   | 包名      | 说明                                                    | 状态 |
| ------ | --------- | ------------------------------------------------------- | ---- |
| 模块一 | `panel` | 市场概览 / 组合风险 / Alpha 推荐 / 模型实验室与公平对照 | 可用 |
| 模块二 | `game`  | 行情侦探社：双人 PVP 读图对决（静态托管）               | 可用 |

演示动线：panel 看风险与模型 → game 玩一局行情侦探。

更细的设计说明见 [`docs/`](docs/)。

---

## 快速开始

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # 按需填写 TUSHARE_TOKEN

# 一键启动 API(:8000) + 前端(:8600)
python scripts/start.py
```

推荐用 conda（环境名示例 `finsight`）：

```bash
conda activate finsight
cd /path/to/FinSight
python scripts/start.py
```

启动后终端会打印入口地址；浏览器打开前端即可。停止：`Ctrl+C`。开发热重载可设 `FINSIGHT_RELOAD=1`。

| 入口                   | 地址                                           |
| ---------------------- | ---------------------------------------------- |
| 前端（panel / 侦探社） | http://127.0.0.1:8600                          |
| API 文档               | http://127.0.0.1:8000/docs                     |
| 行情侦探社（直开）     | http://127.0.0.1:8000/static/market_detective/ |

分终端调试：

```bash
uvicorn backend.main:app --reload --port 8000
streamlit run frontend/app.py --server.port 8600
```

### panel 数据与模型（可选）

Alpha 推荐与模型实验室依赖股票池与训练产物：

```bash
# 拉取股票池行情
.venv/bin/python scripts/panel/fetch_universe.py --max 60

# 生产向 LightGBM（注册到模型表，供 Alpha / 实验室使用）
.venv/bin/python scripts/panel/train_lgbm.py --max-stocks 60 --model-id lgbm_v1

# 生产向 StockMixer（训练 + 直接部署为可在线推理的 Alpha 模型）
.venv/bin/python scripts/panel/deploy_stockmixer.py --max-stocks 60 --epochs 30 --status 候选
# 确认指标满意后，用 --status 已部署 重新部署（或改 registry.json 里的 status）即可让它
# 成为「每日 Alpha 推荐」页面默认调用的模型；不传 --status 时默认就是"已部署"。

# 日终增量：更新行情 + 推理写入 predictions（也可由 APScheduler 自动跑）
.venv/bin/python scripts/panel/refresh_alpha_daily.py
```

`GET /models` 返回的模型里 `servable=false` 的是仅供「模型实验室」对比查看的实验性模型（如
`run_benchmark.py` 登记的 StockMixer/XGBoost/LSTM 候选），不会出现在前端「每日 Alpha 推荐」
的模型下拉框里；只有 `train_lgbm.py` / `deploy_stockmixer.py` 走生产注册（`servable=true`）
的模型才能被选中打分。

公平对照实验（StockMixer / LightGBM / XGBoost / LSTM，同股票池与同 train/val/test 边界）：

```bash
.venv/bin/python scripts/panel/run_benchmark.py
.venv/bin/python scripts/panel/run_benchmark.py --max-stocks 60 --epochs 20   # 小样本调试
.venv/bin/python scripts/panel/run_benchmark.py --models stockmixer,lgbm     # 只跑部分模型
```

报告默认写入 `data_cache/models_experimental/`。

macOS 若要用真正的 LightGBM：`brew install libomp` 后重启后端（否则自动降级 HistGBM）。PyTorch 与 LightGBM/XGBoost 在 macOS 同进程可能冲突：benchmark 与 Alpha 页的树模型推理都已用子进程隔离（避免切模型时把 API 进程打挂）。

---

## 项目目录

```text
FinSight/
├── README.md
├── requirements.txt
├── .env.example
├── docs/
│   ├── architecture.md          # 总架构与演示动线
│   ├── api_contracts.md         # 三组 API + 侦探社静态入口
│   └── ownership.md             # 模块负责人 / 目录边界
│
├── backend/
│   ├── main.py                  # router + 静态挂载 + 调度器
│   ├── config.py
│   ├── db.py
│   ├── data_service.py          # 共享行情（tushare → akshare → synthetic）
│   ├── panel/                   # 模块一：风险 / 预测 / 训练 / 评估
│   └── game/                    # 模块二：人生模拟 API（backlog / 501）
│
├── frontend/
│   ├── app.py                   # 入口：panel / game
│   ├── api_client.py
│   ├── ui/                      # 主题与导航
│   ├── views/
│   │   ├── panel/               # 市场概览 / Alpha / 风险 / 模型实验室
│   │   └── game/                # Streamlit 壳：嵌入侦探社
│   └── static/
│       └── market_detective/    # 模块二首版：HTML/JS/CSS
│
├── data_cache/                  # 运行时缓存与模型产物（gitignore）
├── logs/                        # 应用日志（gitignore）
├── tests/
└── scripts/
    ├── start.py                 # 一键启动
    ├── panel/                   # 拉数 / 训练 / benchmark / 日更
    └── game/
```

---

## 模块一览

### panel（可用）

- **市场概览**：指数、行业涨跌、市场宽度与资讯入口
- **组合风险**：持仓风险报告、指标与告警历史；工作日 15:30 日终落库
- **Alpha 推荐**：日终（16:00）增量行情 + 模型推理写入 `predictions`；前端展示每日推荐与特征解释
- **模型实验室**：多模型训练、注册与在线推理对比
- **公平对照**：`run_benchmark.py` 在统一评估口径下比较 StockMixer / LightGBM / XGBoost / LSTM（含 `common_universe` 交集排名）

离线训练低频维护；线上点击主要做增量行情与推理，不重新 fit。模型细节见 [`panel.md`](panel.md)。

### game（首版可用）

- 静态 **行情侦探社**：双人 PVP 读图对决，浏览器端结算
- `/game/*` 人生模拟 API 保留为 backlog，当前返回 501

---

## 协作指南

### 1. 目录即分工

| 你负责 | 可以改                                                                                                | 尽量只读                 |
| ------ | ----------------------------------------------------------------------------------------------------- | ------------------------ |
| panel  | `backend/panel/`、`frontend/views/panel/`、`scripts/panel/`                                     | 共享层                   |
| game   | `backend/game/`、`frontend/views/game/`、`frontend/static/market_detective/`、`scripts/game/` | `data_service`、`db` |

**共享层改动需周知全组**：`data_service.py`、`db.py`、`config.py`、`main.py`、`frontend/app.py`、`api_client.py`、`requirements.txt`。

完整约定见 [`docs/ownership.md`](docs/ownership.md)。

### 2. 先冻结契约，再并行实现

- 接口形态写在 `backend/*/schemas.py`，并同步 [`docs/api_contracts.md`](docs/api_contracts.md)
- **game**：首版为静态侦探社；人生模拟引擎与 Streamlit 深度 UI 暂缓

### 3. Git / 环境约定

- 分支建议：`main` 稳定可演示；功能分支 `feat/panel-*`、`feat/game-*`
- **不要提交**：`.env`、密钥、`data_cache/`、`logs/`、`__pycache__/`、`.venv/`
- 依赖变更：改 `requirements.txt` 并在群里说明
- 提交信息写清模块前缀，例如：`panel: align benchmark common universe`、`game: polish detective settlement`

---

## 文档索引

| 文档                                              | 内容                          |
| ------------------------------------------------- | ----------------------------- |
| [`docs/architecture.md`](docs/architecture.md)   | 系统架构与模块关系            |
| [`docs/api_contracts.md`](docs/api_contracts.md) | REST 接口清单                 |
| [`docs/ownership.md`](docs/ownership.md)         | 目录边界与协作规则            |
| [`panel.md`](panel.md)                           | Panel 模型比较与数据/训练约定 |
