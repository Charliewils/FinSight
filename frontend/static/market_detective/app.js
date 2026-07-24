const LANG_KEY = "market-detective-lang";
let lang = window.localStorage.getItem(LANG_KEY) === "zh" ? "zh" : "en";

function L(en, zh) {
  return { en, zh };
}

function tx(value) {
  if (value == null) return "";
  if (typeof value === "string") return value;
  return value[lang] ?? value.en ?? "";
}

const UI = {
  en: {
    skipLink: "Skip to game",
    lobbyAria: "Case intake",
    lobbyLabel: "Market Detective Society · New file",
    lobbyTitle: "Pick a cold case,<br />write your name.",
    lobbyCopy: "Historical market slices power the charts. Future sessions unlock only at settlement.",
    yourCodename: "Your detective codename",
    opponentCodename: "Opponent codename",
    casePeriod: "Case period",
    opponentType: "Opponent type",
    opponentFriend: "Same-screen friend",
    opponentAi: "AI detective",
    aiStyle: "AI style",
    aiSteady: "Steady",
    aiMomentum: "Momentum",
    aiContrarian: "Contrarian",
    lobbyHelperFriend: "Same-screen mode shares every clue. Players seal choices in turn.",
    lobbyHelperAi: "AI opponent is {label} — {description}",
    openCase: "Open the case",
    localRecordsAria: "Local leaderboard",
    localRecords: "Local leaderboard",
    localRecordsNote: "Saved on this device only",
    emptyRecord: "Finish a case to leave a local mark here.",
    scorePts: "{score} pts",
    caseFileAria: "Case file",
    brandName: "Market Detective",
    caseNumber: "Case number",
    caseMeta: "Historical OHLC case · same-screen duel",
    roundProgressAria: "Round progress",
    caseProgress: "Case progress",
    sidebarNote: "Historical case data is offline. Later sessions stay sealed until settlement.",
    phaseReview: "Case under review",
    phaseCluesOpen: "Shared clues are live",
    phaseRevealed: "Path revealed",
    rulesChip: "Return 65% <span>+</span> Hits 25% <span>+</span> Duels 10%",
    playerStatusAria: "Player status",
    detectiveA: "Detective A",
    detectiveB: "Detective B",
    totalAssets: "Total assets",
    duelBadges: "Duel badges",
    versusAria: "Versus",
    sharedClue01: "Shared clue 01",
    sharedClue02: "Shared clue 02",
    peerCompare: "Vs peer names",
    priceChartAria: "20-day historical candlestick chart",
    chartPast20: "Past 20 days",
    chartAverages: "Short / long average lines",
    chartSealed: "Next 3 days sealed",
    marketDataNote: "Historical OHLC sample · Q1 2024 · offline case data. Story clues are game-authored.",
    expandChart: "Enlarge candlestick chart",
    closeChart: "Close",
    chartLightboxKicker: "Candlestick close-up",
    chartLightboxTitle: "{code} · {name}",
    marketBoardAria: "Four-stock board",
    tradableStocks: "Tradable stocks",
    clueBoardAria: "Text clues",
    clueBoardTitle: "Detective clue board",
    clueBoardHint: "Read the chart first, then check whether these notes support your call",
    guideSummary: "Need a cheat sheet?",
    guideBody: "<strong>Price path</strong> shows whether it has been climbing, falling, or chopping. <strong>Trading heat</strong> shows how busy the tape is — a sudden spike is not always bullish. <strong>Relative strength</strong> shows whether peers moved with it.",
    backgroundBrief: "Background",
    actionDeckAria: "Round actions",
    nextStep: "Next step",
    turnScreenAria: "Seal decision",
    lockStatus: "Opponent: look away. After sealing, only “done” is shown.",
    backToBoard: "Back to board",
    decisionBriefTitle: "Write your call now.<br />Don’t let your opponent see it.",
    decisionBriefCopy: "Every stock is on the market board. Only the case target counts for this round’s forecast and duel.",
    briefStamp: "Locked after sealing",
    forecastLegend: "Call the target’s next move",
    forecastUp: "Up",
    forecastFlat: "Flat",
    forecastDown: "Down",
    accountLegend: "Account action",
    actionBuy: "Buy",
    actionSell: "Sell",
    actionHold: "Hold",
    tradeBasket: "Trade basket",
    tradeBasketHelp: "Add up to {max} orders. Sells settle before buys.",
    addOrder: "Add order",
    removeOrder: "Remove",
    orderSide: "Side",
    orderSymbol: "Symbol",
    orderQuantity: "Shares",
    orderLimit: "You can add up to {max} orders this round.",
    orderEmpty: "No orders entered. Cash and positions stay unchanged.",
    orderSummary: "Sell proceeds {proceeds} · Buy cost {cost} · Cash after {cash}",
    duplicateOrder: "Use one order per symbol each round.",
    basketCashShort: "Not enough cash after planned sales. You need {cost} but will have {cash}.",
    caseBrief: "Case brief",
    caseBriefTitle: "Read the first signal before opening the file.",
    evidenceOne: "Evidence 1 of 3",
    evidenceTwo: "Evidence 2 of 3",
    evidenceThree: "Evidence 3 of 3",
    fullBoard: "Full board",
    evidenceTitle: "One more clue is ready. Build the case step by step.",
    fullBoardTitle: "The full board is open. Compare the whole market before you trade.",
    openFirstClue: "Open first clue",
    openNextClue: "Open next clue",
    openFullBoard: "Open full board",
    viewFullBoard: "View full board",
    fullBoardReady: "Full board ready",
    tradeSymbol: "Trade symbol",
    tradeQty: "Quantity (shares)",
    actionHintDefault: "Enter share count. Buys must be multiples of 100.",
    duelLegend: "Issue a challenge?",
    duelHintDefault: "You have 3 challenges this case. If calls differ and someone challenges, the correct call earns 1 duel badge.",
    challenge: "Challenge",
    lockDecision: "Seal and hand off",
    sealedDecision: "Sealed",
    settlementLabel: "Settlement",
    showAllMoves: "Show all moves",
    revealChartAria: "Revealed price path",
    caseNote: "Case note",
    nextRound: "Next round",
    finalReport: "View closing report",
    finalLabel: "Case closed",
    replayCase: "Replay this case",
    returnLobby: "Back to case select",
    roundN: "Round {n}",
    roundOf: "Round {current} / {total}",
    viewing: "Viewing · {code} · {name}",
    sectorOf: "{sector} sector",
    pricePathOf: "{name} price path",
    freeTradeNote: "This name is freely tradable. Review its past path, then decide whether it belongs in your book.",
    nonTargetNote: "Non-target names skip this round’s forecast, but settle on the same preset path.",
    caseTarget: "Case target · {name}",
    caseTag: "Case",
    viewPath: "View path",
    volumeLabel: "Volume",
    strengthCaption: "Target vs peer performance",
    cashOnly: "Cash {cash}",
    cashAndLots: "Cash {cash} · {lots}",
    sharesLine: "{name} {units} sh · {value}",
    duelCount: "{count} · {score} pts",
    aiThinking: "{name} is forming a call",
    aiThinkingDetail: "The AI will use the shared price path and its own style.",
    revealAi: "Reveal AI choice",
    sealChoice: "Detective {letter} seals a choice",
    draftSaved: "Your draft is saved. Keep sealing, or switch stocks and review the board first.",
    turnAFirst: "Shared clues are live. Detective A writes first, then seals for the opponent.",
    turnBNext: "Detective A is sealed. Detective B goes next; settlement follows immediately.",
    continueSeal: "Detective {letter} continues sealing",
    startSeal: "Detective {letter} starts sealing",
    qtyError: "Enter at least {lot} shares in multiples of {lot}.",
    cashShort: "Not enough cash. Buying {qty} shares costs {cost}.",
    sellShort: "You only hold {units} shares of {name}; cannot sell {qty}.",
    buyHint: "Buy {qty} shares at {price} each for {cost}. Buys must be multiples of 100.",
    sellHint: "Sell {qty} shares at {price} each; expect {proceeds} back.",
    holdHint: "Hold leaves cash and positions unchanged.",
    duelHintLeft: "{n} challenges left. If calls differ and someone challenges, the correct call earns 1 duel badge (max 6 badges → 10 pts).",
    duelHintGone: "No challenges left. You can still forecast and trade.",
    outcomeUp: "Up",
    outcomeDown: "Down",
    outcomeFlat: "Flat",
    duelSame: "Same call — challenge tokens returned.",
    duelNone: "No challenge this round.",
    duelBothMiss: "Both detectives missed — no duel badge awarded.",
    duelWinner: "Detective {letter} called it and earns 1 duel badge.",
    revealedTitle: "{name} path revealed",
    guessed: "hit",
    missed: "miss",
    detectiveGuess: "Detective {letter} · called {forecast}",
    accountMove: "Account move",
    noRebalance: "No rebalance",
    tradeLine: "{name} {qty} sh",
    duelResult: "Opinion duel",
    winnerTitle: "Detective {letter} wins",
    winnerCopy: "{name} leads on account return, forecast hits, and duel badges.",
    scoreCard: "Detective {letter}",
    scoreMain: "{score} pts",
    endAssets: "Ending assets {value}",
    returnRate: "Return {rate}",
    returnPts: "Return pts {score} / 65",
    hitPts: "Hit pts {score} / 25",
    duelPts: "Duel pts {score} / 10",
    packNoteSuffix: " This is a public price record from the {label} window.",
    defaultPlayerA: "Gu Linchuan",
    defaultPlayerB: "Lin Jianwei",
  },
  zh: {
    skipLink: "跳到游戏内容",
    lobbyAria: "案件建档",
    lobbyLabel: "行情侦探社 · 建立新档案",
    lobbyTitle: "选一桩旧案，<br />写下你的名字。",
    lobbyCopy: "所有走势来自预设历史切片，价格变化只在结算时揭开。",
    yourCodename: "你的侦探代号",
    opponentCodename: "对手的侦探代号",
    casePeriod: "案件时期",
    opponentType: "对手类型",
    opponentFriend: "同屏好友",
    opponentAi: "AI 侦探",
    aiStyle: "AI 风格",
    aiSteady: "稳健派",
    aiMomentum: "趋势派",
    aiContrarian: "逆向派",
    lobbyHelperFriend: "同屏模式公开所有线索，双方依次封存选择。",
    lobbyHelperAi: "AI 对手是{label}，{description}",
    openCase: "翻开案件",
    localRecordsAria: "本机战绩榜",
    localRecords: "本机战绩榜",
    localRecordsNote: "只保存在这台设备",
    emptyRecord: "完成一局后，这里会留下本机纪录。",
    scorePts: "{score} 分",
    caseFileAria: "对局档案",
    brandName: "行情侦探社",
    caseNumber: "案件编号",
    caseMeta: "预设行情切片 · 同屏双人局",
    roundProgressAria: "回合进度",
    caseProgress: "案件进度",
    sidebarNote: "所有价格均来自预设历史切片，后续走势在结算前隐藏。",
    phaseReview: "案情研判中",
    phaseCluesOpen: "公共线索已展开",
    phaseRevealed: "走势已揭示",
    rulesChip: "收益 65% <span>+</span> 猜中 25% <span>+</span> 交锋 10%",
    playerStatusAria: "玩家状态",
    detectiveA: "侦探 A",
    detectiveB: "侦探 B",
    totalAssets: "总资产",
    duelBadges: "交锋章",
    versusAria: "对战",
    sharedClue01: "共同线索 01",
    sharedClue02: "共同线索 02",
    peerCompare: "和同类公司的表现对比",
    priceChartAria: "目标股票二十日价格走势",
    chartPast20: "过去 20 天价格",
    chartAverages: "短期 / 长期平均价格线",
    chartSealed: "未来 3 天走势已封存",
    marketDataNote: "历史 OHLC 样本 · 2024 年一季度 · 离线案件数据。故事线索为游戏编写。",
    expandChart: "放大 K 线图",
    closeChart: "关闭",
    chartLightboxKicker: "K 线放大查看",
    chartLightboxTitle: "{code} · {name}",
    marketBoardAria: "四股行情板",
    tradableStocks: "可交易股票",
    clueBoardAria: "文字线索",
    clueBoardTitle: "侦探社线索板",
    clueBoardHint: "先看图，再判断这些信息是否支持你的结论",
    guideSummary: "看不懂图？打开小抄",
    guideBody: "<strong>价格轨迹</strong>看它最近是一路走高、走低，还是来回摆动。<strong>交易热度</strong>看有多少人在买卖，热度突然变高不一定就是好事。<strong>表现对比</strong>看这只股票和同类公司是不是在一起变强。",
    backgroundBrief: "背景资料",
    actionDeckAria: "本回合操作",
    nextStep: "下一步",
    turnScreenAria: "封存决策区",
    lockStatus: "对手请转身，封存后只显示完成状态",
    backToBoard: "回看行情板",
    decisionBriefTitle: "现在写下你的判断，<br />别让对手看到。",
    decisionBriefCopy: "所有股票都可在主界面的行情板查看。只有案件目标会参与本回合的走势猜测和交锋。",
    briefStamp: "封存后不可修改",
    forecastLegend: "猜一猜目标股票接下来怎么走",
    forecastUp: "上涨",
    forecastFlat: "震荡",
    forecastDown: "下跌",
    accountLegend: "账户要怎么做",
    actionBuy: "买入",
    actionSell: "卖出",
    actionHold: "持有",
    tradeBasket: "交易篮",
    tradeBasketHelp: "最多添加 {max} 笔订单。先卖后买。",
    addOrder: "添加订单",
    removeOrder: "移除",
    orderSide: "方向",
    orderSymbol: "标的",
    orderQuantity: "股数",
    orderLimit: "本回合最多添加 {max} 笔订单。",
    orderEmpty: "尚未下单。现金与持仓保持不变。",
    orderSummary: "卖出回笼 {proceeds} · 买入花费 {cost} · 事后现金 {cash}",
    duplicateOrder: "同一标的每回合只能下一笔单。",
    basketCashShort: "计划卖出后现金仍不够。需要 {cost}，但只有 {cash}。",
    sealedDecision: "已封存",
    showAllMoves: "显示全部走势",
    tradeSymbol: "本次操作标的",
    tradeQty: "买卖数量（股）",
    actionHintDefault: "请输入股数。买入须为 100 股的整数倍。",
    duelLegend: "要不要发起交锋？",
    duelHintDefault: "本局还有 3 次下战书。猜测不同且有人下战书时，猜对者获得 1 枚交锋章。",
    challenge: "下战书",
    lockDecision: "锁定判断并交给下一位",
    settlementLabel: "案件结算",
    revealChartAria: "揭示后续走势的价格图",
    caseNote: "案情说明",
    nextRound: "进入下一回合",
    finalReport: "查看结案报告",
    finalLabel: "案件结案",
    replayCase: "再玩同一案件",
    returnLobby: "返回案件选择",
    roundN: "回合 {n}",
    roundOf: "第 {current} / {total} 回合",
    viewing: "查看中 · {code} · {name}",
    sectorOf: "{sector}行业",
    pricePathOf: "{name} 的价格轨迹",
    freeTradeNote: "这只股票可自由交易。查看过去走势，再决定是否把它放进你的组合。",
    nonTargetNote: "案件目标以外的股票不参与本回合猜测，但会按同一段预设行情结算。",
    caseTarget: "案件目标 · {name}",
    caseTag: "案件",
    viewPath: "查看走势",
    volumeLabel: "成交量",
    strengthCaption: "目标股票和同类公司的表现对比",
    cashOnly: "现金 {cash}",
    cashAndLots: "现金 {cash} · {lots}",
    sharesLine: "{name} {units} 股 · {value}",
    duelCount: "{count} 枚 · {score} 分",
    aiThinking: "{name} 正在整理判断",
    aiThinkingDetail: "AI 会依据公开价格轨迹和自己的策略完成选择。",
    revealAi: "揭开 AI 选择",
    sealChoice: "侦探 {letter} 封存选择",
    draftSaved: "你的选择已暂存。可以继续封存，或先切换股票回看行情。",
    turnAFirst: "公共线索已展开。侦探 A 先写下判断，封存后交给对手。",
    turnBNext: "侦探 A 已封存。轮到侦探 B 选择，完成后立即结算。",
    continueSeal: "侦探 {letter} 继续封存",
    startSeal: "侦探 {letter} 开始封存",
    qtyError: "请输入不少于 {lot} 股、且为 {lot} 股整数倍的数量。",
    cashShort: "可用资金不足。买入 {qty} 股需要 {cost}。",
    sellShort: "当前仅持有 {name} {units} 股，无法卖出 {qty} 股。",
    buyHint: "将以 {price} / 股买入 {qty} 股，共 {cost}。买入须为 100 股的整数倍。",
    sellHint: "将以 {price} / 股卖出 {qty} 股，预计收回 {proceeds}。",
    holdHint: "持有不会改变现金和股票仓位。",
    duelHintLeft: "本局还有 {n} 次下战书。猜测不同且有人下战书时，猜对者获得 1 枚交锋章，最多 6 枚换 10 分。",
    duelHintGone: "你的下战书已用完，仍可以正常猜走势和操作。",
    outcomeUp: "上涨",
    outcomeDown: "下跌",
    outcomeFlat: "震荡",
    duelSame: "观点相同，挑战章已归还。",
    duelNone: "本回合没有发起交锋。",
    duelBothMiss: "两位侦探都没猜中，交锋章无人获得。",
    duelWinner: "侦探 {letter} 猜中走势，获得 1 枚交锋章。",
    revealedTitle: "{name} 后续走势已揭示",
    guessed: "猜中了",
    missed: "没猜中",
    detectiveGuess: "侦探 {letter} · 猜 {forecast}",
    accountMove: "账户操作",
    noRebalance: "不调整仓位",
    tradeLine: "{name} {qty} 股",
    duelResult: "观点交锋",
    winnerTitle: "侦探 {letter} 获胜",
    winnerCopy: "{name} 在账户表现、猜中次数和正面交锋的综合成绩中领先。",
    scoreCard: "侦探 {letter}",
    scoreMain: "{score} 分",
    endAssets: "期末资产 {value}",
    returnRate: "收益率 {rate}",
    returnPts: "账户分 {score} / 65",
    hitPts: "猜中分 {score} / 25",
    duelPts: "交锋分 {score} / 10",
    packNoteSuffix: " 这是一段{label}中的公开价格记录。",
    defaultPlayerA: "顾临川",
    defaultPlayerB: "林见微",
  },
};

