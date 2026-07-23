# FinSight

统一理财教育与投研演示平台：**投研面板（panel）+ 行情侦探社（game）+ 画像化财务顾问（advisor）**。

技术栈：FastAPI `:8000` + Streamlit `:8600` + SQLite / `data_cache` + 外部 LLM（可降级）。

| 模块  | 包名        | 说明                         | 状态                |
| --- | --------- | -------------------------- | ----------------- |
| 模块一 | `panel`   | 组合风险 / Alpha 推荐 / 模型实验室    | 可用                |
| 模块二 | `game`    | 行情侦探社：双人 PVP 读图对决（静态托管）    | 可用                |
| 模块三 | `advisor` | 问卷画像 + 规则建议 + LLM 对话       | 骨架（API 501）       |

更细的设计说明见 `docs/`。

---

## 快速开始

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # 按需填写 TUSHARE_TOKEN / LLM key

# 一键启动 API(:8000) + 前端(:8600)
python scripts/start.py
```

推荐用 conda（本机已可建环境名 `finsight`）：

```bash
conda activate finsight
cd /path/to/FinSight
python scripts/start.py
```

启动后终端会打印三个地址；浏览器打开前端即可。停止：`Ctrl+C`。开发热重载可设 `FINSIGHT_RELOAD=1`。

| 入口 | 地址 |
| --- | --- |
| 前端（panel / 侦探 / advisor） | http://127.0.0.1:8600 |
| API 文档 | http://127.0.0.1:8000/docs |
| 行情侦探社（直开） | http://127.0.0.1:8000/static/market_detective/ |

需要分终端调试时，仍可分别运行 `uvicorn backend.main:app --reload --port 8000` 与 `streamlit run frontend/app.py --server.port 8600`。

### panel 预测数据（可选，Alpha / 模型实验室需要）

```bash
.venv/bin/python scripts/panel/fetch_universe.py --max 60
.venv/bin/python scripts/panel/train_lgbm.py --max-stocks 60 --model-id lgbm_v1
```

macOS 若要用真正的 LightGBM：`brew install libomp` 后重启后端（否则自动降级 HistGBM）。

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
│   ├── main.py                  # router + 静态挂载 + 生命周期
│   ├── config.py
│   ├── db.py
│   ├── data_service.py          # 共享行情（tushare → akshare → synthetic）
│   │
│   ├── panel/                   # 模块一
│   ├── game/                    # 模块二：人生模拟 API（backlog / 501）
│   └── advisor/                 # 模块三
│
├── frontend/
│   ├── app.py                   # 入口：panel / game / advisor
│   ├── api_client.py
│   ├── views/
│   │   ├── panel/
│   │   ├── game/                # Streamlit 壳：嵌入侦探社
│   │   └── advisor/
│   └── static/
│       └── market_detective/    # 模块二首版：HTML/JS/CSS
│
├── data_cache/                  # 运行时缓存（gitignore，勿提交）
└── scripts/
    ├── panel/
    ├── game/
    └── advisor/
```

---

## 协作指南

### 1. 目录即分工

每人只主攻自己模块目录，避免并行冲突：

| 你负责          | 可以改                                                                                         | 尽量只读                     |
| ------------ | ------------------------------------------------------------------------------------------- | ------------------------ |
| panel（模块一）   | `backend/panel/`、`frontend/views/panel/`、`scripts/panel/`                                   | 共享层                      |
| game（模块二）    | `backend/game/`、`frontend/views/game/`、`frontend/static/market_detective/`、`scripts/game/` | `data_service`、`db`      |
| advisor（模块三） | `backend/advisor/`（含 `kb/`）、`frontend/views/advisor/`、`scripts/advisor/`                    | `db`；tools 可读 panel/game |

**共享层改动需周知全组**：`data_service.py`、`db.py`、`config.py`、`main.py`、`frontend/app.py`、`api_client.py`、`requirements.txt`。

完整约定见 `[docs/ownership.md](docs/ownership.md)`。

### 2. 先冻结契约，再并行实现

- 接口形态写在 `backend/*/schemas.py`，并同步 `[docs/api_contracts.md](docs/api_contracts.md)`。
- **game**：首版为静态侦探社；人生模拟引擎与 Streamlit 深度 UI 暂缓。
- **advisor**：一人问卷+分类+规则引擎；一人 `kb/` 文档 + LLM + 对话前端。

### 3. Git / 环境约定

- 分支建议：`main` 稳定可演示；功能分支 `feat/game-`*、`feat/advisor-`*、`feat/panel-*`。
- **不要提交**：`.env`、密钥、`data_cache/`、`__pycache__/`、`.venv/`。
- 依赖变更：改 `requirements.txt` 并在群里说明。
- 提交信息写清模块前缀，例如：`game: polish detective settlement`、`advisor: rules for emergency fund`。

---

## 文档索引

| 文档                                               | 内容               |
| -------------------------------------------------- | ------------------ |
| `[docs/architecture.md](docs/architecture.md)`   | 系统架构与模块关系 |
| `[docs/api_contracts.md](docs/api_contracts.md)` | REST 接口清单      |
| `[docs/ownership.md](docs/ownership.md)`         | 目录边界与协作规则 |

---
