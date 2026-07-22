const STOCKS = [
  { id: "tech", code: "300482", name: "澄明科技", sector: "科技", price: 32.8, color: "#d9ae53" },
  { id: "consumer", code: "002468", name: "洄星消费", sector: "消费", price: 18.64, color: "#60c59b" },
  { id: "health", code: "688166", name: "知微医药", sector: "医药", price: 24.16, color: "#cf7f6e" },
  { id: "industry", code: "601721", name: "远阔制造", sector: "制造", price: 14.75, color: "#79a8cf" },
];

const SCENARIOS = [
  { stock: "consumer", title: "热度升温，价格却卡在关口", event: "大家开始期待消费回暖，同类公司的关注度也在上升。", note: "同类公司整体表现不错，但这只股票还没真正越过前面的高点。", clues: [{ icon: "🛍️", label: "行业消息", text: "消费类公司连续两天比大盘更强，板块里不只一只股票在上涨。" }, { icon: "📦", label: "经营线索", text: "渠道观察到，节日前的新品补货比上个月更快。" }, { icon: "👀", label: "观察提醒", text: "价格接近前高，如果买卖热度没有继续上来，冲关也可能失败。" }], privateA: "volume", privateB: "strength", outcome: 0.067, changes: { tech: 0.012, consumer: 0.067, health: -0.006, industry: 0.014 }, explanation: "买卖热度从低位变高，同类公司的表现也变强。单靠消息不能保证上涨，但价格越过前高后，向上的信号更清楚了。" },
  { stock: "industry", title: "成本变高，制造公司开始分化", event: "原材料越来越贵，大家开始比较哪家公司更能扛住成本。", note: "目标股比同类公司弱一点，但买卖热度没有明显下降。", clues: [{ icon: "⛓️", label: "原材料价格", text: "关键原材料已经连续三周涨价，暂时没有松动迹象。" }, { icon: "🏭", label: "公司情况", text: "公司没有提前锁定原材料价格，成本上涨会更快影响利润。" }, { icon: "📉", label: "市场反应", text: "更能提价的同类公司跌得较少，买家已经开始区别对待。" }], privateA: "strength", privateB: "volume", outcome: -0.052, changes: { tech: 0.008, consumer: 0.011, health: 0.006, industry: -0.052 }, explanation: "整个行业都不轻松时，这只股票比同类公司弱的信号更重要。之后价格下探，说明市场更担心它能不能守住利润。" },
  { stock: "health", title: "好消息来了，热度却在降温", event: "医药公司公布了不错的研究进展，开盘时相关股票都走强。", note: "这只股票之前已经涨了一段，今天的买卖热度比最近几天低。", clues: [{ icon: "🧪", label: "消息本身", text: "结果符合大家原本的期待，不是意外的大惊喜。" }, { icon: "📈", label: "此前走势", text: "消息公布前十天，价格已经连续上涨，很多人可能提前买过了。" }, { icon: "🔍", label: "交易线索", text: "开盘冲高后，买卖热度没有继续变高，追买的人不多。" }], privateA: "volume", privateB: "trend", outcome: -0.012, changes: { tech: -0.003, consumer: 0.005, health: -0.012, industry: 0.002 }, explanation: "好消息出现后，买卖热度没有跟上，说明一部分期待已经反映在之前的涨幅里。遇到这种情况，横盘也是完全合理的答案。" },
  { stock: "tech", title: "价格走强，同行有没有一起支持", event: "科技需求变好，科技类股票的买卖明显变多。", note: "目标股站上了最近平均价格，但离此前高点还有一段距离。", clues: [{ icon: "⚙️", label: "产业线索", text: "多家上下游公司都提到订单变好，不是一家公司自己的故事。" }, { icon: "🌊", label: "板块节奏", text: "科技类股票一起走强，说明大家不是只在追这一只热门股。" }, { icon: "🚦", label: "位置提醒", text: "价格虽然超过了平均线，但还要小心短暂冲高后回落。" }], privateA: "trend", privateB: "strength", outcome: 0.043, changes: { tech: 0.043, consumer: -0.004, health: 0.007, industry: 0.009 }, explanation: "价格走到平均线上方，同类公司也一起变强。两个信号同时出现，比只看一天上涨更值得参考。" },
  { stock: "consumer", title: "讨论火热，同行却没跟上", event: "消费题材突然上了热榜，盘中价格上下波动很大。", note: "价格动得很厉害，但同类公司没有一起变强。", clues: [{ icon: "🔥", label: "热度线索", text: "讨论量一下变高，但话题集中在少数概念，没有新的经营消息。" }, { icon: "🧭", label: "同类对比", text: "类似公司涨跌不一，整体没有跟着目标股上涨。" }, { icon: "⏳", label: "时间线", text: "过去两天已经连续拉升，之前买入的人可能想趁机卖掉。" }], privateA: "strength", privateB: "trend", outcome: -0.035, changes: { tech: 0.014, consumer: -0.035, health: 0.004, industry: 0.006 }, explanation: "只有一只股票很热、同类公司没有跟上时，要小心热度来得快去得也快。波动大不代表更容易猜对。" },
  { stock: "industry", title: "订单增加，价格正在试探新高", event: "多个制造环节都说订单变多，大家又开始关注设备更新。", note: "买卖热度在慢慢提高，价格停在最近几个月的高点附近。", clues: [{ icon: "📬", label: "订单信息", text: "产业链不同公司的排产都在改善，不是一条孤立消息。" }, { icon: "🧩", label: "价格信号", text: "价格多次碰到高点都没大跌，每次回落的位置也更高。" }, { icon: "🌱", label: "热度状态", text: "买卖热度慢慢增加，没有突然挤进来一大批短线买家。" }], privateA: "trend", privateB: "volume", outcome: 0.028, changes: { tech: 0.006, consumer: 0.004, health: -0.003, industry: 0.028 }, explanation: "订单变多给了价格一个理由，买卖热度稳定上升又给了它支持。比起突然大涨，慢慢变强的信号往往更可靠。" },
];

