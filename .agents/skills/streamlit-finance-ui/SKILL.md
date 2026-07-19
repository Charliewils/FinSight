---
name: streamlit-finance-ui
description: Build premium Streamlit dashboards for the AI Investment Research System.
---

# Purpose

This skill defines the UI design language for the entire AI Investment Research project.

Always follow these rules before generating any frontend code.

---

# General Principles

Do NOT change business logic.

Only improve:

- UI
- Layout
- Typography
- Colors
- Components
- User experience

---

# Design Style

Inspired by

- Linear
- Vercel
- Notion
- Bloomberg Terminal
- TradingView

Keywords

- Modern
- Minimal
- Premium
- Professional

---

# Layout

Maximum width

1400px

Use

st.columns()

instead of long vertical pages.

Every page should contain

- Header
- KPI cards
- Charts
- Tables
- Sidebar

Use 8px spacing system.

Section gap

32px

Card gap

24px

---

# Typography

Font

Inter

Title

32px

Subtitle

18px

Body

14–16px

Avoid oversized text.

---

# Colors

Background

#F8FAFC

Card

White

Border

#E5E7EB

Primary

#2563EB

Positive

Green

Negative

Red

Use only one accent color.

---

# Cards

Rounded

16px

Light shadow

Padding

24px

Avoid heavy borders.

---

# Charts

Always use Plotly.

Requirements

- white background
- unified hover
- clean legend
- no chart toolbar
- responsive

Preferred charts

- Candlestick
- Line
- Bar
- Heatmap

---

# Tables

Prefer AG Grid.

Enable

- sorting
- filtering
- pagination

---

# KPI Cards

Every dashboard should begin with KPI cards.

Examples

- Total Return
- Sharpe Ratio
- Max Drawdown
- Win Rate

---

# Icons

Use Lucide icons.

Avoid emoji icons.

---

# Sidebar

Sidebar should contain

- Dashboard
- Stock Screener
- Backtest
- Portfolio
- AI Advisor

---

# Streamlit Components

Prefer

st.metric

st.columns

st.tabs

st.expander

st.container

Avoid

long forms

huge markdown blocks

---

# Never

Never change backend logic.

Never rename APIs.

Never remove existing functionality.

Only improve the frontend.
