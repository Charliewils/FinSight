"""组合风险指标：VaR/CVaR（参数法/历史模拟/蒙特卡洛）、波动率、最大回撤。

约定：VaR/CVaR 以正数表示损失比例（占组合净值），日度口径。
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from backend.config import MC_N_SIMULATIONS, TRADING_DAYS_PER_YEAR


def portfolio_returns(returns: pd.DataFrame, weights: np.ndarray) -> pd.Series:
    return pd.Series(returns.values @ weights, index=returns.index, name="portfolio")


# ---------------------------------------------------------------------------
# VaR / CVaR
# ---------------------------------------------------------------------------

def var_cvar_parametric(mu: float, sigma: float, confidence: float) -> tuple[float, float]:
    """参数法（正态假设）。VaR_c = -(μ + σ Φ^{-1}(1-c))；
    CVaR_c = -(μ - σ φ(z)/(1-c))，z = Φ^{-1}(1-c)。"""
    z = stats.norm.ppf(1 - confidence)
    var = -(mu + sigma * z)
    cvar = -(mu - sigma * stats.norm.pdf(z) / (1 - confidence))
    return max(var, 0.0), max(cvar, 0.0)


def var_cvar_historical(port_rets: pd.Series, confidence: float) -> tuple[float, float]:
    """历史模拟法：经验分位数 VaR，分位以下平均损失为 CVaR。"""
    q = np.quantile(port_rets, 1 - confidence)
    tail = port_rets[port_rets <= q]
    cvar = -tail.mean() if len(tail) > 0 else -q
    return max(-q, 0.0), max(float(cvar), 0.0)


def var_cvar_monte_carlo(returns: pd.DataFrame, weights: np.ndarray,
                         cov: pd.DataFrame, confidence: float,
                         n_sim: int = MC_N_SIMULATIONS,
                         seed: int = 42) -> tuple[float, float]:
    """蒙特卡洛法：多元正态模拟资产日收益，聚合为组合收益后取经验分位。"""
    rng = np.random.default_rng(seed)
    mu = returns.mean().values
    sims = rng.multivariate_normal(mu, cov.values, size=n_sim, method="cholesky")
    port = sims @ weights
    q = np.quantile(port, 1 - confidence)
    tail = port[port <= q]
    cvar = -tail.mean() if len(tail) > 0 else -q
    return max(-q, 0.0), max(float(cvar), 0.0)


def compute_var_cvar_all(returns: pd.DataFrame, weights: np.ndarray,
                         cov: pd.DataFrame,
                         confidences: tuple[float, ...] = (0.95, 0.99)) -> dict:
    """三种方法 × 多置信度 的 VaR/CVaR 汇总。"""
    port = portfolio_returns(returns, weights)
    mu = float(port.mean())
    sigma = float(np.sqrt(weights @ cov.values @ weights))
    out = {}
    for c in confidences:
        key = f"{int(c * 100)}"
        v_p, cv_p = var_cvar_parametric(mu, sigma, c)
        v_h, cv_h = var_cvar_historical(port, c)
        v_m, cv_m = var_cvar_monte_carlo(returns, weights, cov, c)
        out[key] = {
            "parametric": {"var": v_p, "cvar": cv_p},
            "historical": {"var": v_h, "cvar": cv_h},
            "monte_carlo": {"var": v_m, "cvar": cv_m},
        }
    return out


# ---------------------------------------------------------------------------
# 其他指标
# ---------------------------------------------------------------------------

def annualized_volatility(sigma_daily: float) -> float:
    return sigma_daily * np.sqrt(TRADING_DAYS_PER_YEAR)


def max_drawdown(port_rets: pd.Series) -> tuple[float, pd.Series]:
    """返回 (最大回撤, 回撤序列)，回撤为正数比例。"""
    nav = (1 + port_rets).cumprod()
    peak = nav.cummax()
    drawdown = 1 - nav / peak
    return float(drawdown.max()), drawdown


def summary_metrics(returns: pd.DataFrame, weights: np.ndarray,
                    cov: pd.DataFrame) -> dict:
    port = portfolio_returns(returns, weights)
    sigma_daily = float(np.sqrt(weights @ cov.values @ weights))
    mdd, drawdown = max_drawdown(port)
    ann_ret = float(port.mean() * TRADING_DAYS_PER_YEAR)
    ann_vol = annualized_volatility(sigma_daily)
    sharpe = ann_ret / ann_vol if ann_vol > 0 else 0.0
    return {
        "daily_volatility": sigma_daily,
        "annualized_volatility": ann_vol,
        "annualized_return": ann_ret,
        "sharpe": sharpe,
        "max_drawdown": mdd,
        "drawdown_series": drawdown,
        "portfolio_returns": port,
    }