const PRICE_PATHS = {
  consumer: [16.2, 16.44, 16.27, 16.58, 16.75, 16.64, 16.92, 17.1, 16.88, 17.34, 17.7, 17.54, 17.86, 18.04, 17.78, 18.08, 18.26, 18.14, 18.39, 18.64],
  industry: [15.8, 15.65, 15.56, 15.71, 15.48, 15.32, 15.46, 15.2, 15.12, 15.3, 15.06, 14.88, 14.96, 14.72, 14.86, 14.69, 14.58, 14.83, 14.7, 14.75],
  health: [21.4, 21.7, 21.94, 22.32, 22.9, 23.32, 23.58, 23.92, 24.28, 24.56, 24.78, 24.6, 24.92, 24.74, 24.5, 24.34, 24.46, 24.2, 24.1, 24.16],
  tech: [29.6, 29.34, 29.78, 29.94, 30.12, 30.04, 30.6, 30.46, 30.82, 31.16, 31.38, 31.04, 31.55, 31.78, 31.56, 31.9, 32.12, 32.36, 32.18, 32.8],
};

const EVIDENCE = {
  volume: {
    label: "交易热度",
    title: "交易热度",
    copy: "这张图表示每天有多少人在买卖。热度变高时，看看价格有没有一起走强，别把一次突然变热当成持续上涨。",
  },
  strength: {
    label: "表现对比",
    title: "和同类公司的表现对比",
    copy: "这张图把目标股票和同类公司放在一起看。如果只有它自己上涨、同类公司没跟上，后续变化通常会更不稳定。",
  },
  trend: {
    label: "价格轨迹",
    title: "价格轨迹",
    copy: "这张图标出价格最近的方向和平均价格线。价格向上不等于现在就该追，先看它离前高还有多远。",
  },
};

const AI_PROFILES = {
  steady: { name: "沈砚", label: "稳健派", description: "只在走势清晰时买入，很少下战书。" },
  momentum: { name: "周既明", label: "趋势派", description: "跟随近期方向，有把握时会主动交锋。" },
  contrarian: { name: "白南枝", label: "逆向派", description: "喜欢反着热度走，擅长制造分歧。" },
};

function cloneScenario(scenario, patch) {
  return { ...scenario, ...patch, changes: { ...scenario.changes, ...(patch.changes || {}) } };
}

function makePack(id, label, caseId, titles, outcomes) {
  return {
    id, label, caseId,
    scenarios: SCENARIOS.map((scenario, index) => {
      const outcome = outcomes[index];
      return cloneScenario(scenario, {
        title: titles[index],
        outcome,
        changes: { [scenario.stock]: outcome },
        note: `${scenario.note} 这是一段${label}中的公开价格记录。`,
      });
    }),
  };
}

const CASE_PACKS = [
  { id: "recovery", label: "复苏期 · 消费回暖", caseId: "CN-2024-041", scenarios: SCENARIOS },
  makePack("swing", "高波动期", "CN-2022-118", ["情绪急转，价格开始来回摆动", "成本压力下，市场更挑剔", "好消息未能稳住热度", "科技回暖，但分歧仍在", "题材很热，跟随者不多", "订单出现，市场先看兑现"], [0.021, -0.071, 0.008, 0.056, -0.062, 0.013]),
  makePack("rotation", "行业轮动期", "CN-2021-306", ["消费转暖，资金是否愿意跟随", "制造走弱，市场寻找防守方向", "医药回升，热度能否持续", "科技接棒，价格先行一步", "消费降温，其他行业更受青睐", "制造回归，订单成为关键线索"], [0.036, -0.024, 0.041, 0.018, -0.011, 0.052]),
];

const MAX_CHALLENGES = 3;
const MAX_DUEL_POINTS = 6;
const STARTING_CASH = 100000;
const LOT_SIZE = 100;