function t(key, vars = {}) {
  const dict = UI[lang] || UI.en;
  let text = dict[key] ?? UI.en[key] ?? key;
  Object.entries(vars).forEach(([name, value]) => {
    text = text.replaceAll(`{${name}}`, String(value));
  });
  return text;
}

const STOCKS = [
  { id: "tech", code: "002230", name: L("iFlytek", "澄明科技"), sector: L("Tech", "科技"), color: "#d9ae53" },
  { id: "consumer", code: "000333", name: L("Midea Group", "洄星消费"), sector: L("Consumer", "消费"), color: "#60c59b" },
  { id: "health", code: "600276", name: L("Hengrui Medicine", "知微医药"), sector: L("Healthcare", "医药"), color: "#cf7f6e" },
  { id: "industry", code: "601012", name: L("LONGi Green Energy", "远阔制造"), sector: L("Industrials", "制造"), color: "#79a8cf" },
];

const SCENARIO_BASE = [
  {
    stock: "consumer",
    title: L("Heat rises, but price stalls at the gate", "热度升温，价格却卡在关口"),
    event: L("Hopes of a consumer rebound are rising, and peer attention is climbing too.", "大家开始期待消费回暖，同类公司的关注度也在上升。"),
    note: L("Peers look firm, but this name has not cleared the prior high.", "同类公司整体表现不错，但这只股票还没真正越过前面的高点。"),
    clues: [
      { icon: "🛍️", label: L("Sector note", "行业消息"), text: L("Consumer names beat the tape for two sessions; strength is not limited to one stock.", "消费类公司连续两天比大盘更强，板块里不只一只股票在上涨。") },
      { icon: "📦", label: L("Ops clue", "经营线索"), text: L("Channel checks show holiday restocking faster than last month.", "渠道观察到，节日前的新品补货比上个月更快。") },
      { icon: "👀", label: L("Watchpoint", "观察提醒"), text: L("Price sits near the prior high. Without hotter trading, a breakout can fail.", "价格接近前高，如果买卖热度没有继续上来，冲关也可能失败。") },
    ],
    privateA: "volume", privateB: "strength", outcome: 0.067,
    changes: { tech: 0.012, consumer: 0.067, health: -0.006, industry: 0.014 },
    explanation: L("Trading heat lifted from a low base while peers strengthened. News alone does not guarantee upside, but clearing the prior high made the bullish signal clearer.", "买卖热度从低位变高，同类公司的表现也变强。单靠消息不能保证上涨，但价格越过前高后，向上的信号更清楚了。"),
  },
  {
    stock: "industry",
    title: L("Costs climb, manufacturers diverge", "成本变高，制造公司开始分化"),
    event: L("Raw materials keep getting pricier, so investors compare who can absorb the hit.", "原材料越来越贵，大家开始比较哪家公司更能扛住成本。"),
    note: L("The target is a bit weaker than peers, though trading heat has not clearly faded.", "目标股比同类公司弱一点，但买卖热度没有明显下降。"),
    clues: [
      { icon: "⛓️", label: L("Input prices", "原材料价格"), text: L("Key inputs have risen for three weeks with little relief.", "关键原材料已经连续三周涨价，暂时没有松动迹象。") },
      { icon: "🏭", label: L("Company setup", "公司情况"), text: L("No locked-in input hedges, so cost spikes hit margins faster.", "公司没有提前锁定原材料价格，成本上涨会更快影响利润。") },
      { icon: "📉", label: L("Market read", "市场反应"), text: L("Names with pricing power fell less — buyers are already discriminating.", "更能提价的同类公司跌得较少，买家已经开始区别对待。") },
    ],
    privateA: "strength", privateB: "volume", outcome: -0.052,
    changes: { tech: 0.008, consumer: 0.011, health: 0.006, industry: -0.052 },
    explanation: L("When the whole industry is under pressure, relative weakness matters more. The later slide shows the market worrying about margin defense.", "整个行业都不轻松时，这只股票比同类公司弱的信号更重要。之后价格下探，说明市场更担心它能不能守住利润。"),
  },
  {
    stock: "health",
    title: L("Good news arrives, heat cools", "好消息来了，热度却在降温"),
    event: L("A pharma name posts solid research progress and related stocks open strong.", "医药公司公布了不错的研究进展，开盘时相关股票都走强。"),
    note: L("This name already rallied; today’s trading heat is softer than recent sessions.", "这只股票之前已经涨了一段，今天的买卖热度比最近几天低。"),
    clues: [
      { icon: "🧪", label: L("The news", "消息本身"), text: L("The result matches prior expectations — not a shock upside surprise.", "结果符合大家原本的期待，不是意外的大惊喜。") },
      { icon: "📈", label: L("Prior path", "此前走势"), text: L("Price rose for ten days before the release; much of the bid may already be in.", "消息公布前十天，价格已经连续上涨，很多人可能提前买过了。") },
      { icon: "🔍", label: L("Tape clue", "交易线索"), text: L("After the open pop, heat did not keep rising — chase demand looked thin.", "开盘冲高后，买卖热度没有继续变高，追买的人不多。") },
    ],
    privateA: "volume", privateB: "trend", outcome: -0.012,
    changes: { tech: -0.003, consumer: 0.005, health: -0.012, industry: 0.002 },
    explanation: L("After the headline, heat failed to follow through — some hope was already priced in. Flat can be a fair answer here.", "好消息出现后，买卖热度没有跟上，说明一部分期待已经反映在之前的涨幅里。遇到这种情况，横盘也是完全合理的答案。"),
  },
  {
    stock: "tech",
    title: L("Price firms — are peers confirming?", "价格走强，同行有没有一起支持"),
    event: L("Tech demand improves and trading across tech names picks up.", "科技需求变好，科技类股票的买卖明显变多。"),
    note: L("The target sits above its recent average, but still short of the prior high.", "目标股站上了最近平均价格，但离此前高点还有一段距离。"),
    clues: [
      { icon: "⚙️", label: L("Industry clue", "产业线索"), text: L("Multiple up/downstream firms cite better orders — not a one-company story.", "多家上下游公司都提到订单变好，不是一家公司自己的故事。") },
      { icon: "🌊", label: L("Sector tempo", "板块节奏"), text: L("Tech names strengthen together, so attention is not stuck on one hot ticker.", "科技类股票一起走强，说明大家不是只在追这一只热门股。") },
      { icon: "🚦", label: L("Location check", "位置提醒"), text: L("Above the average line is helpful, but watch for a short squeeze-and-fade.", "价格虽然超过了平均线，但还要小心短暂冲高后回落。") },
    ],
    privateA: "trend", privateB: "strength", outcome: 0.043,
    changes: { tech: 0.043, consumer: -0.004, health: 0.007, industry: 0.009 },
    explanation: L("Price moved above the average while peers strengthened too. Two confirming signals beat one green day.", "价格走到平均线上方，同类公司也一起变强。两个信号同时出现，比只看一天上涨更值得参考。"),
  },
  {
    stock: "consumer",
    title: L("Chat is hot, peers do not follow", "讨论火热，同行却没跟上"),
    event: L("A consumer theme spikes on chatter boards and intraday swings widen.", "消费题材突然上了热榜，盘中价格上下波动很大。"),
    note: L("Price is jumpy, but peers are not strengthening with it.", "价格动得很厉害，但同类公司没有一起变强。"),
    clues: [
      { icon: "🔥", label: L("Heat clue", "热度线索"), text: L("Discussion volume spiked around a few buzzwords with little fresh ops news.", "讨论量一下变高，但话题集中在少数概念，没有新的经营消息。") },
      { icon: "🧭", label: L("Peer check", "同类对比"), text: L("Similar names are mixed; the group is not chasing the target higher.", "类似公司涨跌不一，整体没有跟着目标股上涨。") },
      { icon: "⏳", label: L("Timeline", "时间线"), text: L("Two strong days already happened — earlier buyers may want an exit.", "过去两天已经连续拉升，之前买入的人可能想趁机卖掉。") },
    ],
    privateA: "strength", privateB: "trend", outcome: -0.035,
    changes: { tech: 0.014, consumer: -0.035, health: 0.004, industry: 0.006 },
    explanation: L("When one name is hot and peers stay quiet, heat can vanish quickly. Big swings do not make the call easier.", "只有一只股票很热、同类公司没有跟上时，要小心热度来得快去得也快。波动大不代表更容易猜对。"),
  },
  {
    stock: "industry",
    title: L("Orders rise, price tests a new high", "订单增加，价格正在试探新高"),
    event: L("Several manufacturing links report more orders, and equipment upgrades are back in focus.", "多个制造环节都说订单变多，大家又开始关注设备更新。"),
    note: L("Trading heat is rising gradually while price sits near multi-month highs.", "买卖热度在慢慢提高，价格停在最近几个月的高点附近。"),
    clues: [
      { icon: "📬", label: L("Order flow", "订单信息"), text: L("Capacity utilization is improving across the chain — not a lone headline.", "产业链不同公司的排产都在改善，不是一条孤立消息。") },
      { icon: "🧩", label: L("Price signal", "价格信号"), text: L("Repeated tests of the high held without deep selloffs; pullbacks keep lifting.", "价格多次碰到高点都没大跌，每次回落的位置也更高。") },
      { icon: "🌱", label: L("Heat state", "热度状态"), text: L("Heat is building steadily rather than crowding in all at once.", "买卖热度慢慢增加，没有突然挤进来一大批短线买家。") },
    ],
    privateA: "trend", privateB: "volume", outcome: 0.028,
    changes: { tech: 0.006, consumer: 0.004, health: -0.003, industry: 0.028 },
    explanation: L("Better orders give price a reason, and steady heat supports it. Gradual strength is often more trustworthy than a sudden spike.", "订单变多给了价格一个理由，买卖热度稳定上升又给了它支持。比起突然大涨，慢慢变强的信号往往更可靠。"),
  },
];

