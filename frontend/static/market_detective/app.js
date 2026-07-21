const STOCKS = [
  { id: "tech", code: "300482", name: "澄明科技", sector: "科技", price: 32.8, color: "#d9ae53" },
  { id: "consumer", code: "002468", name: "洄星消费", sector: "消费", price: 18.64, color: "#60c59b" },
  { id: "health", code: "688166", name: "知微医药", sector: "医药", price: 24.16, color: "#cf7f6e" },
  { id: "industry", code: "601721", name: "远阔制造", sector: "制造", price: 14.75, color: "#79a8cf" },
];

const SCENARIOS = [
  { stock: "consumer", title: "量价背离，市场在等待方向确认", event: "消费刺激政策预期升温，市场正在重新评估可选消费板块。", note: "同期行业指数强于沪深市场，但个股尚未完成突破。", clues: [{ icon: "🛍️", label: "行业消息", text: "可选消费指数连续两日跑赢大盘，板块内已有多只股票同步走强。" }, { icon: "📦", label: "经营线索", text: "渠道调研显示，节假日前的新品补货节奏较上月加快。" }, { icon: "👀", label: "观察提醒", text: "股价接近前期高点，若没有持续放量，突破也可能失败。" }], privateA: "volume", privateB: "strength", outcome: 0.067, changes: { tech: 0.012, consumer: 0.067, health: -0.006, industry: 0.014 }, explanation: "成交量在低位放大，且消费行业指数同步走强。政策预期并不保证上涨，但当价格突破前高后，趋势确认度随之提高。" },
  { stock: "industry", title: "成本上行，制造企业的分化开始显现", event: "上游原材料报价连续走高，市场开始关注制造企业的成本传导能力。", note: "目标股跑输行业指数，但其成交量没有明显萎缩。", clues: [{ icon: "⛓️", label: "上游价格", text: "核心原材料现货报价连续三周上行，短期内尚未出现松动。" }, { icon: "🏭", label: "公司情况", text: "公司此前没有披露长期锁价安排，成本端弹性可能偏弱。" }, { icon: "📉", label: "市场反应", text: "同行业中具备议价能力的公司跌幅较小，资金开始主动分化。" }], privateA: "strength", privateB: "volume", outcome: -0.052, changes: { tech: 0.008, consumer: 0.011, health: 0.006, industry: -0.052 }, explanation: "行业整体承压时，个股相对强弱并不能完全抵消成本风险。后续价格下探说明市场更在意利润率，而非短期的成交活跃。" },
  { stock: "health", title: "高位缩量，利好是否已经被提前计价", event: "创新药领域披露积极临床进展，相关板块开盘走强。", note: "目标股此前已连续上涨，当前换手率低于五日均值。", clues: [{ icon: "🧪", label: "事件本身", text: "临床进展符合市场此前预期，并非超出预期的重大结果。" }, { icon: "📈", label: "此前走势", text: "目标股在公告前十个交易日已累计上涨，市场可能提前交易了部分利好。" }, { icon: "🔍", label: "交易线索", text: "开盘冲高后成交没有继续放大，短线买盘的持续性需要观察。" }], privateA: "volume", privateB: "trend", outcome: -0.012, changes: { tech: -0.003, consumer: 0.005, health: -0.012, industry: 0.002 }, explanation: "好消息出现后没有形成持续放量，说明部分预期可能已经体现在此前涨幅中。震荡判断同样有效，不应把所有利好直接等同于继续上涨。" },
  { stock: "tech", title: "突破前高，行业资金是否形成共振", event: "算力需求预期改善，科技板块成交额明显增加。", note: "目标股站上 20 日均线，但距离前期高点仍有空间。", clues: [{ icon: "⚙️", label: "产业线索", text: "多家上下游厂商给出积极的订单指引，需求改善并非单一公司现象。" }, { icon: "🌊", label: "板块节奏", text: "科技指数同步放量上行，说明资金不是只押注一只热门股票。" }, { icon: "🚦", label: "位置提醒", text: "价格虽已站上均线，但还未触及前期密集成交区，仍需防范冲高回落。" }], privateA: "trend", privateB: "strength", outcome: 0.043, changes: { tech: 0.043, consumer: -0.004, health: 0.007, industry: 0.009 }, explanation: "价格突破均线后，行业指数也同步转强。趋势和行业共振同时出现，会比单独观察一根阳线更有参考价值。" },
  { stock: "consumer", title: "热度急升，短线资金正在重新排序", event: "热门消费题材登上讨论榜，盘中波动显著放大。", note: "价格大幅波动，但行业指数没有同步走强。", clues: [{ icon: "🔥", label: "热度线索", text: "讨论量快速冲高，但话题主要集中在少数概念标签，缺少基本面新增信息。" }, { icon: "🧭", label: "板块对比", text: "同类公司涨跌分化明显，行业指数没有跟随目标股一起走高。" }, { icon: "⏳", label: "时间线", text: "过去两日已经出现连续拉升，短线获利盘可能在等待退出时机。" }], privateA: "strength", privateB: "trend", outcome: -0.035, changes: { tech: 0.014, consumer: -0.035, health: 0.004, industry: 0.006 }, explanation: "个股热度与行业共振不一致时，需要警惕拥挤交易。高波动并不代表高确定性，价格回落也会放大集中持仓的影响。" },
  { stock: "industry", title: "订单线索出现，市场开始重估制造景气", event: "多家产业链公司披露订单改善，资金重新关注设备更新方向。", note: "目标股成交量温和上升，股价仍处于箱体上沿附近。", clues: [{ icon: "📬", label: "订单信息", text: "产业链多个环节提到排产改善，订单线索来自不同公司而非单一公告。" }, { icon: "🧩", label: "图形信号", text: "价格多次测试箱体上沿未跌破，低点逐步抬高。" }, { icon: "🌱", label: "量能状态", text: "成交量温和增加，没有出现高位突然放巨量的拥挤迹象。" }], privateA: "trend", privateB: "volume", outcome: 0.028, changes: { tech: 0.006, consumer: 0.004, health: -0.003, industry: 0.028 }, explanation: "订单改善提供了基本面背景，温和放量配合箱体突破形成较稳的趋势信号。相比单日大涨，持续但不失控的量能更容易支持后续走势。" },
];

