"""把统一信息集转换为不同模型所需的输入形状。"""

from backend.panel.adapters.base import AdaptedData, BaseAdapter
from backend.panel.adapters.master import MasterAdapter
from backend.panel.adapters.tabular import RankingTabularAdapter, TabularAdapter

__all__ = [
    "AdaptedData",
    "BaseAdapter",
    "MasterAdapter",
    "RankingTabularAdapter",
    "TabularAdapter",
]