const els = {
  lobbyScreen: document.querySelector("#lobby-screen"), lobbyForm: document.querySelector("#lobby-form"), playerAInput: document.querySelector("#player-a-input"), playerBInput: document.querySelector("#player-b-input"), playerBField: document.querySelector("#player-b-field"), packSelect: document.querySelector("#pack-select"), opponentSelect: document.querySelector("#opponent-select"), aiProfileField: document.querySelector("#ai-profile-field"), aiProfileSelect: document.querySelector("#ai-profile-select"), lobbyHelper: document.querySelector("#lobby-helper"), localRecordList: document.querySelector("#local-record-list"),
  caseId: document.querySelector("#case-id"), playerAName: document.querySelector("#player-a-name"), playerBName: document.querySelector("#player-b-name"),
  roundList: document.querySelector("#round-list"), roundLabel: document.querySelector("#round-label"), phaseLabel: document.querySelector("#phase-label"),
  stockName: document.querySelector("#stock-name"), sectorLabel: document.querySelector("#sector-label"), eventTitle: document.querySelector("#event-title"), eventCopy: document.querySelector("#event-copy"), marketNote: document.querySelector("#market-note"), quotePrice: document.querySelector("#quote-price"), quoteChange: document.querySelector("#quote-change"),
  priceChart: document.querySelector("#price-chart"), strengthChart: document.querySelector("#strength-chart"), clueList: document.querySelector("#clue-list"), marketBoardList: document.querySelector("#market-board-list"), caseTarget: document.querySelector("#case-target"), openTurn: document.querySelector("#open-turn"), actionHeading: document.querySelector("#action-heading"), actionDetail: document.querySelector("#action-detail"),
  turnScreen: document.querySelector("#turn-screen"), turnBadge: document.querySelector("#turn-badge"), turnOverline: document.querySelector("#turn-overline"), backToBoard: document.querySelector("#back-to-board"), decisionForm: document.querySelector("#decision-form"), stockSelect: document.querySelector("#stock-select"), tradeQuantity: document.querySelector("#trade-quantity"), actionHint: document.querySelector("#action-hint"), lockDecision: document.querySelector("#lock-decision"),
  settlementScreen: document.querySelector("#settlement-screen"), settlementTitle: document.querySelector("#settlement-title"), actualOutcome: document.querySelector("#actual-outcome"), revealChart: document.querySelector("#reveal-chart"), settlementComparison: document.querySelector("#settlement-comparison"), settlementExplanation: document.querySelector("#settlement-explanation"), nextRound: document.querySelector("#next-round"),
  finalScreen: document.querySelector("#final-screen"), winnerTitle: document.querySelector("#winner-title"), winnerCopy: document.querySelector("#winner-copy"), finalScoreboard: document.querySelector("#final-scoreboard"), restartGame: document.querySelector("#restart-game"), returnLobby: document.querySelector("#return-lobby"),
  valueA: document.querySelector("#value-a"), valueB: document.querySelector("#value-b"), portfolioA: document.querySelector("#portfolio-a"), portfolioB: document.querySelector("#portfolio-b"), duelA: document.querySelector("#duel-a"), duelB: document.querySelector("#duel-b"),
  duelToggle: document.querySelector("#duel-toggle"), duelHint: document.querySelector("#duel-hint"),
};

let state;

function freshPlayer(name) { return { name, cash: STARTING_CASH, lots: [], predictions: [], decisions: [], duelPoints: 0, challengesLeft: MAX_CHALLENGES }; }
function packById(id) { return CASE_PACKS.find((pack) => pack.id === id) || CASE_PACKS[0]; }
function initialState(options = {}) {
  const pack = packById(options.packId);
  const aiProfile = options.aiProfile || "steady";
  const opponentName = options.mode === "ai" ? `AI · ${AI_PROFILES[aiProfile].name}` : options.playerB || "林见微";
  return { round: 0, turn: 0, decisions: {}, drafts: {}, players: [freshPlayer(options.playerA || "顾临川"), freshPlayer(opponentName)], prices: Object.fromEntries(STOCKS.map((stock) => [stock.id, stock.price])), pack, focusStock: pack.scenarios[0].stock, mode: options.mode || "friend", aiProfile };
}
function formatMoney(value) { return `¥${value.toFixed(2)}`; }
function currentScenario() { return state.pack.scenarios[state.round]; }
function stockById(id) { return STOCKS.find((stock) => stock.id === id); }
function portfolioValue(player) { return player.cash + player.lots.reduce((sum, lot) => sum + lot.units * state.prices[lot.stock], 0); }
function percent(value) { return `${value >= 0 ? "+" : ""}${(value * 100).toFixed(2)}%`; }
function marketPath(stockId) { const basePath = PRICE_PATHS[stockId]; const scale = state.prices[stockId] / basePath.at(-1); return basePath.map((value) => value * scale); }

function renderRoundList() {
  els.roundList.innerHTML = Array.from({ length: state.pack.scenarios.length }, (_, index) => `<li class="${index < state.round ? "done" : index === state.round ? "active" : ""}">回合 ${String(index + 1).padStart(2, "0")}</li>`).join("");
}