const PRICE_PATHS = {
  consumer: [16.2, 16.44, 16.27, 16.58, 16.75, 16.64, 16.92, 17.1, 16.88, 17.34, 17.7, 17.54, 17.86, 18.04, 17.78, 18.08, 18.26, 18.14, 18.39, 18.64],
  industry: [15.8, 15.65, 15.56, 15.71, 15.48, 15.32, 15.46, 15.2, 15.12, 15.3, 15.06, 14.88, 14.96, 14.72, 14.86, 14.69, 14.58, 14.83, 14.7, 14.75],
  health: [21.4, 21.7, 21.94, 22.32, 22.9, 23.32, 23.58, 23.92, 24.28, 24.56, 24.78, 24.6, 24.92, 24.74, 24.5, 24.34, 24.46, 24.2, 24.1, 24.16],
  tech: [29.6, 29.34, 29.78, 29.94, 30.12, 30.04, 30.6, 30.46, 30.82, 31.16, 31.38, 31.04, 31.55, 31.78, 31.56, 31.9, 32.12, 32.36, 32.18, 32.8],
};

const els = {
  roundList: document.querySelector("#round-list"), roundLabel: document.querySelector("#round-label"), phaseLabel: document.querySelector("#phase-label"),
  stockName: document.querySelector("#stock-name"), sectorLabel: document.querySelector("#sector-label"), eventTitle: document.querySelector("#event-title"), eventCopy: document.querySelector("#event-copy"), marketNote: document.querySelector("#market-note"), quotePrice: document.querySelector("#quote-price"), quoteChange: document.querySelector("#quote-change"),
  priceChart: document.querySelector("#price-chart"), strengthChart: document.querySelector("#strength-chart"), clueList: document.querySelector("#clue-list"), openTurn: document.querySelector("#open-turn"), actionHeading: document.querySelector("#action-heading"), actionDetail: document.querySelector("#action-detail"),
  turnScreen: document.querySelector("#turn-screen"), turnBadge: document.querySelector("#turn-badge"), turnOverline: document.querySelector("#turn-overline"), privateEvidenceTag: document.querySelector("#private-evidence-tag"), privateTitle: document.querySelector("#private-title"), privateChart: document.querySelector("#private-chart"), privateCopy: document.querySelector("#private-copy"), decisionForm: document.querySelector("#decision-form"), stockSelect: document.querySelector("#stock-select"), actionHint: document.querySelector("#action-hint"), lockDecision: document.querySelector("#lock-decision"),
  settlementScreen: document.querySelector("#settlement-screen"), settlementTitle: document.querySelector("#settlement-title"), actualOutcome: document.querySelector("#actual-outcome"), revealChart: document.querySelector("#reveal-chart"), settlementComparison: document.querySelector("#settlement-comparison"), settlementExplanation: document.querySelector("#settlement-explanation"), nextRound: document.querySelector("#next-round"),
  finalScreen: document.querySelector("#final-screen"), winnerTitle: document.querySelector("#winner-title"), winnerCopy: document.querySelector("#winner-copy"), finalScoreboard: document.querySelector("#final-scoreboard"), restartGame: document.querySelector("#restart-game"),
  valueA: document.querySelector("#value-a"), valueB: document.querySelector("#value-b"), portfolioA: document.querySelector("#portfolio-a"), portfolioB: document.querySelector("#portfolio-b"),
};

