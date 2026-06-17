/** 支持的量化平台 */
export const PLATFORMS = [
  { label: 'Python (Qlib)', value: 'python' },
  { label: 'JavaScript (Node.js)', value: 'javascript' },
] as const

/** 策略风格 */
export const STRATEGY_STYLES = [
  { label: '趋势跟踪', value: 'trend' },
  { label: '均值回归', value: 'mean_reversion' },
  { label: '动量策略', value: 'momentum' },
  { label: '机器学习', value: 'ml' },
] as const

/** 技术指标 */
export const INDICATORS = [
  {
    label: 'MA 均线',
    value: 'ma',
    description: '移动平均线（Moving Average），计算一定周期内价格的平均值，用于平滑价格波动、识别趋势方向。\n\n• MA5/MA10：短期趋势，常用于短线交易\n• MA20：中期趋势，被视为生命线\n• MA60：长期趋势，常用于判断牛熊分界\n• 金叉（短线上穿长线）看多，死叉（短线下穿长线）看空',
  },
  {
    label: 'EMA 指数均线',
    value: 'ema',
    description: '指数移动平均线（Exponential Moving Average），赋予近期价格更高权重，反应更灵敏。\n\n• EMA6/EMA12：常用于MACD计算\n• EMA26：慢速线，反映较长时间趋势\n• 相比MA，EMA对最新价格变化更敏感，适合短线突破确认',
  },
  {
    label: 'MACD',
    value: 'macd',
    description: '异同移动平均线（Moving Average Convergence Divergence），基于双指数均线的趋势跟踪指标。\n\n• DIF：快慢EMA差值，反映短期趋势强度\n• DEA：DIF的EMA平滑线，作为信号线\n• 柱状图：DIF与DEA之差，红柱（多头）绿柱（空头）\n• 金叉/死叉：DIF上穿/下穿DEA为买卖信号\n• 顶背离（价格新高MACD未新高）看空，底背离看多',
  },
  {
    label: 'KDJ',
    value: 'kdj',
    description: '随机指标（Stochastic Oscillator），衡量收盘价在近期价格区间中的相对位置，反映超买超卖状态。\n\n• K线：快速确认线，反应最灵敏\n• D线：慢速主线，K线的均线\n• J线：方向敏感线，K和D的加权值\n• K值>80为超买区，<20为超卖区\n• K线上穿D线为金叉买入信号，下穿为死叉卖出信号',
  },
  {
    label: 'RSI 相对强弱',
    value: 'rsi',
    description: '相对强弱指标（Relative Strength Index），衡量价格变动的速度和幅度，判断市场超买超卖状态。\n\n• RSI>80：严重超买，存在回调风险\n• RSI<20：严重超卖，存在反弹机会\n• 50附近为多空分界线\n• 顶背离（价格新高RSI未新高）为卖出信号\n• 底背离（价格新低RSI未新低）为买入信号\n• 默认计算周期为14日',
  },
  {
    label: 'BOLL 布林带',
    value: 'boll',
    description: '布林带（Bollinger Bands），由中轨（MA20）和上下轨（±2倍标准差）组成的波动率通道。\n\n• 中轨：20日均线，趋势基准线\n• 上轨：中轨+2σ，压力位参考\n• 下轨：中轨-2σ，支撑位参考\n• 价格触及上轨可能超买，触及下轨可能超卖\n• 带宽收窄预示变盘，张口扩大确认趋势方向\n• 开口向上突破上轨看多，开口向下突破下轨看空',
  },
  {
    label: 'VOL 成交量',
    value: 'vol',
    description: '成交量指标，反映市场交易活跃程度和资金参与度。\n\n• 红柱：当日收涨，绿柱：当日收跌\n• 量价配合（价涨量增）确认上涨趋势\n• 量价背离（价涨量缩）警惕趋势衰竭\n• 底部放量可能是资金进场信号\n• 天量天价需警惕变盘风险',
  },
  {
    label: 'OBV 能量潮',
    value: 'obv',
    description: '能量潮（On-Balance Volume），通过累计成交量变化反映资金流向，提前预示价格趋势。\n\n• 价格上涨则累加成交量，下跌则累减成交量\n• OBV上升确认上涨趋势，下降确认下跌趋势\n• OBV与价格背离是趋势反转预警信号\n• 价格横盘OBV先行突破可预判方向\n• 适用于确认趋势强度，不适用于震荡市',
  },
  {
    label: 'WR 威廉指标',
    value: 'wr',
    description: '威廉指标（Williams %R），衡量收盘价在近期价格区间的位置，判断超买超卖状态。\n\n• 值域 [-100, 0]，数值越接近0表示超买，越接近-100表示超卖\n• WR > -20：超买区，价格接近区间顶部\n• WR < -80：超卖区，价格接近区间底部\n• 与KDJ互补使用：WR侧重短期反转，KDJ侧重趋势\n• 默认计算周期为14日',
  },
  {
    label: 'DMI 趋向指标',
    value: 'dmi',
    description: '趋向指标（Directional Movement Index），衡量价格趋势的强度和方向。\n\n• PDI（+DI）：上升动向线，反映多头力量\n• MDI（-DI）：下降动向线，反映空头力量\n• ADX：平均趋向指数，衡量趋势强度（>25有趋势，>50强趋势）\n• ADXR：ADX评估值，辅助判断趋势转折\n• PDI上穿MDI为买入信号，MDI上穿PDI为卖出信号\n• ADX下降但价格延续趋势需警惕衰竭',
  },
  {
    label: 'CCI 商品通道',
    value: 'cci',
    description: '商品通道指数（Commodity Channel Index），衡量价格偏离统计均值的程度，识别超买超卖和趋势反转。\n\n• CCI > +100：超买区，价格远高于均值，警惕回调\n• CCI < -100：超卖区，价格远低于均值，关注反弹\n• CCI 突破 ±100 可视为趋势启动信号\n• CCI 从超买/超卖区回归常态为反转信号\n• 不设上下限，极端行情可到 ±200 以上\n• 默认计算周期为14日',
  },
  {
    label: '筹码分布',
    value: 'chip',
    description: '筹码分布（Chip Distribution），基于历史量价数据计算各价格区间的持仓成本分布。\n\n• 横向柱状图展示不同价格区间的筹码占比\n• 筹码峰：柱状图最长的区域，代表密集成交区\n• 平均成本线：所有持仓者的加权平均成本\n• 获利比例：当前价格以下的筹码占比（盈利盘）\n• 筹码集中度：90%筹码集中的价格区间宽度\n• 单峰密集：筹码集中在窄区间，变盘信号\n• 多峰分散：筹码分布在多个区间，趋势延续',
  },
] as const