function renderPlayers() {
  state.players.forEach((player, index) => {
    const value = portfolioValue(player);
    const labels = player.lots.map((lot) => `${stockById(lot.stock).name} ${lot.units} 股 · ${formatMoney(lot.units * state.prices[lot.stock])}`);
    (index === 0 ? els.valueA : els.valueB).textContent = formatMoney(value);
    (index === 0 ? els.portfolioA : els.portfolioB).textContent = labels.length ? `现金 ${formatMoney(player.cash)} · ${labels.join(" / ")}` : `现金 ${formatMoney(player.cash)}`;
    const duelScore = Math.min(player.duelPoints, MAX_DUEL_POINTS) / MAX_DUEL_POINTS * 10;
    (index === 0 ? els.duelA : els.duelB).textContent = `${player.duelPoints} 枚 · ${duelScore.toFixed(1)} 分`;
  });
  els.playerAName.textContent = state.players[0].name;
  els.playerBName.textContent = state.players[1].name;
}

function drawLineChart(canvas, values, color, reveal = false, future = []) {
  const ctx = canvas.getContext("2d"); const dpr = window.devicePixelRatio || 1; const w = canvas.clientWidth || 960; const h = canvas.clientHeight || 370;
  if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) { canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); }
  ctx.clearRect(0, 0, w, h);
  const all = [...values, ...future]; const min = Math.min(...all) * .98; const max = Math.max(...all) * 1.02; const pad = { left: 16, right: 16, top: 16, bottom: 23 }; const plotW = w - pad.left - pad.right; const plotH = h - pad.top - pad.bottom;
  ctx.strokeStyle = "rgba(23, 61, 58, .14)"; ctx.lineWidth = 1;
  for (let i = 0; i < 4; i += 1) { const y = pad.top + (plotH / 3) * i; ctx.beginPath(); ctx.moveTo(pad.left, y); ctx.lineTo(w - pad.right, y); ctx.stroke(); }
  const point = (value, index, length) => ({ x: pad.left + (plotW * index) / Math.max(length - 1, 1), y: pad.top + ((max - value) / (max - min)) * plotH });
  ctx.beginPath(); values.forEach((value, index) => { const p = point(value, index, values.length + future.length); index ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y); }); ctx.strokeStyle = color; ctx.lineWidth = 2.4; ctx.stroke();
  ctx.fillStyle = color; const last = point(values.at(-1), values.length - 1, values.length + future.length); ctx.beginPath(); ctx.arc(last.x, last.y, 3.4, 0, Math.PI * 2); ctx.fill();
  if (reveal && future.length) { ctx.beginPath(); future.forEach((value, index) => { const p = point(value, values.length + index, values.length + future.length); ctx.lineTo(p.x, p.y); }); ctx.strokeStyle = "#71c79e"; ctx.lineWidth = 2.4; ctx.stroke(); }
  if (!reveal && future.length) { ctx.setLineDash([5, 5]); ctx.beginPath(); ctx.moveTo(last.x, last.y); ctx.lineTo(w - pad.right, last.y); ctx.strokeStyle = "rgba(237,112,92,.72)"; ctx.stroke(); ctx.setLineDash([]); }
  ctx.fillStyle = "rgba(23, 61, 58, .62)"; ctx.font = "10px ui-monospace"; ctx.fillText(max.toFixed(2), pad.left, 11); ctx.fillText(min.toFixed(2), pad.left, h - 6);
}

function drawBars(canvas, values, color) {
  const ctx = canvas.getContext("2d"); const dpr = window.devicePixelRatio || 1; const cssW = canvas.clientWidth || 660; const cssH = canvas.clientHeight || 235;
  if (canvas.width !== Math.round(cssW * dpr) || canvas.height !== Math.round(cssH * dpr)) { canvas.width = Math.round(cssW * dpr); canvas.height = Math.round(cssH * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); }
  ctx.clearRect(0, 0, cssW, cssH); const max = Math.max(...values); const gap = 8; const barW = (cssW - gap * (values.length + 1)) / values.length;
  values.forEach((value, index) => { const height = (value / max) * (cssH - 24); const x = gap + index * (barW + gap); const y = cssH - 16 - height; ctx.fillStyle = index > values.length - 4 ? color : "rgba(23,61,58,.18)"; ctx.fillRect(x, y, barW, height); });
  ctx.fillStyle = "rgba(23, 61, 58, .62)"; ctx.font = "10px ui-monospace"; ctx.fillText("成交量", 8, 11);
}

function drawStrengthChart(canvas, scenario) {
  const values = [0.9, 1.2, .7, 1.42, 1.05, 1.34, 1.22];
  drawLineChart(canvas, values, "#ed705c");
  const ctx = canvas.getContext("2d"); const width = canvas.clientWidth || canvas.width; const height = canvas.clientHeight || canvas.height; ctx.fillStyle = "rgba(23,61,58,.62)"; ctx.font = "10px ui-monospace"; ctx.fillText("目标股票和同类公司的表现对比", 12, height - 7);
}