let state;

function freshPlayer(name) { return { name, cash: 100, lots: [], predictions: [], decisions: [] }; }
function initialState() { return { round: 0, turn: 0, decisions: {}, players: [freshPlayer("顾临川"), freshPlayer("林见微")], prices: Object.fromEntries(STOCKS.map((stock) => [stock.id, stock.price])) }; }
function formatMoney(value) { return `¥${value.toFixed(2)}`; }
function currentScenario() { return SCENARIOS[state.round]; }
function stockById(id) { return STOCKS.find((stock) => stock.id === id); }
function portfolioValue(player) { return player.cash + player.lots.reduce((sum, lot) => sum + lot.units * state.prices[lot.stock], 0); }
function percent(value) { return `${value >= 0 ? "+" : ""}${(value * 100).toFixed(2)}%`; }

function renderRoundList() {
  els.roundList.innerHTML = Array.from({ length: 6 }, (_, index) => `<li class="${index < state.round ? "done" : index === state.round ? "active" : ""}">回合 ${String(index + 1).padStart(2, "0")}</li>`).join("");
}

function renderPlayers() {
  state.players.forEach((player, index) => {
    const value = portfolioValue(player);
    const labels = player.lots.map((lot) => `${stockById(lot.stock).name} ${formatMoney(lot.units * state.prices[lot.stock])}`);
    (index === 0 ? els.valueA : els.valueB).textContent = formatMoney(value);
    (index === 0 ? els.portfolioA : els.portfolioB).textContent = labels.length ? `现金 ${formatMoney(player.cash)} · ${labels.join(" / ")}` : `现金 ${formatMoney(player.cash)}`;
  });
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
  const ctx = canvas.getContext("2d"); const width = canvas.clientWidth || canvas.width; const height = canvas.clientHeight || canvas.height; ctx.fillStyle = "rgba(23,61,58,.62)"; ctx.font = "10px ui-monospace"; ctx.fillText("个股 / 行业相对强度", 12, height - 7);
}

function renderScenario() {
  const scenario = currentScenario(); const stock = stockById(scenario.stock); const path = PRICE_PATHS[stock.id]; const quoteChange = (path.at(-1) - path.at(-2)) / path.at(-2);
  els.roundLabel.textContent = `第 ${state.round + 1} / 6 回合`; els.phaseLabel.textContent = "案情研判中"; els.stockName.textContent = `${stock.code} · ${stock.name}`; els.sectorLabel.textContent = `${stock.sector}行业`; els.eventTitle.textContent = scenario.title; els.eventCopy.textContent = scenario.event; els.marketNote.textContent = scenario.note; els.quotePrice.textContent = path.at(-1).toFixed(2); els.quoteChange.textContent = percent(quoteChange); els.quoteChange.className = quoteChange >= 0 ? "positive" : "negative";
  drawLineChart(els.priceChart, path, stock.color, false, futurePrices(stock.id, scenario)); drawStrengthChart(els.strengthChart, scenario); renderRoundList(); renderPlayers();
  els.clueList.innerHTML = scenario.clues.map((clue, index) => `<article class="clue-card clue-${index + 1}"><span class="clue-icon" aria-hidden="true">${clue.icon}</span><div><p>${clue.label}</p><strong>${clue.text}</strong></div></article>`).join("");
  updateActionCopy();
}