const CASE_HISTORY_DAYS = 20;
const CASE_REVEAL_DAYS = 3;
const CASE_WINDOW_STARTS = [2, 0, 2, 4, 10, 4];
const RAW_OHLC = window.MARKET_DETECTIVE_OHLC;
const HISTORICAL_CANDLES = Object.fromEntries(Object.entries(RAW_OHLC).map(([stockId, rows]) => [stockId, rows.map(([date, open, high, low, close, volume]) => ({ date, open, high, low, close, volume }))]));

function historicalCandles(stockId, round = state?.round || 0) {
  const start = CASE_WINDOW_STARTS[round] ?? CASE_WINDOW_STARTS[0];
  return HISTORICAL_CANDLES[stockId].slice(start, start + CASE_HISTORY_DAYS);
}

function revealedCandles(stockId, round = state?.round || 0) {
  const start = (CASE_WINDOW_STARTS[round] ?? CASE_WINDOW_STARTS[0]) + CASE_HISTORY_DAYS;
  return HISTORICAL_CANDLES[stockId].slice(start, start + CASE_REVEAL_DAYS);
}

function historicalChange(stockId, round = state?.round || 0) {
  const candles = historicalCandles(stockId, round);
  const future = revealedCandles(stockId, round);
  return future.at(-1).close / candles.at(-1).close - 1;
}

function scaledCandles(stockId, candles, anchorPrice = state?.prices?.[stockId]) {
  if (!anchorPrice || !candles.length) return candles;
  const scale = anchorPrice / candles.at(-1).close;
  return candles.map((candle) => ({ ...candle, open: candle.open * scale, high: candle.high * scale, low: candle.low * scale, close: candle.close * scale }));
}

const EVIDENCE = {
  volume: {
    label: L("Trading heat", "交易热度"),
    title: L("Trading heat", "交易热度"),
    copy: L("This chart shows how busy daily trading is. When heat rises, check whether price strengthens with it — one spike is not a lasting trend.", "这张图表示每天有多少人在买卖。热度变高时，看看价格有没有一起走强，别把一次突然变热当成持续上涨。"),
  },
  strength: {
    label: L("Relative strength", "表现对比"),
    title: L("Target vs peers", "和同类公司的表现对比"),
    copy: L("This chart compares the target with peers. If only this name rises while peers lag, follow-through is usually less stable.", "这张图把目标股票和同类公司放在一起看。如果只有它自己上涨、同类公司没跟上，后续变化通常会更不稳定。"),
  },
  trend: {
    label: L("Price path", "价格轨迹"),
    title: L("Price path", "价格轨迹"),
    copy: L("This chart marks recent direction and average lines. Upward slope does not mean chase now — check distance to the prior high.", "这张图标出价格最近的方向和平均价格线。价格向上不等于现在就该追，先看它离前高还有多远。"),
  },
};

