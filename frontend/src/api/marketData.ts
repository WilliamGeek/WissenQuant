import apiClient from './index'

export interface IndexItem {
  code: string
  name: string
  price: number
  change_pct: number
  change_amt: number
  open: number
  high: number
  low: number
  last_close: number
  amount_wan: number
  pe_ttm: number
  pb: number
}

export interface MarketBreadth {
  up: number
  down: number
  flat: number
  total: number
  up_pct: number
  down_pct: number
}

export interface TurnoverData {
  date: string
  sh_amount_yi: number
  sz_amount_yi: number
  total_amount_yi: number
}

export interface NorthboundItem {
  time: string
  hgt_yi: number | null
  sgt_yi: number | null
  total_yi: number
}

export interface NorthboundData {
  data: NorthboundItem[]
  total_points: number
}

export interface DragonTigerStock {
  code: string
  name: string
  reason: string
  close: number
  change_pct: number
  net_buy_wan: number
  buy_wan: number
  sell_wan: number
  turnover_pct: number
}

export interface DragonTigerData {
  date: string
  total_records: number
  stocks: DragonTigerStock[]
}

export interface HotStock {
  code: string
  name: string
  reason: string
  close: number
  change_amt: number
  change_pct: number
  turnover_pct: number
  amount: number
  vol: number
  dde_net: number
  market: string
}

export interface IndustryItem {
  rank: number
  code: string
  name: string
  change_pct: number
  change_amt: number
  up_count: number
  down_count: number
  leader: string
  leader_code: string
  leader_change: number
  turnover: number
  amount_wan: number
  net_inflow: number
}

export interface IndustryData {
  top: IndustryItem[]
  bottom: IndustryItem[]
  total: number
}

export interface LimitUpStock {
  code: string
  name: string
  close: number
  change_pct: number
  limit_up_price: number
  turnover_pct: number
  amount_wan: number
  reason: string
}

export interface LimitUpData {
  date: string
  total: number
  stocks: LimitUpStock[]
}

export interface FundFlowItem {
  date: string
  main_net: number
  small_net: number
  mid_net: number
  large_net: number
  super_net: number
}

export interface SectorFlow {
  name: string
  change_pct: number
  net_flow: number
  up_count: number
  down_count: number
}

export interface FundFlowData {
  type: 'stock' | 'market'
  code?: string
  data?: FundFlowItem[]
  date?: string
  total_inflow?: number
  total_outflow?: number
  net_flow?: number
  sector_flows?: SectorFlow[]
}

// 融资融券
export interface MarginTradingStock {
  code: string
  name: string
  close: number
  change_pct: number
  rz_ye: number      // 融资余额(亿元)
  rz_buy: number     // 融资买入额(亿元)
  rz_repay: number   // 融资偿还额(亿元)
  rq_ye: number      // 融券余额(亿元)
  rzrq_ye: number    // 融资融券余额(亿元)
}

export interface MarginTradingData {
  date: string
  total: number
  stocks: MarginTradingStock[]
}

// 大宗交易
export interface BlockTradeStock {
  code: string
  name: string
  close: number
  change_pct: number
  deal_price: number    // 成交价
  deal_volume: number   // 成交量
  deal_amount: number   // 成交金额(亿元)
  premium_rate: number  // 溢价率%
  buyer: string         // 买方营业部
  seller: string        // 卖方营业部
}

export interface BlockTradeData {
  date: string
  total: number
  stocks: BlockTradeStock[]
}

// 股东户数
export interface ShareholderCountStock {
  code: string
  name: string
  end_date: string         // 截止日期
  holder_num: number       // 股东户数
  holder_change: number    // 股东户数变化
  holder_change_rate: number // 变化率%
  avg_holding: number      // 人均持股
  price: number
  change_pct: number
}

export interface ShareholderCountData {
  date: string
  total: number
  stocks: ShareholderCountStock[]
}

/** 获取主要指数行情 */
export function getMarketIndex(date?: string): Promise<{ code: number; msg: string; data: IndexItem[] }> {
  return apiClient.get('/market/index', { params: date ? { date } : {} })
}

/** 获取市场涨跌家数 */
export function getMarketBreadth(date?: string): Promise<{ code: number; msg: string; data: MarketBreadth; historical?: boolean }> {
  return apiClient.get('/market/breadth', { params: date ? { date } : {} })
}

/** 获取市场成交额 */
export function getMarketTurnover(): Promise<{ code: number; msg: string; data: TurnoverData }> {
  return apiClient.get('/market/turnover')
}

/** 获取北向资金 */
export function getNorthbound(): Promise<{ code: number; msg: string; data: NorthboundData }> {
  return apiClient.get('/market/northbound')
}

/** 获取龙虎榜 */
export function getDragonTiger(tradeDate?: string, minNetBuy = 0): Promise<{ code: number; msg: string; data: DragonTigerData }> {
  return apiClient.get('/market/dragon-tiger', { params: { trade_date: tradeDate, min_net_buy: minNetBuy } })
}

/** 获取热点题材强势股 */
export function getHotStocks(date?: string): Promise<{ code: number; msg: string; data: HotStock[] }> {
  return apiClient.get('/market/hot-stocks', { params: { date } })
}

/** 获取行业板块排名 */
export function getIndustryRanking(topN = 20): Promise<{ code: number; msg: string; data: IndustryData }> {
  return apiClient.get('/market/industry', { params: { top_n: topN } })
}

