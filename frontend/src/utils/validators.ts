/** 校验股票代码格式 */
export function isValidStockCode(code: string): boolean {
  return /^\d{6}$/.test(code)
}

/** 校验日期格式 */
export function isValidDate(date: string): boolean {
  return /^\d{4}-\d{2}-\d{2}$/.test(date) && !isNaN(Date.parse(date))
}

/** 校验回测起始资金 */
export function isValidCapital(capital: number): boolean {
  return capital > 0 && capital <= 1e10
}