function renderScenario() {
  const scenario = currentScenario(); const targetStock = stockById(scenario.stock); const stock = stockById(state.focusStock); const path = marketPath(stock.id); const quoteChange = (path.at(-1) - path.at(-2)) / path.at(-2); const focusedTarget = stock.id === targetStock.id;
  els.roundLabel.textContent = `第 ${state.round + 1} / ${state.pack.scenarios.length} 回合`; els.phaseLabel.textContent = "公共线索已展开"; els.caseId.textContent = state.pack.caseId; els.stockName.textContent = `查看中 · ${stock.code} · ${stock.name}`; els.sectorLabel.textContent = `${stock.sector}行业`; els.eventTitle.textContent = focusedTarget ? scenario.title : `${stock.name} 的价格轨迹`; els.eventCopy.textContent = focusedTarget ? scenario.event : "这只股票可自由交易。查看过去走势，再决定是否把它放进你的组合。"; els.marketNote.textContent = focusedTarget ? scenario.note : "案件目标以外的股票不参与本回合猜测，但会按同一段预设行情结算。"; els.quotePrice.textContent = path.at(-1).toFixed(2); els.quoteChange.textContent = percent(quoteChange); els.quoteChange.className = quoteChange >= 0 ? "positive" : "negative"; els.caseTarget.textContent = `案件目标 · ${targetStock.name}`;
  drawLineChart(els.priceChart, path, stock.color, false, futurePrices(stock.id, scenario)); drawStrengthChart(els.strengthChart, scenario); renderRoundList(); renderPlayers(); renderMarketBoard(path);
  els.clueList.innerHTML = scenario.clues.map((clue, index) => `<article class="clue-card clue-${index + 1}"><span class="clue-icon" aria-hidden="true">${clue.icon}</span><div><p>${clue.label}</p><strong>${clue.text}</strong></div></article>`).join("");
  updateActionCopy();
}

function renderMarketBoard() {
  els.marketBoardList.innerHTML = STOCKS.map((stock) => {
    const path = marketPath(stock.id); const change = (path.at(-1) - path.at(-2)) / path.at(-2); const active = stock.id === state.focusStock; const target = stock.id === currentScenario().stock;
    return `<button class="market-stock ${active ? "active" : ""}" data-stock-id="${stock.id}" type="button"><span class="market-stock-title"><i style="background:${stock.color}"></i>${stock.name}${target ? "<em>案件</em>" : ""}</span><strong>${path.at(-1).toFixed(2)}</strong><small class="${change >= 0 ? "positive" : "negative"}">${percent(change)} · 查看走势</small></button>`;
  }).join("");
}

function futurePrices(stockId, scenario) { const base = state.prices[stockId]; const target = scenario.changes[stockId] ?? 0; return [base * (1 + target * .35), base * (1 + target * .7), base * (1 + target)]; }

function updateActionCopy() {
  if (state.mode === "ai" && state.turn === 1) { els.actionHeading.textContent = `${state.players[1].name} 正在整理判断`; els.actionDetail.textContent = "AI 会依据公开价格轨迹和自己的策略完成选择。"; els.openTurn.textContent = "揭开 AI 选择"; return; }
  const letter = state.turn === 0 ? "A" : "B"; const hasDraft = Boolean(state.drafts[state.turn]); els.actionHeading.textContent = `侦探 ${letter} 封存选择`; els.actionDetail.textContent = hasDraft ? "你的选择已暂存。可以继续封存，或先切换股票回看行情。" : state.turn === 0 ? "公共线索已展开。侦探 A 先写下判断，封存后交给对手。" : "侦探 A 已封存。轮到侦探 B 选择，完成后立即结算。"; els.openTurn.textContent = `侦探 ${letter} ${hasDraft ? "继续封存" : "开始封存"}`; }

function openTurn() {
  if (state.mode === "ai" && state.turn === 1) { recordAiDecision(); return; }
  const playerIndex = state.turn; const player = state.players[playerIndex];
  els.turnScreen.classList.remove("hidden"); els.turnBadge.textContent = playerIndex === 0 ? "A" : "B"; els.turnOverline.textContent = `侦探 ${playerIndex === 0 ? "A" : "B"} 封存选择`;
  const draft = state.drafts[playerIndex];
  els.decisionForm.reset();
  els.stockSelect.innerHTML = STOCKS.map((item) => `<option value="${item.id}">${item.code} · ${item.name}</option>`).join(""); els.stockSelect.value = state.focusStock;
  if (draft) {
    els.decisionForm.querySelector(`input[name="forecast"][value="${draft.forecast}"]`).checked = true;
    els.decisionForm.querySelector(`input[name="action"][value="${draft.action}"]`).checked = true;
    els.stockSelect.value = draft.stock;
    els.tradeQuantity.value = draft.quantity;
    els.duelToggle.checked = draft.challenge;
  } else { els.tradeQuantity.value = LOT_SIZE; els.duelToggle.checked = false; }
  refreshDecisionControls(player);
}

