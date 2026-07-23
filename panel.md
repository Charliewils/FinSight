# FinSight Panel（模块一）模型比较架构

## 1. 当前范围

Panel 采用“离线训练、重复在线推理”架构：模型需要更新时才训练并保存；日常按钮只更新行情、加载已有权重并执行预测排名。

本阶段包含：

- 统一股票数据、市场数据和基础特征；
- 统一未来 5 日预测目标；
- 统一训练集、验证集和测试集；
- Ridge、Random Forest、LightGBM、LiteRank 和 MASTER-Lite；
- 自研模型预留目录；
- 每个模型独立生成股票分数和排名；
- IC、ICIR、RankIC、RankICIR 与 Top-K 排名指标；
- 训练耗时和推理耗时；
- 模型横向比较报告。
- 最新日线增量更新；
- 五个已训练模型的在线推理；
- 最新横截面的五模型排名矩阵、排序相关性和 Top-K 重合度。

本阶段不包含：

- 多模型分数融合；
- 多模型投票或集成排名；
- 自研模型具体实现；
- 策略回测；
- Paper Trading；
- Panel Agent。

---

## 2. 整体流程

```text
离线训练维护（低频）
    历史 OHLCV
        ↓
    统一特征、未来 5 日标签、Train / Validation / Test
        ↓
    五个模型分别 fit
        ↓
    保存 model + adapter + manifest + 测试集预测

在线最新预测（每次按钮点击）
    增量爬取最近日频 OHLCV
        ↓
    构造最新无标签统一特征
        ↓
    加载各模型最新 model + adapter
        ↓
    五个模型分别 predict（不调用 fit）
        ↓
    每个模型独立生成 raw_score / rank_pct / rank
        ↓
    展示五模型排名矩阵、相关性和 Top-K 重合度
```

两个流程都只比较模型，不产生融合分数或最终融合排名。在线日期尚未产生未来 5 日真实收益，因此在线页面不计算 IC、RankIC 或收益指标。

---

## 3. 公平比较规则

所有模型必须共享：

- 相同股票池；
- 相同交易日期；
- 相同原始数据截止时间；
- 相同 18 个股票特征；
- 相同 8 个市场特征；
- 相同预测周期；
- 相同标签；
- 相同训练、验证和测试日期；
- 相同测试集评价指标。

不同模型可以使用不同输入形状：

```text
Ridge / Random Forest / LightGBM / LiteRank
    8 日 × 26 个特征 → 展开为 208 维表格向量

LiteRank 额外接收每条样本的交易日，用于构造 LambdaRank query group

MASTER-Lite
    股票输入：[样本数, 8, 18]
    市场输入：[样本数, 8, 8]
```

Adapter 可以调整形状、填充缺失值和进行标准化，但不能：

- 修改标签定义；
- 修改某个模型的股票池；
- 单独增加其他模型没有的信息；
- 使用测试集拟合缺失值或标准化参数；
- 使用任何预测日之后的信息。

---

## 4. 统一数据

### 4.1 原始股票数据

```text
date              交易日期
ts_code           股票代码
open              开盘价
high              最高价
low               最低价
close             收盘价
volume            成交量
amount            成交额
```

### 4.2 统一股票特征

```text
ret_1                     1 日收益率
ret_5                     5 日收益率
ret_10                   10 日收益率
ret_20                   20 日收益率
open_close_ratio          开盘价相对收盘价
high_close_ratio          最高价相对收盘价
low_close_ratio           最低价相对收盘价
vwap_close_ratio          VWAP 相对收盘价
close_ma5_ratio           收盘价相对 5 日均线
close_ma10_ratio          收盘价相对 10 日均线
close_ma20_ratio          收盘价相对 20 日均线
volatility_5              5 日波动率
volatility_10            10 日波动率
volatility_20            20 日波动率
volume_ratio_5            5 日成交量比率
volume_ratio_20          20 日成交量比率
amount_ratio_5            5 日成交额比率
amount_ratio_20          20 日成交额比率
```