function futurePrices(stockId, scenario) { const base = PRICE_PATHS[stockId].at(-1); const target = scenario.changes[stockId] ?? 0; return [base * (1 + target * .35), base * (1 + target * .7), base * (1 + target)]; }

function updateActionCopy() { const letter = state.turn === 0 ? "A" : "B"; els.actionHeading.textContent = `先由侦探 ${letter} 查看私密行情证物并锁定操作`; els.actionDetail.textContent = state.turn === 0 ? "双方提交后，系统才会揭示后续历史走势。" : "侦探 A 已锁定，侦探 B 的选择将决定本回合何时结算。"; els.openTurn.textContent = `侦探 ${letter} 开始研判`; }

function openTurn() {
  const playerIndex = state.turn; const scenario = currentScenario(); const evidence = playerIndex === 0 ? scenario.privateA : scenario.privateB; const player = state.players[playerIndex];
  els.turnScreen.classList.remove("hidden"); els.turnBadge.textContent = playerIndex === 0 ? "A" : "B"; els.turnOverline.textContent = `侦探 ${playerIndex === 0 ? "A" : "B"} 私密研判`; els.privateEvidenceTag.textContent = `私密证物 · ${evidence === "volume" ? "量能" : evidence === "strength" ? "行业强弱" : "趋势"}`;
  const stock = stockById(scenario.stock);
  if (evidence === "volume") { els.privateTitle.textContent = "量能证物"; els.privateCopy.textContent = "近几日的成交量变化已标注。观察放量是否伴随价格突破，避免把单次放量误判为持续趋势。"; drawBars(els.privateChart, [18, 25, 16, 29, 31, 22, 39, 44, 35, 47, 58, 52], stock.color); }
  else if (evidence === "strength") { els.privateTitle.textContent = "行业强弱证物"; els.privateCopy.textContent = "目标股票与行业指数的强弱对比已展开。个股上涨若缺少行业共振，趋势的稳定性通常更低。"; drawStrengthChart(els.privateChart, scenario); }
  else { els.privateTitle.textContent = "趋势证物"; els.privateCopy.textContent = "均线和价格轨迹已经标出。趋势向上并不等于立即追涨，需要同时考虑价格所处的位置。"; drawLineChart(els.privateChart, PRICE_PATHS[stock.id].slice(-12), stock.color); }
  els.stockSelect.innerHTML = STOCKS.map((item) => `<option value="${item.id}">${item.code} · ${item.name}</option>`).join(""); els.stockSelect.value = scenario.stock;
  refreshDecisionControls(player);
}

function refreshDecisionControls(player) {
  const action = els.decisionForm.elements.action.value; const hasCash = player.cash >= 20; const hasLots = player.lots.length > 0;
  const buy = els.decisionForm.querySelector('input[value="buy"]'); const sell = els.decisionForm.querySelector('input[value="sell"]'); buy.disabled = !hasCash; sell.disabled = !hasLots;
  if (action === "sell" && !hasLots) { els.decisionForm.querySelector('input[value="hold"]').checked = true; }
  if (action === "buy" && !hasCash) { els.decisionForm.querySelector('input[value="hold"]').checked = true; }
  const selected = els.decisionForm.elements.action.value;
  els.actionHint.textContent = selected === "buy" ? "买入会从现金中划出固定 ¥20，形成一笔独立仓位。" : selected === "sell" ? "卖出会按当前价格结算该股票最早的一笔持仓。" : "持有不会改变现金和股票仓位。";
}

function recordDecision(event) {
  event.preventDefault(); const form = new FormData(els.decisionForm); const player = state.players[state.turn]; const action = form.get("action"); const stock = form.get("stock");
  state.decisions[state.turn] = { forecast: form.get("forecast"), action, stock };
  els.turnScreen.classList.add("hidden");
  if (state.turn === 0) { state.turn = 1; updateActionCopy(); } else { settleRound(); }
}

function executeAction(player, decision) {
  if (decision.action === "buy" && player.cash >= 20) { player.cash -= 20; player.lots.push({ stock: decision.stock, units: 20 / state.prices[decision.stock] }); }
  if (decision.action === "sell") { const lotIndex = player.lots.findIndex((lot) => lot.stock === decision.stock); if (lotIndex >= 0) { const [lot] = player.lots.splice(lotIndex, 1); player.cash += lot.units * state.prices[lot.stock]; } }
}

