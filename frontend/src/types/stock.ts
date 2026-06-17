export interface KlineData {
  date: string
  open: number
  close: number
  high: number
  low: number
  volume: number
}

export interface RealtimeQuote {
  code: string
  name: string
  price: number
  change: number
  change_pct: number
  volume: number
  turnover: number
  pe: number | null
  pb: number | null
  market_cap: number | null
}

export interface StockBrief {
  code: string
  name: string
  market: 'SH' | 'SZ' | 'BJ'
}

export interface NorthboundFlow {
  date: string
  net_flow: number
  sh_net: number
  sz_net: number
}