### 4.3 统一市场特征

```text
market_ret_1              市场 1 日收益率
market_ret_5              市场 5 日收益率
market_ret_20             市场 20 日收益率
market_volatility_5       市场 5 日波动率
market_volatility_20      市场 20 日波动率
market_amount_ratio_5     市场 5 日成交额比率
market_amount_ratio_20    市场 20 日成交额比率
market_drawdown_20        市场 20 日回撤
```

若传入单独的指数行情，则使用指数构建市场特征；若未传入，则使用股票池当日等权收益和总成交额构建市场代理。

### 4.4 统一时间参数

```text
lookback = 8 个交易日
horizon = 5 个交易日
```

历史成分股应尽量按当时日期获取。直接使用当前成分股回溯历史会产生幸存者偏差。

---

## 5. 统一预测目标

每只股票在日期 `t` 的未来 5 日收益率：

```text
future_return(t) = close(t + 5) / close(t) - 1
```

默认使用未来 5 日超额收益：

```text
future_excess_return(t)
    = stock_future_return(t)
    - 当日股票池 future_return 的等权平均值
```

同一交易日内，将未来超额收益转换为横截面标签：

```text
rank_pct = percentile_rank(future_excess_return)
label = 2 × rank_pct - 1
```

`label` 位于 `[-1, 1]`，代表股票未来收益在当日股票池中的相对位置。

示例：

```text
未来收益：A=4%，B=1%，C=-2%
收益排名：A > B > C
训练标签：A=1，B=0，C=-1
```

模型学习的是相对选股分数，不是经过校准的真实未来涨幅。

---

## 6. 候选模型

### 6.1 Ridge

```text
角色：线性基线
输入：展开后的 8 日统一特征
作用：检验简单线性关系可以解释多少预测信息
特点：训练快、稳定、易解释
```

### 6.2 Random Forest

```text
角色：传统非线性基线
输入：展开后的 8 日统一特征
作用：检验 Bagging 决策树能否学习非线性特征组合
特点：对特征缩放不敏感，但不显式表达股票间关系
```

### 6.3 LightGBM

```text
角色：强表格模型基线
输入：展开后的 8 日统一特征
作用：提供传统因子预测中具有竞争力的 Boosting 基线
特点：训练和推理较快，适合 CPU
```

当运行环境没有 LightGBM 时，代码会回退到 `HistGradientBoostingRegressor`，并在模型结果中记录实际后端。

### 6.4 LiteRank

```text
角色：轻量级横截面排序模型
输入：展开后的 8 日统一特征 + 交易日分组
训练目标：LightGBM LambdaRank / NDCG
作用：直接学习同一交易日内股票的相对次序
特点：CPU 训练快、支持验证集 Early Stopping、适合输出 Top-K 排名
```

LiteRank 把统一的 `[-1, 1]` 标签映射为 16 档整数相关度，只在验证集上执行 Early Stopping 和预测方向校准，测试集不参与模型选择。LiteRank 是单独模型，不读取其他模型的预测，也不构成模型集成。

### 6.5 MASTER-Lite

```text
角色：高级深度学习模型
输入：股票序列 [N, 8, 18] + 市场序列 [N, 8, 8]
输出：同一预测日内每只股票的 raw_score
```

当前实现保留：

- Market-Guided Gating；
- Intra-Stock Transformer；
- Inter-Stock Transformer；
- Temporal Attention；
- Prediction Head；
- 按交易日联合训练股票横截面；
- 验证集 Early Stopping；
- CPU / CUDA 自动选择；
- 模型权重保存和读取。

本项目使用的特征数量和原始 MASTER 论文不同，因此命名为 `MASTER-Lite`。正式比较时必须用本项目统一数据重新训练，不能直接套用原论文权重。

MASTER-Lite 依赖 PyTorch。LiteRank 依赖 LightGBM；训练 MASTER-Lite 前需安装：

```text
pip install -r requirements-master.txt
```

应根据本机 CPU 或 CUDA 环境优先采用 PyTorch 官方提供的安装方式。

