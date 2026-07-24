"""投资术语大白话词典（结构化，供 Agent 工具调用）。"""
from __future__ import annotations

from difflib import get_close_matches

TERMS: dict[str, dict] = {
    "alpha": {
        "aliases": ["α", "超额收益", "阿尔法"],
        "plain_zh": "简单说，就是模型觉得这只股票「比大盘更值得买」的程度。分数越高，相对吸引力越强。",
        "one_liner": "相对市场的超额吸引力打分。",
        "example": "今天 Alpha 榜第一，不代表一定涨，只说明模型在当日截面里更看好它。",
        "misconception": "Alpha 高 ≠ 稳赚；它是相对排序信号，不是绝对收益承诺。",
    },
    "ic": {
        "aliases": ["信息系数", "Information Coefficient"],
        "plain_zh": "简单说，就是模型分数和后面真实涨跌，方向对得上吗。越接近 1 越好，接近 0 说明几乎没预测力。",
        "one_liner": "预测分数和真实收益的相关性。",
        "example": "IC=0.05 表示有微弱正预测力；长期稳定为正才有用。",
        "misconception": "单日 IC 波动很大，不能只看一天。",
    },
    "rankic": {
        "aliases": ["Rank IC", "秩相关", "Spearman IC"],
        "plain_zh": "简单说，就是看「排名」准不准：模型排出的先后顺序，和后面谁涨得好的顺序是否一致。",
        "one_liner": "排名预测准不准。",
        "example": "模型把 A 排第一、B 第二，后面也差不多这个顺序涨，RankIC 就高。",
        "misconception": "RankIC 高不等于一定赚钱，只说明排序能力强。",
    },
    "var": {
        "aliases": ["VaR", "风险价值", "Value at Risk"],
        "plain_zh": "简单说，就是在正常市况下，未来一天组合大概最多可能亏多少（按某个置信度）。",
        "one_liner": "给定置信度下的潜在亏损上限估计。",
        "example": "95% VaR=2% 大致表示：100 个交易日里，大约有 5 天亏损可能超过 2%。",
        "misconception": "VaR 不是最大可能亏损，极端行情可能远超 VaR。",
    },
    "cvar": {
        "aliases": ["CVaR", "ES", "期望亏空", "条件风险价值"],
        "plain_zh": "简单说，就是「一旦亏得比 VaR 还惨」时，平均会惨到什么程度。比 VaR 更关注尾部。",
        "one_liner": "超过 VaR 之后的平均损失。",
        "example": "同样 95% 下，CVaR 通常大于 VaR，因为它看的是更坏的那些天。",
        "misconception": "CVaR 低不代表没有黑天鹅，只是尾部平均损失估计更小。",
    },
    "sharpe": {
        "aliases": ["夏普", "夏普比率", "Sharpe Ratio"],
        "plain_zh": "简单说，就是每一份波动，换来了多少超额回报。越高表示「性价比」越好。",
        "one_liner": "收益相对波动的性价比。",
        "example": "年化夏普 1.0 通常好于 0.3，但也要看样本期和回撤。",
        "misconception": "夏普不看极端回撤形态，高夏普仍可能有尖刺回撤。",
    },
    "max_drawdown": {
        "aliases": ["最大回撤", "MDD", "drawdown"],
        "plain_zh": "简单说，就是净值从最高点摔到最低点，中间最多跌了多少。反映「最疼的一段」。",
        "one_liner": "历史净值从峰到谷的最大跌幅。",
        "example": "最大回撤 15% 表示曾经从高点亏掉过约一成半。",
        "misconception": "历史最大回撤不能保证未来不会更大。",
    },
    "pred_return_5d": {
        "aliases": ["5日预期收益", "预测收益", "伪收益"],
        "plain_zh": "在本系统里，它是把模型分数映射成约 ±3% 的展示值，方便阅读，不是模型直接吐出的真实收益预测。",
        "one_liner": "展示用的分位映射伪收益，不是保证收益。",
        "example": "榜上显示 +2.1%，应理解为「截面分位偏高」，不要当成必涨 2.1%。",
        "misconception": "绝对不能把它当成下单目标价或确定收益。",
    },
    "confidence": {
        "aliases": ["把握度", "置信度"],
        "plain_zh": "简单说，就是这只股票的分数在当日横截面里有多「突出」。越突出，把握度展示越高。",
        "one_liner": "信号在当日截面中的相对突出程度。",
        "example": "把握度 0.9 表示相对同日其他股票更醒目，不代表事件确定发生。",
        "misconception": "把握度不是胜率，也不是概率校准后的真实概率。",
    },
    "stockmixer": {
        "aliases": ["StockMixer"],
        "plain_zh": "一种把多只股票信息混着学的深度学习选股模型，本系统里可作为可部署推理引擎之一。",
        "one_liner": "深度学习选股模型（可部署）。",
        "example": "在模型对比页可以和 LightGBM、LSTM 等看 IC / RankIC。",
        "misconception": "更复杂不等于一定更强，要以样本外指标为准。",
    },
    "lightgbm": {
        "aliases": ["LGBM", "LightGBM"],
        "plain_zh": "一种很快的树模型，擅长表格特征选股，是很多量化基线的默认选择。",
        "one_liner": "高效梯度提升树模型。",
        "example": "本系统常用它做可解释的截面打分基线。",
        "misconception": "树模型强也不等于能直接实盘，还要看换手、成本和稳定性。",
    },
    "shapley": {
        "aliases": ["Shapley", "风险贡献", "夏普利"],
        "plain_zh": "简单说，就是把组合总风险「公平地」分摊到每只持仓：谁更拖累波动，谁贡献更大。",
        "one_liner": "持仓对组合风险的分摊贡献。",
        "example": "某股权重不大但 Shapley 很高，说明它很「闹腾」，在放大组合波动。",
        "misconception": "风险贡献高不等于这只股票一定跌，只说明波动贡献大。",
    },
    "beta": {
        "aliases": ["β", "贝塔"],
        "plain_zh": "简单说，就是这只股票跟大盘同涨同跌的敏感度。β>1 通常更大起大落。",
        "one_liner": "相对大盘的波动敏感度。",
        "example": "β=1.2 表示大盘涨 1% 时，它理论上大约动 1.2%。",
        "misconception": "β 会随估计窗口变化，不是永恒常数。",
    },
}


