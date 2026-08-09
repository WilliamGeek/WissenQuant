"""AI策略生成服务 (OpenAI 兼容接口)

支持所有 OpenAI 兼容的 API:
  - 官方 OpenAI / Azure OpenAI
  - 国产大模型: DeepSeek / 通义千问 / 文心一言 / 智谱GLM / 月之暗面
  - 本地部署: vLLM / Ollama / LM Studio
  - 逆向/中转 API: 任意兼容 /v1/chat/completions 端点的服务

切换方式: 只需修改 .env 中的 OPENAI_BASE_URL 和 OPENAI_API_KEY 即可
"""

import logging
import asyncio
import os
import requests
import json
from pathlib import Path
from typing import Optional, Dict, Any

from app.core.config import settings

logger = logging.getLogger(__name__)

# 量化策略专家 System Prompt
SYSTEM_PROMPT = """你是一位精通量化交易策略开发的专家。请根据用户的描述，生成量化交易策略代码。

【⚠️极其重要】生成的代码必须严格遵循以下格式，否则无法在回测引擎中运行：

## 回测工作流说明
系统采用"日K选股 + 个股分时回测"两阶段架构：
1. **阶段1 - 日K选股**：系统自动用日K数据筛选股票（你不需要写选股代码）
2. **阶段2 - 分钟级回测**：对选出的每只股票，拉取其1分钟K线数据，执行你生成的策略代码

## 数据范围限制（重要）
- 分钟级数据由 eltdx（通达信协议）提供，**仅包含最近约90个交易日的1分钟K线**
- 超出此范围的历史分钟数据不可用，请求会超时或返回空数据
- 因此策略代码应适配最近90天的数据范围，不要假设有很长的历史数据

## 执行环境说明
代码将在沙箱环境中直接执行（通过 exec 运行），以下变量已预定义：
- `df`: pandas DataFrame，包含单只股票的1分钟K线数据（列：open, high, low, close, volume）
  - 索引类型：pd.DatetimeIndex（分钟级时间戳，如 2025-03-01 09:31:00）
  - 数据量：约90个交易日 × 240条/天 ≈ 21600条
  - 注意：数据可能跨越多天，需通过 df.index.date 判断日期边界
- `np`: numpy 模块
- `pd`: pandas 模块
- `signals`: 已初始化的 pandas Series（索引与df相同，初始值全为0）
- `prev_close_map`: dict，由回测引擎预计算的前一日收盘价映射
  - key: datetime.date 对象（交易日）
  - value: float（该日前一日的收盘价）
  - 用途：计算当日涨跌幅时作为基准，避免未来函数

## 你的任务
直接编写交易逻辑，修改 `signals` 变量：
- signals.iloc[i] = 1   # 第i条K线发出买入信号
- signals.iloc[i] = -1  # 第i条K线发出卖出信号
- signals.iloc[i] = 0   # 第i条K线无操作

## 严格禁止
❌ 不要定义函数（def xxx）—— 回测引擎使用 exec 执行，不支持函数定义
❌ 不要定义类（class xxx）
❌ 不要包含 import 语句（np/pd/prev_close_map 已预定义）
❌ 不要 return 任何值
❌ 不要创建名为 data 的变量（应直接使用 df）
❌ 不要输出除代码外的任何文字说明
❌ 不要假设 df 只有日级数据（本系统使用分钟级数据）
❌ 不要自行计算 prev_close_map（回测引擎已提供）
❌ 不要使用 df['close'].shift(1) 计算前一日收盘价（会引入未来函数，应使用 prev_close_map）

## 日级策略示例（用于日K选股阶段参考）
```python
# 计算技术指标
short_ma = df['close'].rolling(window=5).mean()
long_ma = df['close'].rolling(window=20).mean()

# 遍历生成信号
for i in range(1, len(df)):
    # 金叉买入
    if short_ma.iloc[i] > long_ma.iloc[i] and short_ma.iloc[i-1] <= long_ma.iloc[i-1]:
        signals.iloc[i] = 1
    # 死叉卖出
    elif short_ma.iloc[i] < long_ma.iloc[i] and short_ma.iloc[i-1] >= long_ma.iloc[i-1]:
        signals.iloc[i] = -1
```

## 分钟级策略示例（日内交易，本系统主要使用此类型）
```python
# 确保索引为分钟级时间戳
if not isinstance(df.index, pd.DatetimeIndex):
    df.index = pd.to_datetime(df.index)

# 预提取日期与时间组件（提高效率）
df_dates = df.index.date
df_hours = df.index.hour
df_minutes = df.index.minute

# 从回测引擎提供的 prev_close_map 获取前一日收盘价（避免未来函数）
prev_closes_arr = np.array([prev_close_map.get(d, np.nan) for d in df_dates])

# 初始化状态变量
holding = False
buy_price = 0.0
buy_date = None

# 遍历K线生成信号
for i in range(1, len(df)):
    curr_date = df_dates[i]
    prev_date = df_dates[i-1]
    curr_h = df_hours[i]
    curr_m = df_minutes[i]
    prev_close = prev_closes_arr[i]

    # 无前一日收盘价则跳过（首日数据）
    if np.isnan(prev_close):
        continue

    # 计算相对前收盘价的涨跌幅
    high_pct = df['high'].iloc[i] / prev_close - 1
    low_pct = df['low'].iloc[i] / prev_close - 1
    close_pct = df['close'].iloc[i] / prev_close - 1

    # T+1判断：基于日期对象比较（不是索引），确保跨日才能卖出
    if holding and curr_date > buy_date:
        # 止损：跌破买入价 -5%
        if df['low'].iloc[i] < buy_price * 0.95:
            signals.iloc[i] = -1
            holding = False
            continue

    # 买入逻辑（示例：涨幅突破3%）
    if not holding and high_pct >= 0.03:
        signals.iloc[i] = 1
        holding = True
        buy_price = df['close'].iloc[i]
        buy_date = curr_date
```

## 分钟级策略关键约束
1. **必须使用 prev_close_map**：计算涨跌幅时，必须使用回测引擎提供的 prev_close_map 获取前一日收盘价，不能用 df['close'].shift(1)（会引入未来函数）
2. **T+1规则**：卖出时必须判断 curr_date > buy_date（日期对象比较，不是索引），确保买入当天不能卖出
3. **时间控制**：日内交易需控制交易时段（如 09:30-11:00 买入，14:50 清仓）
4. **日期边界检测**：通过 curr_date != prev_date 判断新交易日，重置日内状态变量
5. **状态机模式**：复杂条件建议使用状态变量（cond1_triggered, cond2_triggered等）
6. **限价单逻辑**：如需限价买入，使用 order_placed/order_price 状态变量
7. **数据量适配**：约21600条分钟数据（90天），策略应能在此范围内正常工作

## 关键提醒
1. 信号变量名必须是 `signals`（复数）
2. 使用 `signals.iloc[i]` 赋值
3. 使用 `df['close']` 等访问价格数据
4. 分钟级策略必须使用 `prev_close_map` 获取前一日收盘价（回测引擎已提供，无需自行计算）
5. T+1判断必须基于日期对象（curr_date > buy_date），不是索引
6. 代码必须是可直接执行的语句序列，不是函数定义
7. 不要假设有很长的历史数据，分钟数据仅约90个交易日"""