### 6.6 FinSight 通用自研模型预留

当前只预留：

```text
backend/panel/models/custom/
└── __init__.py
```

暂不实现网络结构、Adapter、训练器和消融实验，也不预设其技术路线。

MASTER-Lite 和通用自研模型优于传统基线属于需要验证的研究假设，不能预先作为实验结论。

---

## 7. 统一输出与独立排名

每个模型输出：

```text
date                    预测日期
ts_code                 股票代码
model_name              模型名称
raw_score               模型原始预测分数
rank_pct                模型内部当日百分位
rank_score              映射到 [-1, 1] 的排名分数
rank                    模型内部当日唯一名次
balanced_pick_rank      均衡候选顺序，不覆盖 rank
balance_group           均衡分组，仅候选选择使用
future_return           真实未来收益，仅评价使用
future_excess_return    真实未来超额收益，仅评价使用
```

排名计算：

```text
rank_pct = percentile_rank(raw_score)
rank_score = 2 × rank_pct - 1
rank = descending_order(raw_score, ts_code_tiebreak)
```

统一训练目标后，模型的 `raw_score` 仍可能不同：

```text
LightGBM：     A=0.38，B=0.11，C=-0.20
MASTER-Lite： A=1.72，B=0.43，C=-0.91
```

两者都可以表达 `A > B > C`。因此：

- 保留 `raw_score` 计算 IC；
- 使用模型内部排名计算 RankIC；
- 使用 `rank_pct` 和 `rank_score` 统一展示；
- 不将不同模型的分数相加；
- 不生成多模型融合排名。

### 7.1 均衡候选选择

均衡选择是每个模型排名之后的独立候选层，不修改 `raw_score`、`rank_pct`、`rank_score` 或 `rank`：

```text
行业缓存覆盖率 ≥ 60% 且至少包含 3 个行业
    → 按行业轮转选择

行业缓存不足
    → 按交易所 × 20 日波动率（低 / 中 / 高）轮转选择
```

网页同时显示模型原始名次和均衡候选序号，可以关闭均衡开关直接查看模型 Top-K。该选择层只用于提高候选股票分散度，不属于回测、投资组合优化或交易策略。

### 7.2 在线推理输出

最新行情推理不包含 `future_return` 和 `future_excess_return`，输出：

```text
as_of                  共同预测日期
training_performed     固定为 false
model_summaries        权重时间、第一名股票和推理耗时
rankings               各模型原始 Top-K
balanced_rankings      各模型均衡候选 Top-K
rank_matrix            每只股票对应五个模型的独立 rank
rank_correlation       模型之间的 Spearman 排名相关性
top_k_overlap          模型 Top-K 交集数量和 Jaccard
```

本次在线预测需要等待未来 5 个交易日标签成熟后，才能进行事后 IC、RankIC 和收益评价。

---

## 8. 统一评价指标

### 8.1 预测指标

| 指标 | 作用 |
| --- | --- |
| IC | 每日原始预测与未来收益的 Pearson 相关系数 |
| IC Standard Deviation | 每日 IC 的标准差 |
| ICIR | IC 均值除以 IC 标准差 |
| IC Positive Ratio | IC 大于 0 的交易日占比 |
| RankIC | 每日预测排名与真实收益排名的 Spearman 相关系数 |
| RankIC Standard Deviation | 每日 RankIC 的标准差 |
| RankICIR | RankIC 均值除以 RankIC 标准差 |
| RankIC Positive Ratio | RankIC 大于 0 的交易日占比 |

本项目主要研究横截面股票排序，建议使用 `RankICIR` 作为主要模型选择指标，`RankIC` 作为第二指标。

### 8.2 Top-K 排名指标

