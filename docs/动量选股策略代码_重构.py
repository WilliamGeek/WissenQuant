# ==================== 策略配置参数 ====================
CONFIG = {
    # 买入条件阈值
    'cond1_threshold': 0.072,      # 第一波冲高阈值 +7.2%
    'cond2_threshold': 0.06,       # 回落确认阈值 +6.0%
    'cond2_count': 3,              # 连续回落K线数量
    'cond3_threshold': 0.072,      # 第二波冲高阈值 +7.2%
    'buy_zone_low': 0.048,         # 买入区间下限 +4.8%
    'buy_zone_high': 0.051,        # 买入区间上限 +5.1%
    'buy_price_pct': 0.05,         # 限价买入涨幅 +5.0%
    'volume_shrink_ratio': 0.35,   # 量能萎缩比例
    
    # 卖出条件阈值
    'stop_loss': -0.05,            # 硬止损 -5%
    'weak_stop_threshold': -0.02,  # 走弱止损阈值 -2%
    'profit_take_threshold': 0.04, # 移动止盈触发 +4%
    'profit_take_pullback': 0.025, # 移动止盈回落 2.5%
    
    # 时间控制
    'monitor_start_h': 9, 'monitor_start_m': 30,  # 监控开始 09:30
    'monitor_end_h': 11, 'monitor_end_m': 0,      # 监控结束 11:00
    'weak_check_end_m': 45,        # 走弱判断截止 09:45
    'cancel_order_h': 11, 'cancel_order_m': 15,   # 撤单时间 11:15
    'close_clear_h': 14, 'close_clear_m': 50,      # 收盘清仓 14:50
}

# ==================== 数据预处理 ====================
# 确保索引为分钟级时间戳
if not isinstance(df.index, pd.DatetimeIndex):
    df.index = pd.to_datetime(df.index)

# 预提取时间组件
df_dates = df.index.date
df_hours = df.index.hour
df_minutes = df.index.minute

# 前一日收盘价由回测引擎提供（prev_close_map）
prev_closes_arr = np.array([prev_close_map.get(d, np.nan) for d in df_dates])

# 定义监控时段判断函数
def in_monitor_period(h, m):
    """判断是否在监控时段内（09:30-11:00）"""
    if h == 9 and m >= 30:
        return True
    elif h == 10:
        return True
    elif h == 11 and m == 0:
        return True
    return False

# ==================== 状态变量初始化 ====================
# 持仓状态
holding = False
buy_price = 0.0
buy_date = None

# 日内状态
max_price_today = 0.0
failed_to_rebound = True
is_bad_day = False

# 买入状态机
cond1_triggered = False
cond2_count = 0
cond2_triggered = False
cond3_triggered = False
v_max_so_far = 0.0
order_placed = False
order_price = 0.0