const AI_PROFILES = {
  steady: {
    name: L("Shen Yan", "沈砚"),
    label: L("Steady", "稳健派"),
    description: L("Buys only when the path is clear and rarely challenges.", "只在走势清晰时买入，很少下战书。"),
  },
  momentum: {
    name: L("Zhou Jiming", "周既明"),
    label: L("Momentum", "趋势派"),
    description: L("Follows recent direction and challenges when conviction is high.", "跟随近期方向，有把握时会主动交锋。"),
  },
  contrarian: {
    name: L("Bai Nanzhi", "白南枝"),
    label: L("Contrarian", "逆向派"),
    description: L("Fades the heat and likes to force disagreements.", "喜欢反着热度走，擅长制造分歧。"),
  },
};

function cloneScenario(scenario, patch) {
  return { ...scenario, ...patch, changes: { ...scenario.changes, ...(patch.changes || {}) }, clues: scenario.clues };
}

function withPackNote(scenario, packLabel) {
  return {
    ...scenario,
    note: L(
      `${scenario.note.en}${UI.en.packNoteSuffix.replace("{label}", packLabel.en)}`,
      `${scenario.note.zh}${UI.zh.packNoteSuffix.replace("{label}", packLabel.zh)}`,
    ),
  };
}

function buildPack(id, label, caseId, titles, outcomes) {
  return {
    id,
    label,
    caseId,
    scenarios: SCENARIO_BASE.map((scenario, index) => {
      const outcome = outcomes[index];
      const patched = cloneScenario(scenario, {
        title: titles[index],
        outcome,
        changes: { [scenario.stock]: outcome },
      });
      return withPackNote(patched, label);
    }),
  };
}

const CASE_PACKS = [
  {
    id: "recovery",
    label: L("Recovery · consumer thaw", "复苏期 · 消费回暖"),
    caseId: "CN-2024-041",
    scenarios: SCENARIO_BASE.map((scenario) => withPackNote(scenario, L("Recovery · consumer thaw", "复苏期 · 消费回暖"))),
  },
  buildPack(
    "swing",
    L("High volatility", "高波动期"),
    "CN-2022-118",
    [
      L("Sentiment flips, price chops", "情绪急转，价格开始来回摆动"),
      L("Cost pressure makes markets picky", "成本压力下，市场更挑剔"),
      L("Good news fails to hold heat", "好消息未能稳住热度"),
      L("Tech recovers, debate remains", "科技回暖，但分歧仍在"),
      L("Theme is hot, followers are few", "题材很热，跟随者不多"),
      L("Orders appear; market waits for proof", "订单出现，市场先看兑现"),
    ],
    [0.021, -0.071, 0.008, 0.056, -0.062, 0.013],
  ),
  buildPack(
    "rotation",
    L("Sector rotation", "行业轮动期"),
    "CN-2021-306",
    [
      L("Consumer thaws — will capital follow?", "消费转暖，资金是否愿意跟随"),
      L("Manufacturing softens; markets hunt defense", "制造走弱，市场寻找防守方向"),
      L("Pharma rebounds — can heat last?", "医药回升，热度能否持续"),
      L("Tech takes the baton first", "科技接棒，价格先行一步"),
      L("Consumer cools; other sectors preferred", "消费降温，其他行业更受青睐"),
      L("Manufacturing returns; orders are the clue", "制造回归，订单成为关键线索"),
    ],
    [0.036, -0.024, 0.041, 0.018, -0.011, 0.052],
  ),
];

const MAX_CHALLENGES = 3;
const MAX_DUEL_POINTS = 6;
const STARTING_CASH = 100000;
const LOT_SIZE = 100;
const MAX_ORDERS = 3;

const els = {
  lobbyScreen: document.querySelector("#lobby-screen"), lobbyForm: document.querySelector("#lobby-form"), playerAInput: document.querySelector("#player-a-input"), playerBInput: document.querySelector("#player-b-input"), playerBField: document.querySelector("#player-b-field"), packSelect: document.querySelector("#pack-select"), opponentSelect: document.querySelector("#opponent-select"), aiProfileField: document.querySelector("#ai-profile-field"), aiProfileSelect: document.querySelector("#ai-profile-select"), lobbyHelper: document.querySelector("#lobby-helper"), localRecordList: document.querySelector("#local-record-list"),
  caseId: document.querySelector("#case-id"), playerAName: document.querySelector("#player-a-name"), playerBName: document.querySelector("#player-b-name"),
  roundList: document.querySelector("#round-list"), roundLabel: document.querySelector("#round-label"), phaseLabel: document.querySelector("#phase-label"),
  stockName: document.querySelector("#stock-name"), sectorLabel: document.querySelector("#sector-label"), eventTitle: document.querySelector("#event-title"), eventCopy: document.querySelector("#event-copy"), marketNote: document.querySelector("#market-note"), quotePrice: document.querySelector("#quote-price"), quoteChange: document.querySelector("#quote-change"),
  priceChart: document.querySelector("#price-chart"), strengthChart: document.querySelector("#strength-chart"), clueList: document.querySelector("#clue-list"), marketBoardList: document.querySelector("#market-board-list"), caseTarget: document.querySelector("#case-target"), openTurn: document.querySelector("#open-turn"), actionHeading: document.querySelector("#action-heading"), actionDetail: document.querySelector("#action-detail"), investigationControls: document.querySelector("#investigation-controls"), investigationKicker: document.querySelector("#investigation-kicker"), investigationTitle: document.querySelector("#investigation-title"), advanceInvestigation: document.querySelector("#advance-investigation"), reviewFullBoard: document.querySelector("#review-full-board"),
  expandPriceChart: document.querySelector("#expand-price-chart"), expandRevealChart: document.querySelector("#expand-reveal-chart"), chartLightbox: document.querySelector("#chart-lightbox"), chartLightboxCanvas: document.querySelector("#chart-lightbox-canvas"), chartLightboxTitle: document.querySelector("#chart-lightbox-title"), chartLightboxKicker: document.querySelector("#chart-lightbox-kicker"), chartLightboxNote: document.querySelector("#chart-lightbox-note"), chartLightboxClose: document.querySelector("#chart-lightbox-close"),
  turnScreen: document.querySelector("#turn-screen"), turnBadge: document.querySelector("#turn-badge"), turnOverline: document.querySelector("#turn-overline"), backToBoard: document.querySelector("#back-to-board"), decisionForm: document.querySelector("#decision-form"), orderList: document.querySelector("#order-list"), addOrder: document.querySelector("#add-order"), orderHelper: document.querySelector("#order-helper"), orderSummary: document.querySelector("#order-summary"), lockDecision: document.querySelector("#lock-decision"),
  settlementScreen: document.querySelector("#settlement-screen"), settlementTitle: document.querySelector("#settlement-title"), actualOutcome: document.querySelector("#actual-outcome"), revealChart: document.querySelector("#reveal-chart"), settlementComparison: document.querySelector("#settlement-comparison"), settlementExplanation: document.querySelector("#settlement-explanation"), skipReveal: document.querySelector("#skip-reveal"), nextRound: document.querySelector("#next-round"),
  finalScreen: document.querySelector("#final-screen"), winnerTitle: document.querySelector("#winner-title"), winnerCopy: document.querySelector("#winner-copy"), finalScoreboard: document.querySelector("#final-scoreboard"), restartGame: document.querySelector("#restart-game"), returnLobby: document.querySelector("#return-lobby"),
  valueA: document.querySelector("#value-a"), valueB: document.querySelector("#value-b"), portfolioA: document.querySelector("#portfolio-a"), portfolioB: document.querySelector("#portfolio-b"), duelA: document.querySelector("#duel-a"), duelB: document.querySelector("#duel-b"),
  duelToggle: document.querySelector("#duel-toggle"), duelHint: document.querySelector("#duel-hint"),
};

let state;
let settlementRevealTimer = null;
let settlementRevealCount = 0;

function prefersReducedMotion() {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

function replayMotion(element, className, duration = 600, delay = 0) {
  if (!element || prefersReducedMotion()) return;
  window.setTimeout(() => {
    element.classList.remove(className);
    window.requestAnimationFrame(() => {
      element.classList.add(className);
      window.setTimeout(() => element.classList.remove(className), duration);
    });
  }, delay);
}

function animateBoardEntry() {
  [document.querySelector(".topbar"), document.querySelector(".player-strip"), document.querySelector(".main-evidence"), els.investigationControls]
    .forEach((element, index) => replayMotion(element, "board-enter", 560, index * 75));
}

function animateStockSwap() {
  replayMotion(document.querySelector(".main-evidence"), "stock-swap", 340);
  const quote = document.querySelector(".quote-block");
  if (!quote || prefersReducedMotion()) return;
  quote.classList.remove("is-ticking");
  window.requestAnimationFrame(() => {
    quote.classList.add("is-ticking");
    window.setTimeout(() => quote.classList.remove("is-ticking"), 420);
  });
}

function applyStaticI18n() {
  document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
  document.title = lang === "zh" ? "行情侦探社 | 双人对战" : "Market Detective Society | Duel";
  const meta = document.querySelector('meta[name="description"]');
  if (meta) meta.content = lang === "zh" ? "行情侦探社，双人 PVP 读图决策游戏。" : "Market Detective Society — a two-player chart-reading duel.";

  document.querySelectorAll("[data-i18n]").forEach((node) => {
    node.textContent = t(node.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-html]").forEach((node) => {
    node.innerHTML = t(node.dataset.i18nHtml);
  });
  document.querySelectorAll("[data-i18n-aria]").forEach((node) => {
    node.setAttribute("aria-label", t(node.dataset.i18nAria));
  });
  document.querySelectorAll("[data-brand-mark]").forEach((node) => {
    node.textContent = lang === "zh" ? "探" : "MD";
  });

  document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.lang === lang);
    btn.setAttribute("aria-pressed", btn.dataset.lang === lang ? "true" : "false");
  });

  const keepA = els.playerAInput.value;
  const keepB = els.playerBInput.value;
  const defaultsA = [UI.en.defaultPlayerA, UI.zh.defaultPlayerA];
  const defaultsB = [UI.en.defaultPlayerB, UI.zh.defaultPlayerB];
  if (!keepA || defaultsA.includes(keepA)) els.playerAInput.value = t("defaultPlayerA");
  if (!keepB || defaultsB.includes(keepB)) els.playerBInput.value = t("defaultPlayerB");

  const selectedPack = els.packSelect.value || state?.pack?.id || "recovery";
  els.packSelect.innerHTML = CASE_PACKS.map((pack) => `<option value="${pack.id}">${tx(pack.label)}</option>`).join("");
  els.packSelect.value = CASE_PACKS.some((pack) => pack.id === selectedPack) ? selectedPack : CASE_PACKS[0].id;
  syncLobbyFields();
  renderLocalRecords();
}