| 指标 | 作用 |
| --- | --- |
| Precision@K | 预测 Top-K 与真实 Top-K 的重合比例 |
| NDCG@K | 预测头部顺序与真实头部顺序的一致程度 |
| Top-K Mean Return | 预测 Top-K 的平均未来收益 |
| Bottom-K Mean Return | 预测 Bottom-K 的平均未来收益 |
| Top-Bottom Spread | 预测头部与尾部的收益差 |
| Top-K Hit Rate | Top-K 平均收益大于 0 的日期比例 |
| Top-K Overlap | 相邻预测日 Top-K 集合的 Jaccard 重合度 |
| Ranking Turnover | 相邻预测日共同股票的平均排名百分位变化 |

这里的 Top-K 指标只用于评价模型排序，不执行持仓、成交和资金净值模拟。

### 8.3 工程效率指标

```text
train_seconds       模型训练耗时
inference_seconds   测试集推理耗时
n_train             训练样本数
n_valid             验证样本数
n_test              测试样本数
```

最终比较表按 `RankICIR` 和 `RankIC` 从高到低排序。

---

## 9. 时间切分与防止数据泄漏

```text
Train       拟合缺失值、标准化参数和模型参数
Validation  选择超参数和 Early Stopping
Test        冻结模型后进行最终评价
```

必须满足：

1. 同一个交易日的全部股票只能位于同一个数据集合；
2. 训练日期必须早于验证日期，验证日期必须早于测试日期；
3. 缺失值填充和标准化参数只能由训练集拟合；
4. 验证和测试首日的输入窗口可以读取此前日期，但不能读取未来日期；
5. 所有收益率、均线、波动率和回撤特征都只能向后滚动；
6. 未来收益和 label 只能作为训练目标或评价字段；
7. 测试集不能反复用于超参数选择；
8. 五个模型必须使用测试集的相同有效样本交集；
9. 所有可控随机种子都必须记录；
10. 深度模型正式结果应报告多个随机种子的均值和标准差。

---

## 10. 当前目录

