"""Small runtime i18n helpers for the Streamlit frontend."""
from __future__ import annotations

import streamlit as st


LANGUAGE_LABELS = {
    "zh": "中文",
    "en": "English",
}


# Market feeds provide Chinese proper names even when the interface is in
# English.  Keep the feed itself unchanged and translate only at the
# presentation boundary, so Chinese remains the canonical value for filtering
# and API consumers.
_MARKET_LABELS = {
    # Indices
    "上证指数": "Shanghai Composite",
    "深证成指": "Shenzhen Component",
    "沪深300": "CSI 300",
    "创业板指": "ChiNext",
    "科创50": "STAR 50",
    "上证50": "SSE 50",
    "中证500": "CSI 500",
    "中证1000": "CSI 1000",
    "北证50": "Beijing 50",
    # Eastmoney industry board names
    "半导体": "Semiconductors",
    "保险": "Insurance",
    "包装材料": "Packaging Materials",
    "玻璃玻纤": "Glass & Fiberglass",
    "煤炭行业": "Coal",
    "采掘行业": "Mining",
    "船舶制造": "Shipbuilding",
    "电池": "Batteries",
    "电机": "Electric Motors",
    "电力行业": "Power Utilities",
    "电网设备": "Grid Equipment",
    "电子化学品": "Electronic Chemicals",
    "电子元件": "Electronic Components",
    "电源设备": "Power Equipment",
    "房地产开发": "Property Development",
    "房地产服务": "Property Services",
    "多元金融": "Diversified Financials",
    "风电设备": "Wind Power Equipment",
    "非金属材料": "Non-metallic Materials",
    "纺织服装": "Textiles & Apparel",
    "工程建设": "Engineering & Construction",
    "工程咨询服务": "Engineering Consulting",
    "公用事业": "Public Utilities",
    "贵金属": "Precious Metals",
    "光伏设备": "Solar Equipment",
    "航天航空": "Aerospace & Aviation",
    "航运港口": "Shipping & Ports",
    "化肥行业": "Fertilizers",
    "化纤行业": "Chemical Fibers",
    "化学制品": "Chemical Products",
    "化学制药": "Chemical Pharmaceuticals",
    "化学原料": "Chemical Raw Materials",
    "环保行业": "Environmental Services",
    "互联网服务": "Internet Services",
    "化工行业": "Chemicals",
    "家用电器": "Home Appliances",
    "家居用品": "Home Furnishings",
    "家用轻工": "Household Goods",
    "交运设备": "Transportation Equipment",
    "教育": "Education",
    "计算机设备": "Computer Equipment",
    "建筑材料": "Construction Materials",
    "建筑装饰": "Construction & Decoration",
    "交通运输": "Transportation",
    "酒店餐饮": "Hotels & Restaurants",
    "金融行业": "Financial Services",
    "金属新材料": "Advanced Metals",
    "美容护理": "Beauty Care",
    "旅游酒店": "Travel & Hotels",
    "贸易行业": "Trading",
    "农牧饲渔": "Agriculture, Forestry & Fishery",
    "农药兽药": "Agrochemicals & Veterinary Drugs",
    "汽车零部件": "Auto Parts",
    "汽车服务": "Auto Services",
    "汽车整车": "Automobiles",
    "燃气": "Gas Utilities",
    "软件开发": "Software Development",
    "商业百货": "Department Stores",
    "生物制品": "Biological Products",
    "食品饮料": "Food & Beverages",
    "石油行业": "Oil & Gas",
    "石油加工贸易": "Oil Refining & Trading",
    "水泥建材": "Cement & Building Materials",
    "塑料制品": "Plastic Products",
    "通信服务": "Telecom Services",
    "通信设备": "Telecom Equipment",
    "通用设备": "General Equipment",
    "专业服务": "Professional Services",
    "铁路公路": "Railways & Highways",
    "文化传媒": "Media & Entertainment",
    "物流行业": "Logistics",
    "医疗服务": "Healthcare Services",
    "医疗器械": "Medical Devices",
    "医药商业": "Pharmaceutical Distribution",
    "有色金属": "Non-ferrous Metals",
    "小金属": "Minor Metals",
    "钢铁行业": "Steel",
    "银行": "Banks",
    "游戏": "Gaming",
    "证券": "Securities",
    "专用设备": "Specialized Equipment",
    "装修建材": "Home Improvement Materials",
    "综合行业": "Diversified Industries",
    "能源金属": "Energy Metals",
    "中药": "Traditional Chinese Medicine",
    "珠宝首饰": "Jewelry",
    "消费电子": "Consumer Electronics",
    "仪器仪表": "Instruments & Meters",
    "橡胶制品": "Rubber Products",
    "航空机场": "Airports",
    "民航机场": "Airports",
    "酿酒行业": "Alcoholic Beverages",
    "白酒": "Baijiu",
    "啤酒": "Beer",
    "食品加工": "Food Processing",
    "系统": "System",
    "财经": "Finance",
    "东方财富": "Eastmoney",
    "东方财富公开行情 / 财经资讯": "Eastmoney public quotes / financial news",
}


def language() -> str:
    """Return the active UI language, defaulting to Simplified Chinese."""
    value = st.session_state.get("_fs_language", "zh")
    return value if value in LANGUAGE_LABELS else "zh"


def is_english() -> bool:
    return language() == "en"


def tr(zh: str, en: str) -> str:
    """Choose a translated UI string at render time."""
    return en if is_english() else zh


def market_label(value: object) -> str:
    """Localise a market-feed label while preserving unknown proper names."""
    text = str(value or "").strip()
    if not is_english() or not text:
        return text
    return _MARKET_LABELS.get(text, text)