function setLang(next) {
  if (next !== "en" && next !== "zh") return;
  lang = next;
  try { window.localStorage.setItem(LANG_KEY, lang); } catch { /* ignore */ }
  applyStaticI18n();
  if (!state) return;
  if (!els.settlementScreen.classList.contains("hidden")) {
    settleRound(true);
    if (!els.chartLightbox.classList.contains("hidden")) paintLightboxChart();
    return;
  }
  if (!els.finalScreen.classList.contains("hidden")) {
    showFinal(true);
    return;
  }
  renderScenario();
  if (!els.turnScreen.classList.contains("hidden")) {
    const letter = state.turn === 0 ? "A" : "B";
    els.turnBadge.textContent = letter;
    els.turnOverline.textContent = t("sealChoice", { letter });
    renderOrderRows(readOrders());
    refreshDecisionControls(state.players[state.turn]);
  }
  if (!els.chartLightbox.classList.contains("hidden")) paintLightboxChart();
}

function freshPlayer(name) { return { name, cash: STARTING_CASH, lots: [], predictions: [], decisions: [], duelPoints: 0, challengesLeft: MAX_CHALLENGES }; }
function packById(id) { return CASE_PACKS.find((pack) => pack.id === id) || CASE_PACKS[0]; }
function initialState(options = {}) {
  const pack = packById(options.packId);
  const aiProfile = options.aiProfile || "steady";
  const opponentName = options.mode === "ai"
    ? `AI · ${tx(AI_PROFILES[aiProfile].name)}`
    : options.playerB || t("defaultPlayerB");
  return {
    round: 0, turn: 0, decisions: {}, drafts: {}, investigationStep: 0,
    players: [freshPlayer(options.playerA || t("defaultPlayerA")), freshPlayer(opponentName)],
    prices: Object.fromEntries(STOCKS.map((stock) => [stock.id, historicalCandles(stock.id, 0).at(-1).close])),
    pack, focusStock: pack.scenarios[0].stock, mode: options.mode || "friend", aiProfile,
  };
}
function formatMoney(value) { return `¥${value.toFixed(2)}`; }
function currentScenario() {
  const authored = state.pack.scenarios[state.round];
  const changes = Object.fromEntries(STOCKS.map((stock) => [stock.id, historicalChange(stock.id)]));
  return { ...authored, changes, outcome: changes[authored.stock] };
}
function stockById(id) { return STOCKS.find((stock) => stock.id === id); }
function portfolioValue(player) { return player.cash + player.lots.reduce((sum, lot) => sum + lot.units * state.prices[lot.stock], 0); }
function percent(value) { return `${value >= 0 ? "+" : ""}${(value * 100).toFixed(2)}%`; }
function marketPath(stockId) { return scaledCandles(stockId, historicalCandles(stockId)).map((candle) => candle.close); }

function renderRoundList() {
  els.roundList.innerHTML = Array.from({ length: state.pack.scenarios.length }, (_, index) => {
    const cls = index < state.round ? "done" : index === state.round ? "active" : "";
    return `<li class="${cls}">${t("roundN", { n: String(index + 1).padStart(2, "0") })}</li>`;
  }).join("");
}

function renderPlayers() {
  state.players.forEach((player, index) => {
    const value = portfolioValue(player);
    const labels = player.lots.map((lot) => t("sharesLine", {
      name: tx(stockById(lot.stock).name),
      units: lot.units,
      value: formatMoney(lot.units * state.prices[lot.stock]),
    }));
    (index === 0 ? els.valueA : els.valueB).textContent = formatMoney(value);
    (index === 0 ? els.portfolioA : els.portfolioB).textContent = labels.length
      ? t("cashAndLots", { cash: formatMoney(player.cash), lots: labels.join(" / ") })
      : t("cashOnly", { cash: formatMoney(player.cash) });
    const duelScore = Math.min(player.duelPoints, MAX_DUEL_POINTS) / MAX_DUEL_POINTS * 10;
    (index === 0 ? els.duelA : els.duelB).textContent = t("duelCount", { count: player.duelPoints, score: duelScore.toFixed(1) });
  });
  els.playerAName.textContent = state.players[0].name;
  els.playerBName.textContent = state.players[1].name;
}

function drawCandleChart(canvas, candles, reveal = false, future = [], revealedCount = future.length) {
  const ctx = canvas.getContext("2d"); const dpr = window.devicePixelRatio || 1; const w = canvas.clientWidth || 960; const h = canvas.clientHeight || 370;
  if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) { canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); }
  ctx.clearRect(0, 0, w, h);
  const visibleFuture = reveal ? future.slice(0, revealedCount) : [];
  const domainCandles = reveal ? [...candles, ...future] : candles; const min = Math.min(...domainCandles.map((candle) => candle.low)) * .985; const max = Math.max(...domainCandles.map((candle) => candle.high)) * 1.015;
  const pad = { left: 16, right: 16, top: 16, bottom: 23 }; const plotW = w - pad.left - pad.right; const plotH = h - pad.top - pad.bottom;
  const y = (value) => pad.top + ((max - value) / (max - min)) * plotH;
  const slot = plotW / (candles.length + future.length); const bodyW = Math.max(2, Math.min(11, slot * .58));
  ctx.strokeStyle = "rgba(255, 255, 255, .14)"; ctx.lineWidth = 1;
  for (let index = 0; index < 4; index += 1) { const gridY = pad.top + (plotH / 3) * index; ctx.beginPath(); ctx.moveTo(pad.left, gridY); ctx.lineTo(w - pad.right, gridY); ctx.stroke(); }
  const drawCandle = (candle, index, muted = false) => {
    const x = pad.left + slot * (index + .5); const rising = candle.close >= candle.open; const color = muted ? "rgba(123, 47, 255, .5)" : rising ? "#00f5d4" : "#ff6b35";
    ctx.strokeStyle = color; ctx.lineWidth = 1.25; ctx.beginPath(); ctx.moveTo(x, y(candle.high)); ctx.lineTo(x, y(candle.low)); ctx.stroke();
    const top = y(Math.max(candle.open, candle.close)); const height = Math.max(2, Math.abs(y(candle.open) - y(candle.close))); ctx.fillStyle = color; ctx.fillRect(x - bodyW / 2, top, bodyW, height);
  };
  candles.forEach((candle, index) => drawCandle(candle, index));
  if (reveal) visibleFuture.forEach((candle, index) => drawCandle(candle, candles.length + index));
  if (!reveal && future.length) {
    const sealX = pad.left + slot * candles.length; ctx.save(); ctx.setLineDash([5, 5]); ctx.strokeStyle = "rgba(255, 58, 242, .9)"; ctx.beginPath(); ctx.moveTo(sealX, pad.top); ctx.lineTo(sealX, h - pad.bottom); ctx.stroke(); ctx.restore();
  }
  const closes = candles.map((candle) => candle.close); const average = (size) => closes.map((_, index) => index < size - 1 ? null : closes.slice(index - size + 1, index + 1).reduce((sum, value) => sum + value, 0) / size);
  [[average(5), "rgba(255, 58, 242, .92)"], [average(10), "rgba(255, 230, 0, .95)"]].forEach(([values, color]) => {
    ctx.beginPath(); let started = false; values.forEach((value, index) => { if (value == null) return; const x = pad.left + slot * (index + .5); if (!started) { ctx.moveTo(x, y(value)); started = true; } else ctx.lineTo(x, y(value)); }); ctx.strokeStyle = color; ctx.lineWidth = 1.35; ctx.stroke();
  });
  ctx.fillStyle = "rgba(255, 255, 255, .68)"; ctx.font = "10px DM Sans, ui-monospace, monospace"; ctx.fillText(max.toFixed(2), pad.left, 11); ctx.fillText(min.toFixed(2), pad.left, h - 6);
}

function drawLineChart(canvas, values, color, reveal = false, future = []) {
  const ctx = canvas.getContext("2d"); const dpr = window.devicePixelRatio || 1; const w = canvas.clientWidth || 960; const h = canvas.clientHeight || 370;
  if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) { canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); }
  ctx.clearRect(0, 0, w, h);
  const all = [...values, ...future]; const min = Math.min(...all) * .98; const max = Math.max(...all) * 1.02; const pad = { left: 16, right: 16, top: 16, bottom: 23 }; const plotW = w - pad.left - pad.right; const plotH = h - pad.top - pad.bottom;
  ctx.strokeStyle = "rgba(255, 255, 255, .14)"; ctx.lineWidth = 1;
  for (let i = 0; i < 4; i += 1) { const y = pad.top + (plotH / 3) * i; ctx.beginPath(); ctx.moveTo(pad.left, y); ctx.lineTo(w - pad.right, y); ctx.stroke(); }
  const point = (value, index, length) => ({ x: pad.left + (plotW * index) / Math.max(length - 1, 1), y: pad.top + ((max - value) / (max - min)) * plotH });
  ctx.beginPath(); values.forEach((value, index) => { const p = point(value, index, values.length + future.length); index ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y); }); ctx.strokeStyle = color; ctx.lineWidth = 2.4; ctx.stroke();
  ctx.fillStyle = color; const last = point(values.at(-1), values.length - 1, values.length + future.length); ctx.beginPath(); ctx.arc(last.x, last.y, 3.4, 0, Math.PI * 2); ctx.fill();
  if (reveal && future.length) { ctx.beginPath(); future.forEach((value, index) => { const p = point(value, values.length + index, values.length + future.length); ctx.lineTo(p.x, p.y); }); ctx.strokeStyle = "#00f5d4"; ctx.lineWidth = 2.4; ctx.stroke(); }
  if (!reveal && future.length) { ctx.setLineDash([5, 5]); ctx.beginPath(); ctx.moveTo(last.x, last.y); ctx.lineTo(w - pad.right, last.y); ctx.strokeStyle = "rgba(255, 58, 242, .9)"; ctx.stroke(); ctx.setLineDash([]); }
  ctx.fillStyle = "rgba(255, 255, 255, .68)"; ctx.font = "10px DM Sans, ui-monospace, monospace"; ctx.fillText(max.toFixed(2), pad.left, 11); ctx.fillText(min.toFixed(2), pad.left, h - 6);
}