```text
backend/
└── panel/
    ├── __init__.py                         # 初始化 Panel 后端包
    ├── config.py                           # 定义统一特征、模型范围和实验参数
    ├── schemas.py                          # 定义模型比较 API 请求与响应结构
    ├── router.py                           # 提供候选模型、训练和比较 API
    │
    ├── data/
    │   ├── __init__.py                     # 导出统一数据接口
    │   ├── features.py                     # 构建 18 个股票特征和 8 个市场特征
    │   ├── labels.py                       # 构建未来收益、超额收益和横截面标签
    │   ├── splits.py                       # 生成固定时间切分和滚动时间窗口
    │   ├── validation.py                   # 检查字段、数值、重复样本和日期隔离
    │   └── dataset.py                      # 组合特征、标签和 DateSplit
    │
    ├── adapters/
    │   ├── __init__.py                     # 导出 Adapter 接口
    │   ├── base.py                         # 定义 AdaptedData 和 BaseAdapter
    │   ├── sequence.py                     # 构造严格向后看的 8 日序列样本
    │   ├── tabular.py                      # 构造普通表格与按日分组排序输入
    │   └── master.py                       # 构造 MASTER-Lite 股票和市场张量
    │
    ├── models/
    │   ├── __init__.py                     # 导出模型接口和模型工厂
    │   ├── base.py                         # 定义 fit、predict、save、load 接口
    │   ├── registry.py                     # 注册五个模型并标记通用自研模型为预留
    │   ├── ridge.py                        # 实现 Ridge 线性基线
    │   ├── random_forest.py                # 实现 Random Forest 非线性基线
    │   ├── lightgbm.py                     # 实现 LightGBM 和 HistGBM 回退
    │   ├── lite_rank.py                    # 实现轻量 LambdaRank 横截面排序模型
    │   ├── master/
    │   │   ├── __init__.py                 # 导出 MASTER-Lite
    │   │   ├── config.py                   # 定义 MASTER-Lite 超参数
    │   │   └── model.py                    # 实现 MASTER-Lite 网络和训练逻辑
    │   └── custom/
    │       └── __init__.py                 # 自研模型空白预留目录
    │
    ├── training/
    │   ├── __init__.py                     # 导出统一实验入口
    │   ├── reproducibility.py              # 固定 Python、NumPy 和 PyTorch 随机种子
    │   ├── trainer.py                      # 独立训练、预测、评价并保存单模型产物
    │   └── service.py                      # 管理 HTTP 后台模型比较任务
    │
    ├── inference/
    │   ├── __init__.py                     # 导出已训练模型推理接口
    │   ├── engine.py                       # 加载 model/adapter 并只执行 predict
    │   └── service.py                      # 更新行情、生成五模型排名矩阵并持久化
    │
    ├── prediction/
    │   ├── __init__.py                     # 导出预测与排名接口
    │   ├── contract.py                     # 构建并校验统一预测结果
    │   ├── ranking.py                      # 按模型和日期独立生成唯一股票排名
    │   └── selection.py                    # 行业/波动分层均衡候选选择
    │
    ├── evaluation/
    │   ├── __init__.py                     # 导出统一评价接口
    │   ├── ic_metrics.py                   # 计算 IC、ICIR、RankIC 和 RankICIR
    │   ├── ranking_metrics.py              # 计算 Top-K 排名质量与稳定性
    │   ├── efficiency_metrics.py           # 记录训练和推理耗时
    │   ├── comparison.py                   # 生成模型指标对比表
    │   └── report.py                       # 导出 CSV 和 JSON 对比报告
    │
    └── predict/                            # 兼容现有页面的旧 LightGBM 预测入口
        ├── dataset.py                      # 旧版标签与训练数据构造
        ├── features.py                     # 旧版 Alpha 特征构造
        ├── booster.py                      # 旧版 LightGBM 后端
        ├── train.py                        # 旧版单模型训练入口，已移除回测调用
        ├── evaluate.py                     # 旧版 IC 指标兼容函数
        ├── registry.py                     # 旧版模型注册表
        ├── service.py                      # 旧版最新交易日预测服务
        └── universe.py                     # 股票池下载、增量更新与 Parquet 读取

scripts/
└── panel/
    ├── fetch_universe.py                   # 下载股票池日频行情
    ├── fetch_index.py                      # 下载市场指数历史行情
    ├── build_dataset.py                    # 构建并缓存统一数据集
    ├── train_models.py                     # 独立训练五个模型并生成比较报告
    └── train_lgbm.py                       # 保留旧 LightGBM 训练命令兼容性

tests/
└── panel/
    ├── helpers.py                          # 生成不依赖网络的合成股票数据
    ├── test_data.py                        # 测试特征、标签、时间切分和无前视性
    ├── test_live_inference.py              # 验证在线路径加载权重且不调用 fit
    ├── test_adapters.py                    # 测试两类 Adapter 的样本一致性
    ├── test_models_and_evaluation.py       # 测试模型协议、排名和统一评价
    └── test_selection.py                   # 测试行业轮转和统一股票池选择

frontend/
└── views/panel/model_lab.py                # 一键最新预测、五模型排名矩阵和离线维护页
```

---

## 11. API

```text
GET  /models/candidates          查询五个可运行模型和自研模型预留状态
POST /models/compare             后台启动统一模型比较
GET  /models/compare/status      查询模型比较进度与最终指标表
GET  /models/compare/rankings    查询某模型、某测试日的独立股票排名
POST /models/live-predict        更新日线并使用已有权重执行五模型预测
GET  /models/live-predict/status 查询最近一次在线预测及已训练模型状态

GET  /models                     查询旧版已保存模型
POST /models/train               兼容旧版 LightGBM 单模型训练
GET  /models/train/status        查询旧版训练进度
GET  /alpha/daily_picks          查询旧版已部署模型的最新股票排名
```

模型比较请求示例：

```json
{
  "models": ["ridge", "random_forest", "lightgbm", "lite_rank", "master_lite"],
  "max_stocks": 50,
  "lookback": 8,
  "horizon": 5,
  "target": "excess_return",
  "top_k": 10
}
```

排名查询示例：

```text
GET /models/compare/rankings?model_name=lite_rank&date=2026-07-15&top_k=20&balanced=true
```