# ==================== 主循环：遍历K线生成信号 ====================
for i in range(1, len(df)):
    # 提取当前K线信息
    curr_date = df_dates[i]
    prev_date = df_dates[i-1]
    curr_h = df_hours[i]
    curr_m = df_minutes[i]
    prev_close = prev_closes_arr[i]
    
    # 无前一日收盘价则跳过
    if np.isnan(prev_close):
        continue
    
    # 提取价格数据
    open_p = df['open'].iloc[i]
    high_p = df['high'].iloc[i]
    low_p = df['low'].iloc[i]
    close_p = df['close'].iloc[i]
    vol = df['volume'].iloc[i]
    
    # 计算涨跌幅
    high_pct = high_p / prev_close - 1
    low_pct = low_p / prev_close - 1
    close_pct = close_p / prev_close - 1
    
    # 涨停板价格（用于连板留仓判断）
    limit_up_price = np.round(prev_close * 1.10, 2) - 0.01
    
    # ==================== 新交易日边界处理 ====================
    if curr_date != prev_date:
        # 重置日内状态
        cond1_triggered = False
        cond2_count = 0
        cond2_triggered = False
        cond3_triggered = False
        v_max_so_far = 0.0
        order_placed = False
        max_price_today = high_p
        failed_to_rebound = True
        
        # 过滤一字涨跌停
        is_bad_day = (high_p == low_p) and (abs(open_p / prev_close - 1) > 0.095)
    else:
        # 更新日内最高价和最大成交量
        max_price_today = max(max_price_today, high_p)
        v_max_so_far = max(v_max_so_far, df['volume'].iloc[i-1])
    
    # ==================== 卖出逻辑（T+1后） ====================
    if holding and curr_date > buy_date:
        sell_signal = False
        
        # 1. 硬止损：跌破买入价 * (1 + stop_loss)
        if low_p < buy_price * (1 + CONFIG['stop_loss']):
            sell_signal = True
        
        # 2. 分时走弱止损：次日09:30-09:45未翻红
        elif curr_h == 9 and CONFIG['monitor_start_m'] <= curr_m <= CONFIG['weak_check_end_m']:
            if high_pct >= CONFIG['weak_stop_threshold'] or close_pct >= 0:
                failed_to_rebound = False
            if curr_m == CONFIG['weak_check_end_m'] and failed_to_rebound:
                sell_signal = True
        
        # 3. 移动止盈：盘中最高 >= +4% 且未封涨停，从最高点回落2.5%
        elif (max_price_today / prev_close - 1) >= CONFIG['profit_take_threshold'] and close_p < limit_up_price:
            if low_p <= max_price_today * (1 - CONFIG['profit_take_pullback']):
                sell_signal = True
        
        # 4. 收盘清仓：14:50无条件卖出（封涨停则留仓）
        elif curr_h == CONFIG['close_clear_h'] and curr_m == CONFIG['close_clear_m']:
            if close_p < limit_up_price:
                sell_signal = True
        
        # 执行卖出
        if sell_signal:
            signals.iloc[i] = -1
            holding = False
            continue
    
    # ==================== 买入逻辑 ====================
    elif not holding and not is_bad_day:
        # 处理已挂出的限价单
        if order_placed:
            # 超时撤单
            if curr_h == CONFIG['cancel_order_h'] and curr_m > CONFIG['cancel_order_m']:
                order_placed = False
            # 价格回踩到限价位置，成交
            elif low_pct <= CONFIG['buy_price_pct'] <= high_pct:
                signals.iloc[i] = 1
                holding = True
                buy_price = order_price
                buy_date = curr_date
                order_placed = False
        
        # 状态机：监控时段内触发买入条件
        elif in_monitor_period(curr_h, curr_m):
            # 条件1：第一波冲高 >= +7.2%
            if not cond1_triggered:
                if high_pct >= CONFIG['cond1_threshold']:
                    cond1_triggered = True
            
            # 条件2：连续3根K线回落至 < +6.0%
            elif not cond2_triggered:
                if high_pct < CONFIG['cond2_threshold']:
                    cond2_count += 1
                else:
                    cond2_count = 0
                if cond2_count >= CONFIG['cond2_count']:
                    cond2_triggered = True
            
            # 条件3：第二波冲高 >= +7.2%
            elif not cond3_triggered:
                if high_pct >= CONFIG['cond3_threshold']:
                    cond3_triggered = True
            
            # 条件4+5：回踩到 [+4.8%, +5.1%] 且量能萎缩
            else:
                in_buy_zone = CONFIG['buy_zone_low'] <= high_pct and low_pct <= CONFIG['buy_zone_high']
                volume_shrink = v_max_so_far > 0 and vol < v_max_so_far * CONFIG['volume_shrink_ratio']
                
                if in_buy_zone and volume_shrink:
                    # 触发限价挂单
                    order_placed = True
                    order_price = prev_close * (1 + CONFIG['buy_price_pct'])
                    
                    # 当前K线直接满足成交价，立刻执行
                    if low_pct <= CONFIG['buy_price_pct'] <= high_pct:
                        signals.iloc[i] = 1
                        holding = True
                        buy_price = order_price
                        buy_date = curr_date
                        order_placed = False