function readDraft() {
  const form = new FormData(els.decisionForm);
  return { forecast: form.get("forecast"), action: form.get("action"), stock: form.get("stock"), quantity: Number(form.get("quantity")), challenge: form.get("duel") === "challenge" };
}

function saveDraft() { state.drafts[state.turn] = readDraft(); }

function returnToBoard() {
  saveDraft();
  els.turnScreen.classList.add("hidden");
  renderScenario();
}

function ownedUnits(player, stockId) { return player.lots.filter((lot) => lot.stock === stockId).reduce((sum, lot) => sum + lot.units, 0); }

function tradeError(player, action, stockId, quantity) {
  if (action === "hold") return "";
  if (!Number.isInteger(quantity) || quantity < LOT_SIZE || quantity % LOT_SIZE !== 0) return `请输入不少于 ${LOT_SIZE} 股、且为 ${LOT_SIZE} 股整数倍的数量。`;
  const stock = stockById(stockId);
  if (action === "buy") {
    const cost = stock.price * quantity;
    return player.cash >= cost ? "" : `可用资金不足。买入 ${quantity} 股需要 ${formatMoney(cost)}。`;
  }
  const units = ownedUnits(player, stockId);
  return units >= quantity ? "" : `当前仅持有 ${stock.name} ${units} 股，无法卖出 ${quantity} 股。`;
}

function refreshDecisionControls(player) {
  const action = els.decisionForm.elements.action.value; const stockId = els.stockSelect.value; const price = state.prices[stockId]; const hasMinimumCash = player.cash >= price * LOT_SIZE; const hasLots = player.lots.length > 0;
  const buy = els.decisionForm.querySelector('input[value="buy"]'); const sell = els.decisionForm.querySelector('input[value="sell"]'); buy.disabled = !hasMinimumCash; sell.disabled = !hasLots;
  if (action === "sell" && !hasLots) els.decisionForm.querySelector('input[value="hold"]').checked = true;
  if (action === "buy" && !hasMinimumCash) els.decisionForm.querySelector('input[value="hold"]').checked = true;
  const selected = els.decisionForm.elements.action.value; const quantity = Number(els.tradeQuantity.value); const error = tradeError(player, selected, stockId, quantity);
  els.tradeQuantity.disabled = selected === "hold";
  if (selected === "buy") {
    const cost = Number.isFinite(quantity) ? price * quantity : 0;
    els.actionHint.textContent = error || `将以 ${formatMoney(price)} / 股买入 ${quantity} 股，共 ${formatMoney(cost)}。买入须为 100 股的整数倍。`;
  } else if (selected === "sell") {
    els.actionHint.textContent = error || `将以 ${formatMoney(price)} / 股卖出 ${quantity} 股，预计收回 ${formatMoney(price * quantity)}。`;
  } else els.actionHint.textContent = "持有不会改变现金和股票仓位。";
  els.lockDecision.disabled = Boolean(error);
  els.duelToggle.disabled = player.challengesLeft === 0;
  if (player.challengesLeft === 0) els.duelToggle.checked = false;
  els.duelHint.textContent = player.challengesLeft > 0 ? `本局还有 ${player.challengesLeft} 次下战书。猜测不同且有人下战书时，猜对者获得 1 枚交锋章，最多 6 枚换 10 分。` : "你的下战书已用完，仍可以正常猜走势和操作。";
}

function recordDecision(event) {
  event.preventDefault(); const form = new FormData(els.decisionForm); const player = state.players[state.turn]; const action = form.get("action"); const stock = form.get("stock"); const quantity = action === "hold" ? 0 : Number(form.get("quantity"));
  if (tradeError(player, action, stock, quantity)) { refreshDecisionControls(player); return; }
  state.decisions[state.turn] = { forecast: form.get("forecast"), action, stock, quantity, challenge: form.get("duel") === "challenge" };
  delete state.drafts[state.turn];
  els.turnScreen.classList.add("hidden");
  if (state.turn === 0) { state.turn = 1; updateActionCopy(); } else { settleRound(); }
}

function momentumForecast() {
  const path = marketPath(currentScenario().stock); const move = (path.at(-1) - path.at(-5)) / path.at(-5);
  return move > .018 ? "up" : move < -.018 ? "down" : "flat";
}

function recordAiDecision() {
  const profile = state.aiProfile; const momentum = momentumForecast(); const forecast = profile === "contrarian" ? (momentum === "up" ? "down" : momentum === "down" ? "up" : "flat") : momentum;
  const player = state.players[1]; const stock = currentScenario().stock; const action = forecast === "up" && player.cash >= state.prices[stock] * LOT_SIZE ? "buy" : "hold";
  state.decisions[1] = { forecast, action, stock, quantity: action === "buy" ? LOT_SIZE : 0, challenge: profile === "momentum" && forecast !== "flat" && player.challengesLeft > 0 };
  settleRound();
}