function drawBars(canvas, values, color) {
  const ctx = canvas.getContext("2d"); const dpr = window.devicePixelRatio || 1; const cssW = canvas.clientWidth || 660; const cssH = canvas.clientHeight || 235;
  if (canvas.width !== Math.round(cssW * dpr) || canvas.height !== Math.round(cssH * dpr)) { canvas.width = Math.round(cssW * dpr); canvas.height = Math.round(cssH * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); }
  ctx.clearRect(0, 0, cssW, cssH); const max = Math.max(...values); const gap = 8; const barW = (cssW - gap * (values.length + 1)) / values.length;
  values.forEach((value, index) => { const height = (value / max) * (cssH - 24); const x = gap + index * (barW + gap); const y = cssH - 16 - height; ctx.fillStyle = index > values.length - 4 ? color : "rgba(255, 255, 255, .16)"; ctx.fillRect(x, y, barW, height); });
  ctx.fillStyle = "rgba(255, 255, 255, .68)"; ctx.font = "10px DM Sans, ui-monospace"; ctx.fillText(t("volumeLabel"), 8, 11);
}

function drawStrengthChart(canvas) {
  const values = [0.9, 1.2, .7, 1.42, 1.05, 1.34, 1.22];
  drawLineChart(canvas, values, "#ff3af2");
}

function renderScenario() {
  const scenario = currentScenario(); const targetStock = stockById(scenario.stock); const stock = stockById(state.focusStock); const path = marketPath(stock.id); const quoteChange = (path.at(-1) - path.at(-2)) / path.at(-2); const focusedTarget = stock.id === targetStock.id;
  els.roundLabel.textContent = t("roundOf", { current: state.round + 1, total: state.pack.scenarios.length });
  els.phaseLabel.textContent = t("phaseCluesOpen");
  els.caseId.textContent = state.pack.caseId;
  els.stockName.textContent = t("viewing", { code: stock.code, name: tx(stock.name) });
  els.sectorLabel.textContent = t("sectorOf", { sector: tx(stock.sector) });
  els.eventTitle.textContent = focusedTarget ? tx(scenario.title) : t("pricePathOf", { name: tx(stock.name) });
  els.eventCopy.textContent = focusedTarget ? tx(scenario.event) : t("freeTradeNote");
  els.marketNote.textContent = focusedTarget ? tx(scenario.note) : t("nonTargetNote");
  els.quotePrice.textContent = path.at(-1).toFixed(2);
  els.quoteChange.textContent = percent(quoteChange);
  els.quoteChange.className = quoteChange >= 0 ? "positive" : "negative";
  els.caseTarget.textContent = t("caseTarget", { name: tx(targetStock.name) });
  drawCandleChart(els.priceChart, scaledCandles(stock.id, historicalCandles(stock.id)), false, scaledCandles(stock.id, revealedCandles(stock.id)));
  drawStrengthChart(els.strengthChart);
  renderRoundList();
  renderPlayers();
  renderMarketBoard();
  els.clueList.innerHTML = scenario.clues.map((clue, index) => `<article class="clue-card clue-${index + 1} ${index < state.investigationStep ? "revealed" : ""}"><span class="clue-icon" aria-hidden="true">${clue.icon}</span><div><p>${tx(clue.label)}</p><strong>${tx(clue.text)}</strong></div></article>`).join("");
  renderInvestigationState();
  updateActionCopy();
}

function renderInvestigationState() {
  const step = Math.min(state.investigationStep, 4);
  document.querySelector("#game-main").dataset.investigationStep = String(step);
  const labels = [t("caseBrief"), t("evidenceOne"), t("evidenceTwo"), t("evidenceThree"), t("fullBoard")];
  els.investigationKicker.textContent = labels[step];
  els.investigationTitle.textContent = step === 0 ? t("caseBriefTitle") : step === 4 ? t("fullBoardTitle") : t("evidenceTitle");
  els.advanceInvestigation.textContent = step === 0 ? t("openFirstClue") : step < 3 ? t("openNextClue") : step === 3 ? t("openFullBoard") : t("fullBoardReady");
  els.advanceInvestigation.disabled = step === 4;
  els.reviewFullBoard.textContent = t("viewFullBoard");
  els.reviewFullBoard.hidden = step === 4;
  els.openTurn.disabled = step < 4;
}

function advanceInvestigation() {
  state.investigationStep = Math.min(4, state.investigationStep + 1);
  renderScenario();
  replayMotion(els.investigationControls, "board-enter", 360);
}

function showFullBoard() {
  state.investigationStep = 4;
  renderScenario();
  animateBoardEntry();
}

function renderMarketBoard() {
  els.marketBoardList.innerHTML = STOCKS.map((stock) => {
    const path = marketPath(stock.id); const change = (path.at(-1) - path.at(-2)) / path.at(-2); const active = stock.id === state.focusStock; const target = stock.id === currentScenario().stock;
    return `<button class="market-stock ${active ? "active" : ""}" data-stock-id="${stock.id}" type="button"><span class="market-stock-title"><i style="background:${stock.color}"></i><span>${tx(stock.name)}</span>${target ? `<em>${t("caseTag")}</em>` : ""}</span><strong>${path.at(-1).toFixed(2)}</strong><small class="${change >= 0 ? "positive" : "negative"}">${percent(change)} · ${t("viewPath")}</small></button>`;
  }).join("");
}

function updateActionCopy() {
  if (state.mode === "ai" && state.turn === 1) {
    els.actionHeading.textContent = t("aiThinking", { name: state.players[1].name });
    els.actionDetail.textContent = t("aiThinkingDetail");
    els.openTurn.textContent = t("revealAi");
    return;
  }
  const letter = state.turn === 0 ? "A" : "B";
  const hasDraft = Boolean(state.drafts[state.turn]);
  els.actionHeading.textContent = t("sealChoice", { letter });
  els.actionDetail.textContent = hasDraft ? t("draftSaved") : state.turn === 0 ? t("turnAFirst") : t("turnBNext");
  els.openTurn.textContent = hasDraft ? t("continueSeal", { letter }) : t("startSeal", { letter });
}

function openTurn() {
  if (state.mode === "ai" && state.turn === 1) { recordAiDecision(); return; }
  const playerIndex = state.turn; const player = state.players[playerIndex];
  els.turnScreen.classList.remove("hidden");
  replayMotion(els.turnScreen, "stage-open", 420);
  els.decisionForm.classList.remove("is-sealed");
  els.lockDecision.classList.remove("sealed");
  els.lockDecision.textContent = t("lockDecision");
  els.turnBadge.textContent = playerIndex === 0 ? "A" : "B";
  els.turnOverline.textContent = t("sealChoice", { letter: playerIndex === 0 ? "A" : "B" });
  const draft = state.drafts[playerIndex];
  els.decisionForm.reset();
  if (draft) {
    els.decisionForm.querySelector(`input[name="forecast"][value="${draft.forecast}"]`).checked = true;
    renderOrderRows(draft.orders);
    els.duelToggle.checked = draft.challenge;
  } else {
    renderOrderRows([]);
    els.duelToggle.checked = false;
  }
  refreshDecisionControls(player);
}

function readDraft() {
  const form = new FormData(els.decisionForm);
  return { forecast: form.get("forecast"), orders: readOrders(), challenge: form.get("duel") === "challenge" };
}

function saveDraft() { state.drafts[state.turn] = readDraft(); }

function returnToBoard() {
  saveDraft();
  els.turnScreen.classList.add("hidden");
  renderScenario();
}

function ownedUnits(player, stockId) { return player.lots.filter((lot) => lot.stock === stockId).reduce((sum, lot) => sum + lot.units, 0); }

function orderOptions(selectedStock) {
  return STOCKS.map((stock) => {
    const label = `${stock.code} · ${tx(stock.name)}`;
    return `<option value="${stock.id}" title="${label}" ${stock.id === selectedStock ? "selected" : ""}>${label}</option>`;
  }).join("");
}

function renderOrderRows(orders = []) {
  els.orderList.innerHTML = orders.map((order, index) => `<div class="order-row">
    <select data-order-side aria-label="${t("orderSide")}">
      <option value="buy" ${order.side === "buy" ? "selected" : ""}>${t("actionBuy")}</option>
      <option value="sell" ${order.side === "sell" ? "selected" : ""}>${t("actionSell")}</option>
    </select>
    <select data-order-stock aria-label="${t("orderSymbol")}">${orderOptions(order.stock)}</select>
    <input data-order-quantity aria-label="${t("orderQuantity")}" type="number" min="${LOT_SIZE}" step="${LOT_SIZE}" inputmode="numeric" value="${order.quantity}" />
    <button class="remove-order" type="button" data-remove-order="${index}" aria-label="${t("removeOrder")}">${t("removeOrder")}</button>
  </div>`).join("");
  els.addOrder.textContent = t("addOrder");
  els.addOrder.disabled = orders.length >= MAX_ORDERS;
  els.orderHelper.textContent = t("tradeBasketHelp", { max: MAX_ORDERS });
}

let chartLightboxMode = "board";
let chartLightboxLastFocus = null;

