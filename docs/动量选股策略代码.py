# 确保索引为明细的时间戳格式
if not isinstance(df.index, pd.DatetimeIndex):
    df.index = pd.to_datetime(df.index)

# 预提取日期与时间组件提高循环效率
df_dates = df.index.date
df_hours = df.index.hour
df_minutes = df.index.minute

# 计算每日收盘价并映射得到前一日收盘价（避免未来函数）
daily_close = df.groupby(df_dates)['close'].last()
prev_close_map = daily_close.shift(1).to_dict()
prev_closes_arr = np.array([prev_close_map.get(d, np.nan) for d in df_dates])

# 初始化持仓与核心风控状态变量
holding = False
buy_price = 0.0
buy_date = None
max_price_today = 0.0
failed_to_rebound = True
is_bad_day = False

# 初始化日内买入条件状态机变量
cond1_triggered = False
cond2_count = 0
cond2_triggered = False
cond3_triggered = False
v_max_so_far = 0.0
order_placed = False
order_price = 0.0

# 遍历K线生成信号
for i in range(1, len(df)):
    curr_date = df_dates[i]
    prev_date = df_dates[i-1]
    curr_h = df_hours[i]
    curr_m = df_minutes[i]
    prev_close = prev_closes_arr[i]

    # 无前一日收盘价则跳过
    if np.isnan(prev_close):
        continue

    # 新交易日边界：重置日内状态机与过滤机制
    if curr_date != prev_date:
        cond1_triggered = False
        cond2_count = 0
        cond2_triggered = False
        cond3_triggered = False
        v_max_so_far = 0.0
        order_placed = False
        max_price_today = df['high'].iloc[i]
        failed_to_rebound = True
        
        # 过滤一字涨跌停
        open_p = df['open'].iloc[i]
        high_p = df['high'].iloc[i]
        low_p = df['low'].iloc[i]
        if high_p == low_p and (abs(open_p / prev_close - 1) > 0.095):
            is_bad_day = True
        else:
            is_bad_day = False
    else:
        max_price_today = max(max_price_today, df['high'].iloc[i])
        v_max_so_far = max(v_max_so_far, df['volume'].iloc[i-1])

    # 获取当前K线的基础价格与量能
    high_p = df['high'].iloc[i]
    low_p = df['low'].iloc[i]
    close_p = df['close'].iloc[i]
    vol = df['volume'].iloc[i]

    # 计算相对前收盘价的涨跌幅
    high_pct = high_p / prev_close - 1
    low_pct = low_p / prev_close - 1
    close_pct = close_p / prev_close - 1

    # 粗略计算涨停板价格边界（用于连板留仓判断）
    limit_up_price = np.round(prev_close * 1.10, 2) - 0.01

    # ------------------ T+1 离场与风控机制 ------------------
    if holding:
        if curr_date > buy_date:
            # 1. 价格硬止损：跌破买入均价的 -5%
            if low_p < buy_price * 0.95:
                signals.iloc[i] = -1
                holding = False
                continue

            # 2. 分时走弱止损：次日开盘15分钟内未能翻红且持续在-2%以下运行
            if curr_h == 9 and 30 <= curr_m <= 45:
                if high_pct >= -0.02 or close_pct >= 0:
                    failed_to_rebound = False
                if curr_m == 45 and failed_to_rebound:
                    signals.iloc[i] = -1
                    holding = False
                    continue

            # 3. 移动止盈：盘中最高涨幅>=4%且未封死涨停，从最高点回落2.5%
            today_max_pct = max_price_today / prev_close - 1
            if today_max_pct >= 0.04 and close_p < limit_up_price:
                if low_p <= max_price_today * 0.975:
                    signals.iloc[i] = -1
                    holding = False
                    continue

            # 4. 时间收盘止盈：14:50无条件市价清仓（若封死涨停则不触发，实现连板留仓）
            if curr_h == 14 and curr_m == 50:
                if close_p < limit_up_price:
                    signals.iloc[i] = -1
                    holding = False
                    continue
                    
    # ------------------ 买入信号触发逻辑 ------------------
    else:
        if is_bad_day:
            continue

        # 挂单撮合逻辑：处理已发出的限价单
        if order_placed:
            # 超过11:15未成交，自动撤单
            if curr_h == 11 and curr_m > 15:
                order_placed = False
            else:
                # 价格回踩至+5.0%限价单位置触发成交
                if low_pct <= 0.05 <= high_pct:
                    signals.iloc[i] = 1
                    holding = True
                    buy_price = order_price
                    buy_date = curr_date
                    order_placed = False
        else:
            # 限时 09:30 - 11:00 之间监控并触发指标状态机
            if (curr_h == 9 and curr_m >= 30) or (curr_h == 10) or (curr_h == 11 and curr_m == 0):
                # 条件1：第一波冲高最高价首次 >= +7.2%
                if not cond1_triggered:
                    if high_pct >= 0.072:
                        cond1_triggered = True
                
                # 条件2：随后回落，连续至少3根K线最高价均 < +6.0%
                elif not cond2_triggered:
                    if high_pct < 0.06:
                        cond2_count += 1
                    else:
                        cond2_count = 0
                    if cond2_count >= 3:
                        cond2_triggered = True
                
                # 条件3：第二次冲高最高价 >= +7.2%
                elif not cond3_triggered:
                    if high_pct >= 0.072:
                        cond3_triggered = True
                
                # 条件4 & 5：再次回落踩入容差区间 [+4.8%, +5.1%] 且量能锁死
                else:
                    if low_pct <= 0.051 and high_pct >= 0.048:
                        if v_max_so_far > 0 and vol < v_max_so_far * 0.35:
                            # 触发限价买入指令（以固定涨幅+5.0%价格挂单）
                            order_placed = True
                            order_price = prev_close * 1.05
                            # 若当前K线直接满足成交价，则立刻执行
                            if low_pct <= 0.05 <= high_pct:
                                signals.iloc[i] = 1
                                holding = True
                                buy_price = order_price
                                buy_date = curr_date
                                order_placed = False