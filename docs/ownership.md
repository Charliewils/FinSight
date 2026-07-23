# 模块目录边界与协作约定

## 目录归属


| 模块      | 主目录                                                                                                      | 只读依赖                           |
| ------- | --------------------------------------------------------------------------------------------------------- | ------------------------------ |
| panel   | `backend/panel/`、`frontend/views/panel/`、`scripts/panel/`                                                  | `data_service`、`db`、`config`   |
| game    | `backend/game/`、`frontend/views/game/`、`frontend/static/market_detective/`、`scripts/game/`                 | `data_service`、`db`、`config`   |
| advisor | `backend/advisor/`（含 `kb/`）、`frontend/views/advisor/`、`scripts/advisor/`                                   | `db`、`config`；工具层可读 panel/game |


## 共享层

- `backend/data_service.py`
- `backend/db.py`
- `backend/config.py`
- `backend/main.py`（含静态资源挂载）
- `frontend/app.py`
- `frontend/api_client.py`
- `requirements.txt`

## 建议分工


| 模块      | 建议角色           | 本周重点                                      |
| ------- | -------------- | ----------------------------------------- |
| panel   | 原投研负责人         | 保持可用；可选补市场概览真数据                           |
| game    | 前端体验 + 场景扩展    | 侦探社静态页打磨 / 历史切片扩充；人生模拟 API 暂缓           |
| advisor | 两人：规则 + LLM/文档 | 问卷分类 / 规则引擎 / kb 文档 / 对话前端                |


## 协作规则

1. **只改自己模块目录**；跨模块需求开 issue / 群里同步后改契约。
2. **先契约后实现**：`schemas.py` + `docs/api_contracts.md` 冻结后再并行写引擎与 UI。
3. **引擎与 UI 分离**：侦探社首版逻辑在浏览器静态资源中；若后续迁 Python 引擎，仍不依赖 Streamlit。
4. **降级优先**：行情走 synthetic；顾问无 LLM key 时规则引擎仍可出结构化建议。
5. **不提交密钥与缓存**：`.env`、`data_cache/` 已在 `.gitignore`。
