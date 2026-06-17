import type { KlineData } from '@/types/stock'

/** 计算移动均线 (MA) */
export function calcMA(data: KlineData[], period: number): (number | null)[] {
  const result: (number | null)[] = []
  for (let i = 0; i < data.length; i++) {
    if (i < period - 1) {
      result.push(null)
    } else {
      let sum = 0
      for (let j = i - period + 1; j <= i; j++) sum += data[j].close
      result.push(sum / period)
    }
  }
  return result
}

/** 计算指数移动均线 (EMA) */
export function calcEMA(data: KlineData[], period: number): (number | null)[] {
  const result: (number | null)[] = []
  const k = 2 / (period + 1)
  let ema = 0
  let sum = 0
  for (let i = 0; i < data.length; i++) {
    if (i < period - 1) {
      sum += data[i].close
      result.push(null)
    } else if (i === period - 1) {
      ema = (sum + data[i].close) / period
      result.push(ema)
    } else {
      ema = data[i].close * k + ema * (1 - k)
      result.push(ema)
    }
  }
  return result
}

/** 计算 MACD */
export function calcMACD(data: KlineData[]) {
  const ema12 = calcEMA(data, 12)
  const ema26 = calcEMA(data, 26)
  const diff: (number | null)[] = []
  const dea: (number | null)[] = []
  const macd: (number | null)[] = []

  // 先计算 DIF (DIFF = EMA12 - EMA26)
  for (let i = 0; i < data.length; i++) {
    if (ema12[i] === null || ema26[i] === null) {
      diff.push(null)
    } else {
      diff.push(ema12[i] - ema26[i])
    }
  }

  // 计算 DEA (DEA = EMA(DIF, 9))
  const k = 2 / 10
  let prevDea: number | null = null
  let sumDiff = 0
  let validCount = 0
  for (let i = 0; i < data.length; i++) {
    if (diff[i] !== null) {
      validCount++
      if (validCount <= 9) {
        sumDiff += diff[i]!
        dea.push(null)
      } else if (validCount === 10) {
        prevDea = sumDiff / 9
        dea.push(prevDea)
      } else {
        prevDea = diff[i]! * k + prevDea! * (1 - k)
        dea.push(prevDea)
      }
    } else {
      dea.push(null)
    }
  }

  // MACD = 2 * (DIF - DEA)
  for (let i = 0; i < data.length; i++) {
    if (diff[i] === null || dea[i] === null) {
      macd.push(null)
    } else {
      macd.push(2 * (diff[i] - dea[i]))
    }
  }

  return { diff, dea, macd }
}

/** 计算 KDJ */
export function calcKDJ(data: KlineData[], period = 9) {
  const kValues: (number | null)[] = []
  const dValues: (number | null)[] = []
  const jValues: (number | null)[] = []

  let prevK = 50
  let prevD = 50

  for (let i = 0; i < data.length; i++) {
    if (i < period - 1) {
      kValues.push(null)
      dValues.push(null)
      jValues.push(null)
      continue
    }

    // 计算 RSV
    let highest = -Infinity
    let lowest = Infinity
    for (let j = i - period + 1; j <= i; j++) {
      if (data[j].high > highest) highest = data[j].high
      if (data[j].low < lowest) lowest = data[j].low
    }
    const rsv = highest === lowest ? 50 : ((data[i].close - lowest) / (highest - lowest)) * 100

    // K = 2/3 * prevK + 1/3 * RSV
    const k = (2 / 3) * prevK + (1 / 3) * rsv
    // D = 2/3 * prevD + 1/3 * K
    const d = (2 / 3) * prevD + (1 / 3) * k
    // J = 3K - 2D
    const j = 3 * k - 2 * d

    kValues.push(k)
    dValues.push(d)
    jValues.push(j)
    prevK = k
    prevD = d
  }

  return { k: kValues, d: dValues, j: jValues }
}