function executeAction(player, decision) {
  const quantity = decision.quantity || 0; const price = state.prices[decision.stock];
  if (tradeError(player, decision.action, decision.stock, quantity)) return;
  if (decision.action === "buy") { player.cash -= price * quantity; player.lots.push({ stock: decision.stock, units: quantity }); }
  if (decision.action === "sell") {
    let remaining = quantity;
    player.lots = player.lots.flatMap((lot) => {
      if (lot.stock !== decision.stock || remaining === 0) return [lot];
      const sold = Math.min(lot.units, remaining); remaining -= sold;
      return lot.units === sold ? [] : [{ ...lot, units: lot.units - sold }];
    });
    player.cash += price * quantity;
  }
}

function outcomeLabel(returnValue) { return returnValue > .015 ? "上涨" : returnValue < -.015 ? "下跌" : "震荡"; }
function forecastValue(label) { return label === "up" ? "上涨" : label === "down" ? "下跌" : "震荡"; }

function resolveDuel(actual) {
  const [first, second] = state.players;
  const [firstDecision, secondDecision] = [state.decisions[0], state.decisions[1]];
  const predictionsDiffer = firstDecision.forecast !== secondDecision.forecast;
  const challengers = [firstDecision, secondDecision].filter((decision) => decision.challenge);
  if (!predictionsDiffer || challengers.length === 0) {
    return { active: false, summary: challengers.length ? "观点相同，挑战章已归还。" : "本回合没有发起交锋。" };
  }

  [0, 1].forEach((index) => {
    if (state.decisions[index].challenge) state.players[index].challengesLeft -= 1;
  });
  const winnerIndex = [firstDecision, secondDecision].findIndex((decision) => forecastValue(decision.forecast) === actual);
  if (winnerIndex < 0) return { active: true, summary: "两位侦探都没猜中，交锋章无人获得。" };
  state.players[winnerIndex].duelPoints += 1;
  return { active: true, winnerIndex, summary: `侦探 ${winnerIndex === 0 ? "A" : "B"} 猜中走势，获得 1 枚交锋章。` };
}

function settleRound() {
  const scenario = currentScenario(); const targetStock = stockById(scenario.stock); const actual = outcomeLabel(scenario.outcome);
  const revealPath = marketPath(targetStock.id); const revealFuture = futurePrices(targetStock.id, scenario);
  state.players.forEach((player, index) => { const decision = state.decisions[index]; executeAction(player, decision); const correct = forecastValue(decision.forecast) === actual; player.predictions.push(correct); player.decisions.push({ ...decision, correct }); });
  const duel = resolveDuel(actual);
  Object.entries(scenario.changes).forEach(([id, change]) => { state.prices[id] *= 1 + change; });
  renderPlayers(); els.phaseLabel.textContent = "走势已揭示"; els.settlementScreen.classList.remove("hidden"); els.settlementTitle.textContent = `${targetStock.name} 后续走势已揭示`; els.actualOutcome.textContent = `${actual} ${percent(scenario.outcome)}`; els.actualOutcome.className = `outcome-badge ${scenario.outcome >= 0 ? "positive" : "negative"}`; drawLineChart(els.revealChart, revealPath, targetStock.color, true, revealFuture);
  els.settlementComparison.innerHTML = `${state.players.map((player, index) => { const decision = player.decisions.at(-1); const actionLabel = decision.action === "buy" ? "买入" : decision.action === "sell" ? "卖出" : "持有"; const tradeLabel = decision.action === "hold" ? "不调整仓位" : `${stockById(decision.stock).name} ${decision.quantity} 股`; return `<div class="comparison-row"><span>侦探 ${index === 0 ? "A" : "B"} · 猜 ${forecastValue(decision.forecast)}</span><strong class="${decision.correct ? "correct" : "wrong"}">${decision.correct ? "猜中了" : "没猜中"}</strong></div><div class="comparison-row"><span>账户操作</span><strong>${actionLabel} · ${tradeLabel}</strong></div>`; }).join("")}<div class="duel-result ${duel.active ? "active" : ""}"><span>观点交锋</span><strong>${duel.summary}</strong></div>`;
  els.settlementExplanation.textContent = scenario.explanation; els.nextRound.textContent = state.round === 5 ? "查看结案报告" : "进入下一回合";
}

function finalScore(player) {
  const returnRate = (portfolioValue(player) - STARTING_CASH) / STARTING_CASH; const returnScore = Math.max(0, Math.min(65, ((returnRate + .15) / .30) * 65)); const accuracy = player.predictions.filter(Boolean).length / state.pack.scenarios.length; const accuracyScore = accuracy * 25; const duelScore = Math.min(player.duelPoints, MAX_DUEL_POINTS) / MAX_DUEL_POINTS * 10;
  return { total: returnScore + accuracyScore + duelScore, returnRate, returnScore, accuracy, accuracyScore, duelScore, value: portfolioValue(player) };
}

function nextRound() {
  els.settlementScreen.classList.add("hidden");
  if (state.round === state.pack.scenarios.length - 1) { showFinal(); return; }
  state.round += 1; state.turn = 0; state.decisions = {}; state.drafts = {}; state.focusStock = currentScenario().stock; renderScenario();
}