function outcomeLabel(returnValue) { return returnValue > .015 ? "上涨" : returnValue < -.015 ? "下跌" : "震荡"; }
function forecastValue(label) { return label === "up" ? "上涨" : label === "down" ? "下跌" : "震荡"; }

function settleRound() {
  const scenario = currentScenario(); const targetStock = stockById(scenario.stock); const actual = outcomeLabel(scenario.outcome);
  state.players.forEach((player, index) => { const decision = state.decisions[index]; executeAction(player, decision); const correct = forecastValue(decision.forecast) === actual; player.predictions.push(correct); player.decisions.push({ ...decision, correct }); });
  Object.entries(scenario.changes).forEach(([id, change]) => { state.prices[id] *= 1 + change; });
  renderPlayers(); els.phaseLabel.textContent = "走势已揭示"; els.settlementScreen.classList.remove("hidden"); els.settlementTitle.textContent = `${targetStock.name} 后续走势已揭示`; els.actualOutcome.textContent = `${actual} ${percent(scenario.outcome)}`; els.actualOutcome.className = `outcome-badge ${scenario.outcome >= 0 ? "positive" : "negative"}`; drawLineChart(els.revealChart, PRICE_PATHS[targetStock.id], targetStock.color, true, futurePrices(targetStock.id, scenario));
  els.settlementComparison.innerHTML = state.players.map((player, index) => { const decision = player.decisions.at(-1); return `<div class="comparison-row"><span>侦探 ${index === 0 ? "A" : "B"} · ${forecastValue(decision.forecast)}</span><strong class="${decision.correct ? "correct" : "wrong"}">${decision.correct ? "判断正确" : "判断偏差"}</strong></div><div class="comparison-row"><span>本回合操作</span><strong>${decision.action === "buy" ? "买入" : decision.action === "sell" ? "卖出" : "持有"} · ${stockById(decision.stock).name}</strong></div>`; }).join("");
  els.settlementExplanation.textContent = scenario.explanation; els.nextRound.textContent = state.round === 5 ? "查看结案报告" : "进入下一回合";
}

function finalScore(player) {
  const returnRate = (portfolioValue(player) - 100) / 100; const returnScore = Math.max(0, Math.min(70, ((returnRate + .15) / .30) * 70)); const accuracy = player.predictions.filter(Boolean).length / 6; return { total: returnScore + accuracy * 30, returnRate, returnScore, accuracy, accuracyScore: accuracy * 30, value: portfolioValue(player) };
}

function nextRound() {
  els.settlementScreen.classList.add("hidden");
  if (state.round === 5) { showFinal(); return; }
  state.round += 1; state.turn = 0; state.decisions = {}; renderScenario();
}

function showFinal() {
  const scores = state.players.map(finalScore); const winnerIndex = scores[0].total === scores[1].total ? scores[0].value >= scores[1].value ? 0 : 1 : scores[0].total > scores[1].total ? 0 : 1; const winner = state.players[winnerIndex];
  els.finalScreen.classList.remove("hidden"); els.winnerTitle.textContent = `侦探 ${winnerIndex === 0 ? "A" : "B"} 获胜`; els.winnerCopy.textContent = `${winner.name} 在组合收益与行情判断的加权结果中领先。`;
  els.finalScoreboard.innerHTML = state.players.map((player, index) => { const score = scores[index]; return `<article class="score-card ${index === winnerIndex ? "winner" : ""}"><p>侦探 ${index === 0 ? "A" : "B"}</p><h3>${player.name}</h3><strong class="score-main">${score.total.toFixed(1)} 分</strong><div class="score-details"><span>期末资产 ${formatMoney(score.value)}</span><span>收益率 ${percent(score.returnRate)}</span><span>收益分 ${score.returnScore.toFixed(1)} / 70</span><span>判断分 ${score.accuracyScore.toFixed(1)} / 30</span></div></article>`; }).join("");
}

function startGame() { state = initialState(); renderScenario(); }
els.openTurn.addEventListener("click", openTurn); els.decisionForm.addEventListener("change", () => refreshDecisionControls(state.players[state.turn])); els.decisionForm.addEventListener("submit", recordDecision); els.nextRound.addEventListener("click", nextRound); els.restartGame.addEventListener("click", () => { els.finalScreen.classList.add("hidden"); startGame(); }); window.addEventListener("resize", () => { if (state && !els.settlementScreen.classList.contains("hidden")) return; if (state) renderScenario(); });
startGame();