function paintLightboxChart() {
  if (!state || !els.chartLightboxCanvas) return;
  if (chartLightboxMode === "reveal") {
    const targetStock = stockById(currentScenario().stock);
    const { history, future } = settlementChartData();
    const count = settlementRevealCount || future.length;
    drawCandleChart(els.chartLightboxCanvas, history, true, future, count);
    els.chartLightboxKicker.textContent = t("settlementLabel");
    els.chartLightboxTitle.textContent = t("chartLightboxTitle", { code: targetStock.code, name: tx(targetStock.name) });
    els.chartLightboxNote.textContent = t("marketDataNote");
    return;
  }
  const stock = stockById(state.focusStock);
  drawCandleChart(
    els.chartLightboxCanvas,
    scaledCandles(stock.id, historicalCandles(stock.id)),
    false,
    scaledCandles(stock.id, revealedCandles(stock.id)),
  );
  els.chartLightboxKicker.textContent = t("chartLightboxKicker");
  els.chartLightboxTitle.textContent = t("chartLightboxTitle", { code: stock.code, name: tx(stock.name) });
  els.chartLightboxNote.textContent = t("marketDataNote");
}

function openChartLightbox(mode = "board") {
  if (!state || !els.chartLightbox) return;
  chartLightboxMode = mode;
  chartLightboxLastFocus = document.activeElement;
  els.chartLightbox.classList.remove("hidden");
  document.body.style.overflow = "hidden";
  paintLightboxChart();
  window.requestAnimationFrame(() => els.chartLightboxClose?.focus());
}

function closeChartLightbox() {
  if (!els.chartLightbox || els.chartLightbox.classList.contains("hidden")) return;
  els.chartLightbox.classList.add("hidden");
  document.body.style.overflow = "";
  if (chartLightboxLastFocus && typeof chartLightboxLastFocus.focus === "function") {
    chartLightboxLastFocus.focus();
  }
}

function readOrders() {
  return [...els.orderList.querySelectorAll(".order-row")].map((row) => ({
    side: row.querySelector("[data-order-side]").value,
    stock: row.querySelector("[data-order-stock]").value,
    quantity: Number(row.querySelector("[data-order-quantity]").value),
  }));
}

function orderTotals(orders) {
  return orders.reduce((totals, order) => {
    const value = (state.prices[order.stock] || 0) * (Number.isFinite(order.quantity) ? order.quantity : 0);
    if (order.side === "sell") totals.proceeds += value;
    if (order.side === "buy") totals.cost += value;
    return totals;
  }, { proceeds: 0, cost: 0 });
}

function ordersError(player, orders) {
  if (orders.length > MAX_ORDERS) return t("orderLimit", { max: MAX_ORDERS });
  const seenStocks = new Set();
  const sellQuantities = {};
  for (const order of orders) {
    if (!stockById(order.stock) || (order.side !== "buy" && order.side !== "sell")) return t("orderLimit", { max: MAX_ORDERS });
    if (seenStocks.has(order.stock)) return t("duplicateOrder");
    seenStocks.add(order.stock);
    if (!Number.isInteger(order.quantity) || order.quantity < LOT_SIZE || order.quantity % LOT_SIZE !== 0) return t("qtyError", { lot: LOT_SIZE });
    if (order.side === "sell") sellQuantities[order.stock] = (sellQuantities[order.stock] || 0) + order.quantity;
  }
  for (const [stockId, quantity] of Object.entries(sellQuantities)) {
    const units = ownedUnits(player, stockId);
    if (units < quantity) return t("sellShort", { name: tx(stockById(stockId).name), units, qty: quantity });
  }
  const { proceeds, cost } = orderTotals(orders);
  const availableCash = player.cash + proceeds;
  return cost <= availableCash ? "" : t("basketCashShort", { cost: formatMoney(cost), cash: formatMoney(availableCash) });
}

function refreshDecisionControls(player) {
  const orders = readOrders();
  const error = ordersError(player, orders);
  const { proceeds, cost } = orderTotals(orders);
  els.addOrder.disabled = orders.length >= MAX_ORDERS;
  els.orderSummary.textContent = error || (orders.length
    ? t("orderSummary", { proceeds: formatMoney(proceeds), cost: formatMoney(cost), cash: formatMoney(player.cash + proceeds - cost) })
    : t("orderEmpty"));
  els.orderSummary.classList.toggle("invalid", Boolean(error));
  els.lockDecision.disabled = Boolean(error);
  els.duelToggle.disabled = player.challengesLeft === 0;
  if (player.challengesLeft === 0) els.duelToggle.checked = false;
  els.duelHint.textContent = player.challengesLeft > 0 ? t("duelHintLeft", { n: player.challengesLeft }) : t("duelHintGone");
}

function recordDecision(event) {
  event.preventDefault(); const form = new FormData(els.decisionForm); const player = state.players[state.turn]; const orders = readOrders();
  if (ordersError(player, orders)) { refreshDecisionControls(player); return; }
  state.decisions[state.turn] = { forecast: form.get("forecast"), orders, challenge: form.get("duel") === "challenge" };
  delete state.drafts[state.turn];
  els.lockDecision.textContent = t("sealedDecision");
  els.lockDecision.disabled = true;
  els.lockDecision.classList.add("sealed");
  els.decisionForm.classList.add("is-sealed");
  window.setTimeout(() => {
    els.turnScreen.classList.add("hidden");
    els.lockDecision.classList.remove("sealed");
    els.decisionForm.classList.remove("is-sealed");
    if (state.turn === 0) { state.turn = 1; updateActionCopy(); } else { settleRound(); }
  }, prefersReducedMotion() ? 0 : 420);
}

function momentumForecast() {
  const path = marketPath(currentScenario().stock); const move = (path.at(-1) - path.at(-5)) / path.at(-5);
  return move > .018 ? "up" : move < -.018 ? "down" : "flat";
}

function recordAiDecision() {
  const profile = state.aiProfile; const momentum = momentumForecast(); const forecast = profile === "contrarian" ? (momentum === "up" ? "down" : momentum === "down" ? "up" : "flat") : momentum;
  const player = state.players[1]; const stock = currentScenario().stock; const action = forecast === "up" && player.cash >= state.prices[stock] * LOT_SIZE ? "buy" : "hold";
  state.decisions[1] = { forecast, orders: action === "buy" ? [{ side: "buy", stock, quantity: LOT_SIZE }] : [], challenge: profile === "momentum" && forecast !== "flat" && player.challengesLeft > 0 };
  settleRound();
}

function executeOrders(player, orders) {
  if (ordersError(player, orders)) return;
  orders.filter((order) => order.side === "sell").forEach((order) => {
    let remaining = order.quantity;
    player.lots = player.lots.flatMap((lot) => {
      if (lot.stock !== order.stock || remaining === 0) return [lot];
      const sold = Math.min(lot.units, remaining); remaining -= sold;
      return lot.units === sold ? [] : [{ ...lot, units: lot.units - sold }];
    });
    player.cash += state.prices[order.stock] * order.quantity;
  });
  orders.filter((order) => order.side === "buy").forEach((order) => {
    player.cash -= state.prices[order.stock] * order.quantity;
    player.lots.push({ stock: order.stock, units: order.quantity });
  });
}

function outcomeLabel(returnValue) { return returnValue > .015 ? "up" : returnValue < -.015 ? "down" : "flat"; }
function forecastLabel(code) { return code === "up" ? t("outcomeUp") : code === "down" ? t("outcomeDown") : t("outcomeFlat"); }

function resolveDuel(actual) {
  const [firstDecision, secondDecision] = [state.decisions[0], state.decisions[1]];
  const predictionsDiffer = firstDecision.forecast !== secondDecision.forecast;
  const challengers = [firstDecision, secondDecision].filter((decision) => decision.challenge);
  if (!predictionsDiffer || challengers.length === 0) {
    return { active: false, summary: challengers.length ? t("duelSame") : t("duelNone") };
  }

  [0, 1].forEach((index) => {
    if (state.decisions[index].challenge) state.players[index].challengesLeft -= 1;
  });
  const winnerIndex = [firstDecision, secondDecision].findIndex((decision) => decision.forecast === actual);
  if (winnerIndex < 0) return { active: true, summary: t("duelBothMiss") };
  state.players[winnerIndex].duelPoints += 1;
  return { active: true, winnerIndex, summary: t("duelWinner", { letter: winnerIndex === 0 ? "A" : "B" }) };
}

function settlementChartData() {
  const targetStock = stockById(currentScenario().stock);
  const settlementAnchor = state._lastSettlementPrices?.[targetStock.id] ?? state.prices[targetStock.id];
  return {
    history: scaledCandles(targetStock.id, historicalCandles(targetStock.id), settlementAnchor),
    future: scaledCandles(targetStock.id, revealedCandles(targetStock.id), settlementAnchor),
  };
}

function drawSettlementChart(revealedCount) {
  settlementRevealCount = revealedCount;
  const { history, future } = settlementChartData();
  drawCandleChart(els.revealChart, history, true, future, revealedCount);
  if (!els.chartLightbox.classList.contains("hidden") && chartLightboxMode === "reveal") paintLightboxChart();
}

function stopSettlementReveal() {
  if (settlementRevealTimer) window.clearTimeout(settlementRevealTimer);
  settlementRevealTimer = null;
  els.skipReveal.hidden = true;
  els.revealChart.parentElement?.classList.remove("is-sequencing");
}

function showAllSettlementMoves() {
  stopSettlementReveal();
  drawSettlementChart(settlementChartData().future.length);
}

function startSettlementReveal() {
  stopSettlementReveal();
  const total = settlementChartData().future.length;
  if (prefersReducedMotion()) { drawSettlementChart(total); return; }
  let revealedCount = 0;
  els.skipReveal.textContent = t("showAllMoves");
  els.skipReveal.hidden = false;
  els.revealChart.parentElement?.classList.add("is-sequencing");
  drawSettlementChart(revealedCount);
  const revealNext = () => {
    revealedCount += 1;
    drawSettlementChart(revealedCount);
    if (revealedCount < total) {
      settlementRevealTimer = window.setTimeout(revealNext, 200);
    } else {
      stopSettlementReveal();
    }
  };
  settlementRevealTimer = window.setTimeout(revealNext, 200);
}