/** 计算 RSI */
export function calcRSI(data: KlineData[], period = 14) {
  const rsi: (number | null)[] = []
  let gainSum = 0
  let lossSum = 0

  for (let i = 0; i < data.length; i++) {
    if (i === 0) {
      rsi.push(null)
      continue
    }

    const change = data[i].close - data[i - 1].close
    const gain = change > 0 ? change : 0
    const loss = change < 0 ? -change : 0

    if (i <= period) {
      gainSum += gain
      lossSum += loss
      if (i === period) {
        const avgGain = gainSum / period
        const avgLoss = lossSum / period
        const rs = avgLoss === 0 ? 100 : avgGain / avgLoss
        rsi.push(100 - 100 / (1 + rs))
      } else {
        rsi.push(null)
      }
    } else {
      const prevRsi = rsi[rsi.length - 1]
      if (prevRsi !== null) {
        const avgGain = (gainSum / period * (period - 1) + gain) / period
        const avgLoss = (lossSum / period * (period - 1) + loss) / period
        const rs = avgLoss === 0 ? 100 : avgGain / avgLoss
        rsi.push(100 - 100 / (1 + rs))
        gainSum = avgGain * period
        lossSum = avgLoss * period
      } else {
        rsi.push(null)
      }
    }
  }

  return rsi
}

/** 计算布林带 (BOLL) */
export function calcBOLL(data: KlineData[], period = 20, multiplier = 2) {
  const upper: (number | null)[] = []
  const middle: (number | null)[] = []
  const lower: (number | null)[] = []

  for (let i = 0; i < data.length; i++) {
    if (i < period - 1) {
      upper.push(null)
      middle.push(null)
      lower.push(null)
    } else {
      let sum = 0
      for (let j = i - period + 1; j <= i; j++) sum += data[j].close
      const mean = sum / period

      let varianceSum = 0
      for (let j = i - period + 1; j <= i; j++) {
        varianceSum += (data[j].close - mean) ** 2
      }
      const stdDev = Math.sqrt(varianceSum / period)

      middle.push(mean)
      upper.push(mean + multiplier * stdDev)
      lower.push(mean - multiplier * stdDev)
    }
  }

  return { upper, middle, lower }
}

/** 计算 OBV (能量潮) */
export function calcOBV(data: KlineData[]): number[] {
  const obv: number[] = [0]
  for (let i = 1; i < data.length; i++) {
    if (data[i].close > data[i - 1].close) {
      obv.push(obv[i - 1] + data[i].volume)
    } else if (data[i].close < data[i - 1].close) {
      obv.push(obv[i - 1] - data[i].volume)
    } else {
      obv.push(obv[i - 1])
    }
  }
  return obv
}

/** 计算 威廉指标 (WR - Williams %R) */
export function calcWR(data: KlineData[], period = 14): (number | null)[] {
  const result: (number | null)[] = []
  for (let i = 0; i < data.length; i++) {
    if (i < period - 1) {
      result.push(null)
      continue
    }
    let highest = -Infinity
    let lowest = Infinity
    for (let j = i - period + 1; j <= i; j++) {
      if (data[j].high > highest) highest = data[j].high
      if (data[j].low < lowest) lowest = data[j].low
    }
    // WR = (highest - close) / (highest - lowest) * -100，值域 [-100, 0]
    const wr = highest === lowest ? -50 : ((highest - data[i].close) / (highest - lowest)) * -100
    result.push(wr)
  }
  return result
}