最新行情预测示例：

```json
POST /models/live-predict
{
  "models": ["ridge", "random_forest", "lightgbm", "lite_rank", "master_lite"],
  "top_k": 10,
  "refresh_data": true
}
```

如果当前环境未安装 PyTorch，四个轻量/传统模型仍可运行，`master_lite` 会在结果的 `errors` 字段中返回明确依赖提示。

---

## 12. 命令行使用

下载部分股票数据：

```text
python scripts/panel/fetch_universe.py --max 50
```

构建统一数据集：

```text
python scripts/panel/build_dataset.py --max-stocks 50
```

只训练四个轻量/传统模型：

```text
python scripts/panel/train_models.py \
    --models ridge random_forest lightgbm lite_rank \
    --max-stocks 50
```

安装 PyTorch 后训练全部五个已实现模型：

```text
python scripts/panel/train_models.py \
    --models ridge random_forest lightgbm lite_rank master_lite \
    --max-stocks 50
```

输出产物：

```text
data_cache/models/panel_comparison/
├── ridge/<run_id>/              Ridge 权重、Adapter、测试预测和 manifest
├── random_forest/<run_id>/      Random Forest 实验产物
├── lightgbm/<run_id>/           LightGBM 实验产物
├── lite_rank/<run_id>/          LiteRank 权重、Adapter、预测和 manifest
├── master_lite/<run_id>/        MASTER-Lite 权重和实验产物
├── live/
│   ├── latest_predictions.parquet  最近一次五模型在线预测
│   └── latest_result.json          排名矩阵、相关性与 Top-K 交集
└── reports/
    ├── model_comparison.csv      模型指标对比表
    ├── model_comparison.json     模型指标对比 JSON
    ├── latest_result.json        前端加载的最近五模型结果
    └── rank_context.parquet      排名均衡展示所需的 20 日波动率
```

---

## 13. 推荐运行顺序

```text
阶段 1：下载 30 至 50 只股票，验证数据完整性
阶段 2：构建统一特征、标签和时间切分
阶段 3：运行 Ridge、Random Forest、LightGBM 和 LiteRank
阶段 4：安装 PyTorch 并小规模调试 MASTER-Lite
阶段 5：确认五个模型的 model、adapter 和 manifest 均已保存
阶段 6：日常只在“最新行情预测”页点击更新并预测
阶段 7：标签成熟后再离线评价 IC、RankIC 和收益指标
阶段 8：模型失效或数据窗口变化时才重新训练
```

当前阶段的最终输出是每个模型各自的最新股票分数、独立排名和跨模型排名比较，不是交易策略或模拟账户结果。

---

## 14. 当前冻结测试结果

数据口径：50 只股票、统一 18 个股票特征和 8 个市场特征、8 日窗口、未来 5 日超额收益排名标签。

```text
Train       2018-01-02 → 2023-12-19（1449 个交易日）
Validation  2023-12-20 → 2025-04-03（310 个交易日）
Test        2025-04-07 → 2026-07-15（310 个交易日）
```

| 模型 | IC | ICIR | RankIC | RankICIR | 训练秒数 | 推理秒数 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LiteRank | 0.0039 | 0.0188 | 0.0129 | 0.0692 | 0.93 | 0.004 |
| LightGBM | -0.0146 | -0.0636 | -0.0020 | -0.0099 | 1.14 | 0.007 |
| Ridge | -0.0175 | -0.0707 | -0.0062 | -0.0286 | 0.08 | 0.005 |
| Random Forest | -0.0278 | -0.1202 | -0.0180 | -0.0805 | 14.61 | 0.153 |
| MASTER-Lite | -0.0456 | -0.2007 | -0.0265 | -0.1101 | 137.79 | 0.548 |

LiteRank 在当前冻结测试集的主排序指标 RankIC 和 RankICIR 上排名第一，但 Top-K 平均超额收益仍为负，因此当前结果只支持“相对排序指标改善”，还不能支持“已经形成可交易策略”的结论。