/** 默认回测配置 */
export const DEFAULT_BACKTEST_CONFIG = {
  start_date: new Date(Date.now() - 365 * 24 * 60 * 60 * 1000).toISOString().slice(0, 10),
  end_date: new Date().toISOString().slice(0, 10),
  initial_capital: 100000,
  adjust: 'qfq',
  benchmark: '000300.SH',
}

/** 模型类型（即时训练） */
export const MODEL_TYPES = [
  { value: 'lightgbm', label: 'LightGBM' },
  { value: 'xgboost', label: 'XGBoost' },
  { value: 'catboost', label: 'CatBoost' },
  { value: 'linear', label: 'Linear' },
  { value: 'doubleensemble', label: 'DoubleEnsemble' },
  { value: 'mlp', label: 'MLP (多层感知机)' },
  { value: 'lstm', label: 'LSTM (长短期记忆网络)' },
  { value: 'gru', label: 'GRU (门控循环单元)' },
  { value: 'transformer', label: 'Transformer' },
  { value: 'tcn', label: 'TCN (时间卷积网络)' },
  { value: 'tcts', label: 'TCTS' },
  { value: 'hist', label: 'HIST' },
  { value: 'igmtf', label: 'IGMTF' },
  { value: 'krnn', label: 'KRNN' },
  { value: 'sandwich', label: 'Sandwich' },
  { value: 'add', label: 'ADD' },
  { value: 'adarnn', label: 'ADARNN' },
] as const

