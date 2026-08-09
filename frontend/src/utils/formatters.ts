/** 格式化金额 (带单位) */
export function formatAmount(value: number, decimals = 2): string {
  if (value >= 1e8) return `${(value / 1e8).toFixed(decimals)}亿`
  if (value >= 1e4) return `${(value / 1e4).toFixed(decimals)}万`
  return value.toFixed(decimals)
}

/** 格式化百分比 (将小数转为百分比显示，如 0.15 → +15.00%) */
export function formatPercent(value: number, decimals = 2): string {
  const sign = value >= 0 ? '+' : ''
  return `${sign}${(value * 100).toFixed(decimals)}%`
}

/** 格式化日期 */
export function formatDate(date: string | Date, fmt = 'YYYY-MM-DD'): string {
  const d = new Date(date)
  const map: Record<string, string> = {
    YYYY: String(d.getFullYear()),
    MM: String(d.getMonth() + 1).padStart(2, '0'),
    DD: String(d.getDate()).padStart(2, '0'),
    HH: String(d.getHours()).padStart(2, '0'),
    mm: String(d.getMinutes()).padStart(2, '0'),
    ss: String(d.getSeconds()).padStart(2, '0'),
  }
  return fmt.replace(/YYYY|MM|DD|HH|mm|ss/g, (k) => map[k])
}

/** 根据变化值返回颜色 */
export function getChangeColor(change: number): string {
  if (change > 0) return '#f56c6c'
  if (change < 0) return '#67c23a'
  return '#909399'
}