/** 计算 趋向指标 (DMI) — 返回 PDI, MDI, ADX, ADXR */
export function calcDMI(data: KlineData[], period = 14) {
  const pdi: (number | null)[] = []
  const mdi: (number | null)[] = []
  const adx: (number | null)[] = []
  const adxr: (number | null)[] = []

  const trList: number[] = []
  const plusDM: number[] = []
  const minusDM: number[] = []

  for (let i = 0; i < data.length; i++) {
    if (i === 0) {
      trList.push(0)
      plusDM.push(0)
      minusDM.push(0)
      continue
    }
    const high = data[i].high
    const low = data[i].low
    const prevClose = data[i - 1].close

    // TR = max(high-low, |high-prevClose|, |low-prevClose|)
    const tr = Math.max(high - low, Math.abs(high - prevClose), Math.abs(low - prevClose))
    trList.push(tr)

    // +DM = 当期高 - 前期高（正向移动）
    const upMove = high - data[i - 1].high
    const downMove = data[i - 1].low - low
    plusDM.push(upMove > downMove && upMove > 0 ? upMove : 0)
    minusDM.push(downMove > upMove && downMove > 0 ? downMove : 0)
  }

  // 平滑 TR / +DM / -DM
  let smoothTR = 0
  let smoothPDM = 0
  let smoothMDM = 0
  const adxValues: number[] = []
  const pdmValues: number[] = []
  const mdmValues: number[] = []

  for (let i = 0; i < data.length; i++) {
    if (i < period) {
      smoothTR += trList[i]
      smoothPDM += plusDM[i]
      smoothMDM += minusDM[i]
      if (i < period - 1) {
        pdi.push(null)
        mdi.push(null)
        adx.push(null)
        adxr.push(null)
        continue
      }
    } else {
      smoothTR = smoothTR - smoothTR / period + trList[i]
      smoothPDM = smoothPDM - smoothPDM / period + plusDM[i]
      smoothMDM = smoothMDM - smoothMDM / period + minusDM[i]
    }

    const pdiVal = smoothTR === 0 ? 0 : (smoothPDM / smoothTR) * 100
    const mdiVal = smoothTR === 0 ? 0 : (smoothMDM / smoothTR) * 100
    pdi.push(pdiVal)
    mdi.push(mdiVal)
    pdmValues.push(pdiVal)
    mdmValues.push(mdiVal)

    // DX = |PDI - MDI| / (PDI + MDI) * 100
    const dx = pdiVal + mdiVal === 0 ? 0 : (Math.abs(pdiVal - mdiVal) / (pdiVal + mdiVal)) * 100
    adxValues.push(dx)

    // ADX = EMA(DX, period)
    if (adxValues.length === 1) {
      adx.push(dx)
    } else if (adxValues.length <= period) {
      let sum = 0
      for (const v of adxValues) sum += v
      adx.push(sum / adxValues.length)
    } else {
      const prevAdx = adx[adx.length - 1]!
      adx.push((prevAdx * (period - 1) + dx) / period)
    }
  }

  // ADXR = (ADX + ADX[N期前]) / 2
  for (let i = 0; i < data.length; i++) {
    if (i < period - 1) {
      adxr.push(null)
    } else {
      adxr.push(((adx[i] ?? 0) + (adx[Math.max(0, i - period + 1)] ?? 0)) / 2)
    }
  }

  return { pdi, mdi, adx, adxr }
}

/** 计算 商品通道指数 (CCI) */
export function calcCCI(data: KlineData[], period = 14): (number | null)[] {
  const result: (number | null)[] = []
  for (let i = 0; i < data.length; i++) {
    if (i < period - 1) {
      result.push(null)
      continue
    }
    // TP = (high + low + close) / 3
    let tpSum = 0
    const tpList: number[] = []
    for (let j = i - period + 1; j <= i; j++) {
      const tp = (data[j].high + data[j].low + data[j].close) / 3
      tpSum += tp
      tpList.push(tp)
    }
    const ma = tpSum / period
    let madSum = 0
    for (const tp of tpList) madSum += Math.abs(tp - ma)
    const mad = madSum / period
    const currentTp = (data[i].high + data[i].low + data[i].close) / 3
    // CCI = (TP - MA(TP)) / (0.015 * MAD)
    result.push(mad === 0 ? 0 : (currentTp - ma) / (0.015 * mad))
  }
  return result
}

/** 将K线数据转换为 ECharts candlestick 格式 */
export function toCandlestickFormat(data: KlineData[]) {
  return data.map((d) => [d.open, d.close, d.low, d.high])
}

/** 将K线数据转换为 lightweight-charts 格式 */
export function toLightweightFormat(data: KlineData[]) {
  return data.map((d) => ({
    time: d.date,
    open: d.open,
    high: d.high,
    low: d.low,
    close: d.close,
    volume: d.volume,
  }))
}