/** 模型说明 */
export const MODEL_DESCRIPTIONS: Record<string, string> = {
  lightgbm: '基于梯度提升决策树的高效机器学习模型，训练速度快，适合处理结构化数据。',
  xgboost: '扩展的梯度提升框架，支持正则化防止过拟合，在结构化数据竞赛中表现优异。',
  catboost: '专为类别特征优化的梯度提升库，无需对类别变量进行预处理即可高效训练。',
  linear: '线性回归/逻辑回归模型，简单可解释性强，适合作为基准模型对比。',
  doubleensemble: '两阶段集成学习方法，结合特征选择和样本重采样提升模型稳定性。',
  mlp: '多层感知机神经网络，通过隐藏层学习非线性特征表示，适合复杂模式识别。',
  lstm: '长短期记忆网络，擅长捕捉时间序列中的长期依赖关系，适合趋势预测。',
  gru: '门控循环单元，LSTM的简化变体，参数更少训练更快，同样具备时序建模能力。',
  transformer: '自注意力机制模型，并行处理序列数据，能捕捉全局依赖关系，适合高频数据。',
  tcn: '时间卷积网络，利用因果卷积处理时序数据，比RNN更高效地并行计算。',
  tcts: '两阶段训练策略模型，先在横截面上学习因子排序，再在时间序列上优化。',
  hist: '历史信息共享Transformer，通过注意力机制聚合多资产间的历史信息。',
  igmtf: '基于信息增益的时序特征模型，结合图神经网络捕捉资产间关联。',
  krnn: '知识蒸馏循环神经网络，通过教师-学生框架提升预测准确性。',
  sandwich: '三明治结构时序模型，结合前后向编码器和解码器进行序列建模。',
  add: '自适应去噪扩散模型，利用扩散过程生成鲁棒的预测信号。',
  adarnn: '自适应深度循环网络，根据市场状态动态调整网络结构。',
}

/**
 * 代码转换支持的平台（8个量化平台）
 */
export const CONVERTER_PLATFORMS = [
  {
    value: 'jq',
    label: '聚宽 (JoinQuant)',
    description: '国内最流行的在线量化平台，事件驱动框架',
  },
  {
    value: 'ptrade',
    label: 'PTrade (恒生)',
    description: '恒生电子出品，与聚宽API高度相似，支持云端运行',
  },
  {
    value: 'qmt',
    label: 'QMT 内置策略',
    description: '迅投量化内置编辑器模式，每K线触发',
  },
  {
    value: 'xtquant',
    label: 'QMT 外部SDK',
    description: 'xtquant异步事件驱动，支持外部IDE开发',
  },
  {
    value: 'qc',
    label: 'QuantConnect',
    description: '全球最大量化平台，类继承式框架',
  },
  {
    value: 'bt',
    label: 'Backtrader',
    description: '纯Python离线回测框架，类继承式',
  },
  {
    value: 'qlib',
    label: 'QLib (本地框架)',
    description: '微软Qlib框架，因子/模型驱动，与WissenQuant深度集成',
  },
  {
    value: 'bq',
    label: 'BigQuant (bigtrader)',
    description: 'BigQuant交易引擎，支持回测/模拟/实盘一体化',
  },
] as const

/** 平台双向转换映射 */
export function getConversionPairs(): Array<{ from: string; to: string; label: string }> {
  const pairs: Array<{ from: string; to: string; label: string }> = []
  for (const src of CONVERTER_PLATFORMS) {
    for (const tgt of CONVERTER_PLATFORMS) {
      if (src.value !== tgt.value) {
        pairs.push({
          from: src.value,
          to: tgt.value,
          label: `${src.label} → ${tgt.label}`,
        })
      }
    }
  }
  return pairs
}