def _norm(text: str) -> str:
    return "".join(ch for ch in text.lower().strip() if ch.isalnum() or ch in "._+-")


def _index() -> dict[str, str]:
    idx: dict[str, str] = {}
    for key, meta in TERMS.items():
        idx[_norm(key)] = key
        for alias in meta.get("aliases") or []:
            idx[_norm(str(alias))] = key
    return idx


_INDEX = _index()


def lookup_term(query: str) -> dict | None:
    """按术语名或别名查找；支持轻微模糊匹配。"""
    q = (query or "").strip()
    if not q:
        return None
    key = _INDEX.get(_norm(q))
    if key is None:
        # 句子里夹带术语：取最长别名命中
        hits = [k for alias, k in _INDEX.items() if alias and alias in _norm(q)]
        if hits:
            key = max(hits, key=lambda k: len(k))
        else:
            close = get_close_matches(_norm(q), list(_INDEX), n=1, cutoff=0.72)
            key = _INDEX.get(close[0]) if close else None
    if not key:
        return None
    meta = TERMS[key]
    return {
        "term": key,
        "aliases": meta.get("aliases") or [],
        "plain_zh": meta["plain_zh"],
        "one_liner": meta["one_liner"],
        "example": meta["example"],
        "misconception": meta["misconception"],
        "source": "FinSight Glossary",
    }


def list_terms() -> list[str]:
    return sorted(TERMS)