/** 获取涨停股票 */
export function getLimitUp(tradeDate?: string): Promise<{ code: number; msg: string; data: LimitUpData }> {
  return apiClient.get('/market/limit-up', { params: { trade_date: tradeDate } })
}

/** 获取资金流向 */
export function getFundFlow(code?: string, days = 5): Promise<{ code: number; msg: string; data: FundFlowData }> {
  return apiClient.get('/market/fund-flow', { params: { code, days } })
}

/** 获取融资融券数据 */
export function getMarginTrading(tradeDate?: string, topN = 50): Promise<{ code: number; msg: string; data: MarginTradingData }> {
  return apiClient.get('/market/margin-trading', { params: { trade_date: tradeDate, top_n: topN } })
}

/** 获取大宗交易数据 */
export function getBlockTrade(tradeDate?: string, topN = 50): Promise<{ code: number; msg: string; data: BlockTradeData }> {
  return apiClient.get('/market/block-trade', { params: { trade_date: tradeDate, top_n: topN } })
}

/** 获取股东户数变化数据 */
export function getShareholderCount(tradeDate?: string, topN = 50): Promise<{ code: number; msg: string; data: ShareholderCountData }> {
  return apiClient.get('/market/shareholder-count', { params: { trade_date: tradeDate, top_n: topN } })
}

// 研报数据
export interface ReportItem {
  title: string
  publish_date: string
  org_name: string
  info_code: string
  rating: string
  industry: string
  eps_this_year: number | null
  eps_next_year: number | null
  eps_next_two_year: number | null
  pdf_url: string
}

/** 获取个股研报列表 */
export function getStockReports(code: string, maxPages = 3): Promise<{ code: number; msg: string; data: ReportItem[] }> {
  return apiClient.get(`/market/reports/${code}`, { params: { max_pages: maxPages } })
}

// 新闻数据
export interface NewsItem {
  title: string
  content: string
  time: string
  source: string
  url: string
}

export interface GlobalNewsItem {
  title: string
  summary: string
  time: string
}

/** 获取个股新闻 */
export function getStockNews(code: string, pageSize = 20): Promise<{ code: number; msg: string; data: NewsItem[] }> {
  return apiClient.get(`/market/news/stock/${code}`, { params: { page_size: pageSize } })
}

/** 获取财联社快讯 */
export function getCLSTelegraph(pageSize = 50): Promise<{ code: number; msg: string; data: NewsItem[] }> {
  return apiClient.get('/market/news/cls', { params: { page_size: pageSize } })
}

/** 获取全球资讯 */
export function getGlobalNews(pageSize = 50): Promise<{ code: number; msg: string; data: GlobalNewsItem[] }> {
  return apiClient.get('/market/news/global', { params: { page_size: pageSize } })
}

// 限售解禁数据
export interface LockupExpiryItem {
  date: string
  type: string
  shares: number
  ratio: number
}

export interface LockupExpiryData {
  code: string
  history: LockupExpiryItem[]
  upcoming: LockupExpiryItem[]
}

/** 获取限售解禁日历 */
export function getLockupExpiry(code: string, tradeDate?: string, forwardDays = 90): Promise<{ code: number; msg: string; data: LockupExpiryData }> {
  return apiClient.get(`/market/lockup-expiry/${code}`, { params: { trade_date: tradeDate, forward_days: forwardDays } })
}

// 分红送转数据
export interface DividendItem {
  date: string
  bonus_rmb: number
  transfer_ratio: number
  bonus_ratio: number
  plan: string
}

/** 获取分红送转历史 */
export function getDividendHistory(code: string, pageSize = 20): Promise<{ code: number; msg: string; data: DividendItem[] }> {
  return apiClient.get(`/market/dividend/${code}`, { params: { page_size: pageSize } })
}

// 财务指标数据
export interface FinancialMetrics {
  report_date: string
  total_assets_yi: number
  total_liabilities_yi: number
  total_equity_yi: number
  revenue_yi: number
  net_profit_yi: number
  operate_cost_yi: number
  op_cash_yi: number
  capex_yi: number
  roe_pct: number
  roa_pct: number
  gross_margin_pct: number
  net_margin_pct: number
  debt_ratio_pct: number
  revenue_yoy_pct: number
  net_profit_yoy_pct: number
  roe_calc_pct?: number
  roa_calc_pct?: number
  gross_margin_calc_pct?: number
  free_cash_flow_yi?: number
}

/** 获取核心财务指标 */
export function getFinancialMetrics(code: string): Promise<{ code: number; msg: string; data: FinancialMetrics }> {
  return apiClient.get(`/market/financial/${code}`)
}

// 概念板块数据
export interface ConceptBlock {
  name: string
  change_pct: string
  desc: string
}

export interface ConceptBlocksData {
  industry: ConceptBlock[]
  concept: ConceptBlock[]
  region: ConceptBlock[]
  concept_tags: string[]
}

/** 获取概念板块归属 */
export function getConceptBlocks(code: string): Promise<{ code: number; msg: string; data: ConceptBlocksData }> {
  return apiClient.get(`/market/concept-blocks/${code}`)
}

// 一致预期EPS数据
export interface EPSForecastItem {
  year: string
  analyst_count: number
  eps_min: number
  eps_avg: number
  eps_max: number
}

/** 获取一致预期EPS */
export function getEPSForecast(code: string): Promise<{ code: number; msg: string; data: EPSForecastItem[] }> {
  return apiClient.get(`/market/eps-forecast/${code}`)
}