function showFinal() {
  const scores = state.players.map(finalScore); const winnerIndex = scores[0].total === scores[1].total ? scores[0].value >= scores[1].value ? 0 : 1 : scores[0].total > scores[1].total ? 0 : 1; const winner = state.players[winnerIndex];
  els.finalScreen.classList.remove("hidden"); els.winnerTitle.textContent = `侦探 ${winnerIndex === 0 ? "A" : "B"} 获胜`; els.winnerCopy.textContent = `${winner.name} 在账户表现、猜中次数和正面交锋的综合成绩中领先。`;
  els.finalScoreboard.innerHTML = state.players.map((player, index) => { const score = scores[index]; return `<article class="score-card ${index === winnerIndex ? "winner" : ""}"><p>侦探 ${index === 0 ? "A" : "B"}</p><h3>${player.name}</h3><strong class="score-main">${score.total.toFixed(1)} 分</strong><div class="score-details"><span>期末资产 ${formatMoney(score.value)}</span><span>收益率 ${percent(score.returnRate)}</span><span>账户分 ${score.returnScore.toFixed(1)} / 65</span><span>猜中分 ${score.accuracyScore.toFixed(1)} / 25</span><span>交锋分 ${score.duelScore.toFixed(1)} / 10</span></div></article>`; }).join("");
  saveLocalRecords(scores);
}

function localRecords() {
  try { return JSON.parse(window.localStorage.getItem("market-detective-records") || "[]"); } catch { return []; }
}

function renderLocalRecords() {
  const records = localRecords().sort((first, second) => second.score - first.score).slice(0, 5);
  els.localRecordList.innerHTML = records.length ? records.map((record, index) => `<li><span>${index + 1}. ${record.name}</span><strong>${record.score.toFixed(1)} 分</strong><small>${record.pack}</small></li>`).join("") : "<li class=\"empty-record\">完成一局后，这里会留下本机纪录。</li>";
}

function saveLocalRecords(scores) {
  const records = [...localRecords(), ...state.players.map((player, index) => ({ name: player.name, score: scores[index].total, pack: state.pack.label }))].sort((first, second) => second.score - first.score).slice(0, 20);
  try { window.localStorage.setItem("market-detective-records", JSON.stringify(records)); } catch { /* Browsers that block local storage can still play normally. */ }
}

function syncLobbyFields() {
  const ai = els.opponentSelect.value === "ai"; const profile = AI_PROFILES[els.aiProfileSelect.value];
  els.playerBField.classList.toggle("hidden", ai); els.aiProfileField.classList.toggle("hidden", !ai);
  els.playerBInput.required = !ai; els.lobbyHelper.textContent = ai ? `AI 对手是${profile.label}，${profile.description}` : "同屏模式公开所有线索，双方依次封存选择。";
}

function showLobby() {
  els.lobbyScreen.classList.remove("hidden"); renderLocalRecords(); syncLobbyFields();
}

function startGame(options) {
  state = initialState(options); els.finalScreen.classList.add("hidden"); els.lobbyScreen.classList.add("hidden"); renderScenario();
}

function beginFromLobby(event) {
  event.preventDefault(); const form = new FormData(els.lobbyForm); const mode = form.get("opponent");
  startGame({ playerA: form.get("playerA").trim(), playerB: form.get("playerB").trim(), packId: form.get("pack"), mode, aiProfile: form.get("aiProfile") });
}

els.openTurn.addEventListener("click", openTurn);
function syncDecisionForm() { refreshDecisionControls(state.players[state.turn]); saveDraft(); }
els.decisionForm.addEventListener("input", syncDecisionForm);
els.decisionForm.addEventListener("change", syncDecisionForm);
els.decisionForm.addEventListener("submit", recordDecision);
els.backToBoard.addEventListener("click", returnToBoard);
els.nextRound.addEventListener("click", nextRound);
els.restartGame.addEventListener("click", () => startGame({ playerA: state.players[0].name, playerB: state.players[1].name.replace("AI · ", ""), packId: state.pack.id, mode: state.mode, aiProfile: state.aiProfile }));
els.returnLobby.addEventListener("click", () => { els.finalScreen.classList.add("hidden"); showLobby(); });
els.lobbyForm.addEventListener("submit", beginFromLobby);
els.opponentSelect.addEventListener("change", syncLobbyFields);
els.aiProfileSelect.addEventListener("change", syncLobbyFields);
els.marketBoardList.addEventListener("click", (event) => { const card = event.target.closest("[data-stock-id]"); if (!card) return; state.focusStock = card.dataset.stockId; renderScenario(); });
window.addEventListener("resize", () => { if (state && !els.settlementScreen.classList.contains("hidden")) return; if (state) renderScenario(); });

els.packSelect.innerHTML = CASE_PACKS.map((pack) => `<option value="${pack.id}">${pack.label}</option>`).join("");
state = initialState(); renderScenario(); showLobby();