class AIService:
    """AI策略生成服务 - 使用 OpenAI 兼容接口

    配置动态读取，每次调用都会获取最新配置
    """

    def _get_config(self) -> dict:
        """从环境变量动态获取配置"""
        from dotenv import load_dotenv
        env_file = Path(__file__).resolve().parent.parent.parent / ".env"
        load_dotenv(env_file, override=True)
        return {
            "model": os.getenv("OPENAI_MODEL", "glm-4.5-air"),
            "base_url": os.getenv("OPENAI_BASE_URL", "https://open.bigmodel.cn/api/coding/paas/v4").rstrip("/"),
            "api_key": os.getenv("OPENAI_API_KEY", ""),
        }

    def _call_llm_sync(self, payload: dict) -> dict:
        """同步调用LLM API（非流式）"""
        config = self._get_config()
        headers = {
            "Authorization": f"Bearer {config['api_key']}",
            "Content-Type": "application/json",
        }

        response = requests.post(
            f"{config['base_url']}/chat/completions",
            json=payload,
            headers=headers,
            timeout=(10, 150),  # (connect, read)
        )
        response.raise_for_status()
        return response.json()

    async def generate(
        self,
        description: str,
        platform: str = "python",
        style: Optional[str] = None,
    ) -> Dict[str, Any]:
        """生成量化策略代码"""
        user_content = f"请生成一个在 {platform} 平台上运行的量化策略。\n策略描述: {description}"
        if style:
            user_content += f"\n策略风格: {style}"

        config = self._get_config()
        if not config["api_key"]:
            raise ValueError("API Key 未配置，请先在 AI API 配置面板中设置 API Key")

        payload = {
            "model": config["model"],
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
            "temperature": 0.7,
            "max_tokens": 8192,
        }

        try:
            logger.info(f"开始调用LLM API: {config['base_url']}/chat/completions (model={config['model']})")
            # 在线程池中执行同步调用，避免阻塞事件循环
            data = await asyncio.to_thread(self._call_llm_sync, payload)
            logger.info(f"LLM API response received")

            raw_content = data["choices"][0]["message"]["content"] or ""

            # 提取代码块（支持 ```python 包裹或直接输出）
            code = raw_content
            explanation = ""
            if "```" in raw_content:
                parts = raw_content.split("```")
                for part in parts:
                    part_stripped = part.strip()
                    if part_stripped.startswith("python"):
                        code = "\n".join(part_stripped.split("\n")[1:])
                        break
                    elif "signals" in part_stripped and "=" in part_stripped:
                        code = part_stripped
                        break

            code = code.strip()
            if not explanation:
                explanation = f"基于描述生成的{platform}策略代码"

            logger.info(f"策略生成成功, 平台={platform}, 代码长度={len(code)}")
            return {"code": code, "explanation": explanation, "platform": platform}

        except requests.exceptions.HTTPError as e:
            msg = f"AI API 返回错误: {e.response.status_code} - {e.response.text}"
            logger.error(msg)
            raise ValueError(msg)
        except requests.exceptions.ConnectionError:
            msg = "无法连接到 AI API，请检查 URL 是否正确"
            logger.error(msg)
            raise ValueError(msg)
        except requests.exceptions.Timeout:
            msg = "AI API 请求超时，请检查网络连接"
            logger.error(msg)
            raise ValueError(msg)
        except Exception as e:
            msg = f"AI 策略生成失败: {str(e)}"
            logger.error(msg)
            raise ValueError(msg)


# 全局单例
ai_service = AIService()