function settleRound(refreshOnly = false) {
  const scenario = currentScenario(); const targetStock = stockById(scenario.stock); const actual = outcomeLabel(scenario.outcome);

  if (!refreshOnly) {
    state._lastSettlementPrices = { ...state.prices };
    state.players.forEach((player, index) => {
      const decision = state.decisions[index];
      executeOrders(player, decision.orders);
      const correct = decision.forecast === actual;
      player.predictions.push(correct);
      player.decisions.push({ ...decision, correct });
    });
    state._lastDuel = resolveDuel(actual);
    Object.entries(scenario.changes).forEach(([id, change]) => { state.prices[id] *= 1 + change; });
  }

  const duel = state._lastDuel || { active: false, summary: t("duelNone") };
  renderPlayers();
  els.phaseLabel.textContent = t("phaseRevealed");
  els.settlementScreen.classList.remove("hidden");
  els.settlementTitle.textContent = t("revealedTitle", { name: tx(targetStock.name) });
  els.actualOutcome.textContent = `${forecastLabel(actual)} ${percent(scenario.outcome)}`;
  els.actualOutcome.className = `outcome-badge ${scenario.outcome >= 0 ? "positive" : "negative"}`;
  startSettlementReveal();
  els.settlementComparison.innerHTML = `${state.players.map((player, index) => {
    const decision = player.decisions.at(-1);
    const tradeLabel = decision.orders.length
      ? decision.orders.map((order) => `${order.side === "buy" ? t("actionBuy") : t("actionSell")} ${t("tradeLine", { name: tx(stockById(order.stock).name), qty: order.quantity })}`).join(" / ")
      : t("noRebalance");
    return `<div class="comparison-row"><span>${t("detectiveGuess", { letter: index === 0 ? "A" : "B", forecast: forecastLabel(decision.forecast) })}</span><strong class="${decision.correct ? "correct" : "wrong"}">${decision.correct ? t("guessed") : t("missed")}</strong></div><div class="comparison-row"><span>${t("accountMove")}</span><strong>${tradeLabel}</strong></div>`;
  }).join("")}<div class="duel-result ${duel.active ? "active" : ""}"><span>${t("duelResult")}</span><strong>${duel.summary}</strong></div>`;
  els.settlementExplanation.textContent = tx(scenario.explanation);
  els.nextRound.textContent = state.round === state.pack.scenarios.length - 1 ? t("finalReport") : t("nextRound");
}

function finalScore(player) {
  const returnRate = (portfolioValue(player) - STARTING_CASH) / STARTING_CASH; const returnScore = Math.max(0, Math.min(65, ((returnRate + .15) / .30) * 65)); const accuracy = player.predictions.filter(Boolean).length / state.pack.scenarios.length; const accuracyScore = accuracy * 25; const duelScore = Math.min(player.duelPoints, MAX_DUEL_POINTS) / MAX_DUEL_POINTS * 10;
  return { total: returnScore + accuracyScore + duelScore, returnRate, returnScore, accuracy, accuracyScore, duelScore, value: portfolioValue(player) };
}

function nextRound() {
  stopSettlementReveal();
  els.settlementScreen.classList.add("hidden");
  if (state.round === state.pack.scenarios.length - 1) { showFinal(); return; }
  state.round += 1; state.turn = 0; state.decisions = {}; state.drafts = {}; state._lastDuel = null; state.investigationStep = 0; state.focusStock = currentScenario().stock; renderScenario(); animateBoardEntry();
}

function showFinal(refreshOnly = false) {
  const scores = state.players.map(finalScore);
  const winnerIndex = scores[0].total === scores[1].total ? scores[0].value >= scores[1].value ? 0 : 1 : scores[0].total > scores[1].total ? 0 : 1;
  const winner = state.players[winnerIndex];
  els.finalScreen.classList.remove("hidden");
  els.winnerTitle.textContent = t("winnerTitle", { letter: winnerIndex === 0 ? "A" : "B" });
  els.winnerCopy.textContent = t("winnerCopy", { name: winner.name });
  els.finalScoreboard.innerHTML = state.players.map((player, index) => {
    const score = scores[index];
    return `<article class="score-card ${index === winnerIndex ? "winner" : ""}"><p>${t("scoreCard", { letter: index === 0 ? "A" : "B" })}</p><h3>${player.name}</h3><strong class="score-main">${t("scoreMain", { score: score.total.toFixed(1) })}</strong><div class="score-details"><span>${t("endAssets", { value: formatMoney(score.value) })}</span><span>${t("returnRate", { rate: percent(score.returnRate) })}</span><span>${t("returnPts", { score: score.returnScore.toFixed(1) })}</span><span>${t("hitPts", { score: score.accuracyScore.toFixed(1) })}</span><span>${t("duelPts", { score: score.duelScore.toFixed(1) })}</span></div></article>`;
  }).join("");
  if (!refreshOnly) saveLocalRecords(scores);
}

function localRecords() {
  try { return JSON.parse(window.localStorage.getItem("market-detective-records") || "[]"); } catch { return []; }
}

function recordPackLabel(record) {
  if (record.packId) {
    const pack = packById(record.packId);
    return pack ? tx(pack.label) : (record.pack || "");
  }
  const found = CASE_PACKS.find((pack) => pack.label.en === record.pack || pack.label.zh === record.pack);
  return found ? tx(found.label) : (record.pack || "");
}

function renderLocalRecords() {
  const records = localRecords().sort((first, second) => second.score - first.score).slice(0, 5);
  els.localRecordList.innerHTML = records.length
    ? records.map((record, index) => `<li><span>${index + 1}. ${record.name}</span><strong>${t("scorePts", { score: record.score.toFixed(1) })}</strong><small>${recordPackLabel(record)}</small></li>`).join("")
    : `<li class="empty-record">${t("emptyRecord")}</li>`;
}

function saveLocalRecords(scores) {
  const records = [
    ...localRecords(),
    ...state.players.map((player, index) => ({
      name: player.name,
      score: scores[index].total,
      packId: state.pack.id,
      pack: tx(state.pack.label),
    })),
  ].sort((first, second) => second.score - first.score).slice(0, 20);
  try { window.localStorage.setItem("market-detective-records", JSON.stringify(records)); } catch { /* ignore */ }
}

function syncLobbyFields() {
  const ai = els.opponentSelect.value === "ai";
  const profile = AI_PROFILES[els.aiProfileSelect.value];
  els.playerBField.classList.toggle("hidden", ai);
  els.aiProfileField.classList.toggle("hidden", !ai);
  els.playerBInput.required = !ai;
  els.lobbyHelper.textContent = ai
    ? t("lobbyHelperAi", { label: tx(profile.label), description: tx(profile.description) })
    : t("lobbyHelperFriend");
}

function showLobby() {
  els.lobbyScreen.classList.remove("hidden");
  renderLocalRecords();
  syncLobbyFields();
}

function startGame(options) {
  state = initialState(options);
  stopSettlementReveal();
  els.finalScreen.classList.add("hidden");
  els.settlementScreen.classList.add("hidden");
  els.lobbyScreen.classList.add("hidden");
  renderScenario();
  animateBoardEntry();
}

function beginFromLobby(event) {
  event.preventDefault();
  const form = new FormData(els.lobbyForm);
  const mode = form.get("opponent");
  startGame({
    playerA: form.get("playerA").trim(),
    playerB: form.get("playerB").trim(),
    packId: form.get("pack"),
    mode,
    aiProfile: form.get("aiProfile"),
  });
}

els.openTurn.addEventListener("click", openTurn);
function syncDecisionForm() { refreshDecisionControls(state.players[state.turn]); saveDraft(); }
els.decisionForm.addEventListener("input", syncDecisionForm);
els.decisionForm.addEventListener("change", syncDecisionForm);
els.addOrder.addEventListener("click", () => {
  const orders = readOrders();
  if (orders.length >= MAX_ORDERS) return;
  renderOrderRows([...orders, { side: "buy", stock: state.focusStock, quantity: LOT_SIZE }]);
  syncDecisionForm();
});
els.orderList.addEventListener("click", (event) => {
  const button = event.target.closest("[data-remove-order]");
  if (!button) return;
  const orders = readOrders();
  orders.splice(Number(button.dataset.removeOrder), 1);
  renderOrderRows(orders);
  syncDecisionForm();
});
els.decisionForm.addEventListener("submit", recordDecision);
els.backToBoard.addEventListener("click", returnToBoard);
els.advanceInvestigation.addEventListener("click", advanceInvestigation);
els.reviewFullBoard.addEventListener("click", showFullBoard);
els.skipReveal.addEventListener("click", showAllSettlementMoves);
els.nextRound.addEventListener("click", nextRound);
els.restartGame.addEventListener("click", () => startGame({
  playerA: state.players[0].name,
  playerB: state.players[1].name.replace(/^AI · /, ""),
  packId: state.pack.id,
  mode: state.mode,
  aiProfile: state.aiProfile,
}));
els.returnLobby.addEventListener("click", () => { els.finalScreen.classList.add("hidden"); showLobby(); });
els.lobbyForm.addEventListener("submit", beginFromLobby);
els.opponentSelect.addEventListener("change", syncLobbyFields);
els.aiProfileSelect.addEventListener("change", syncLobbyFields);
els.marketBoardList.addEventListener("click", (event) => {
  const card = event.target.closest("[data-stock-id]");
  if (!card) return;
  state.focusStock = card.dataset.stockId;
  renderScenario();
  animateStockSwap();
});
window.addEventListener("resize", () => {
  if (!els.chartLightbox.classList.contains("hidden")) paintLightboxChart();
  if (!state || !els.settlementScreen.classList.contains("hidden")) return;
  renderScenario();
});
els.expandPriceChart?.addEventListener("click", (event) => {
  event.stopPropagation();
  openChartLightbox("board");
});
els.priceChart?.addEventListener("click", () => openChartLightbox("board"));
els.expandRevealChart?.addEventListener("click", (event) => {
  event.stopPropagation();
  openChartLightbox("reveal");
});
els.revealChart?.addEventListener("click", () => {
  if (els.settlementScreen.classList.contains("hidden")) return;
  openChartLightbox("reveal");
});
els.chartLightboxClose?.addEventListener("click", closeChartLightbox);
els.chartLightbox?.addEventListener("click", (event) => {
  if (event.target === els.chartLightbox) closeChartLightbox();
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeChartLightbox();
});
document.querySelectorAll(".lang-btn").forEach((btn) => {
  btn.addEventListener("click", () => setLang(btn.dataset.lang));
});

// Always start from a known language, then paint lobby/board strings for that locale.
applyStaticI18n();
state = initialState();
renderScenario();
showLobby();
// Second pass catches late DOM / cached partial paints so EN never leaves Chinese leftovers.
applyStaticI18n();
if (lang === "en") renderScenario();
showLobby();
