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

## 执行环境说明
代码将在沙箱环境中直接执行，以下变量已预定义：
- `df`: pandas DataFrame，包含股票OHLCV数据（列：open, high, low, close, volume）
- `np`: numpy 模块
- `pd`: pandas 模块
- `signals`: 已初始化的 pandas Series（索引与df相同，初始值全为0）

## 你的任务
直接编写交易逻辑，修改 `signals` 变量：
- signals[i] = 1   # 第i天发出买入信号
- signals[i] = -1  # 第i天发出卖出信号  
- signals[i] = 0   # 第i天无操作

## 严格禁止
❌ 不要定义函数（def xxx）
❌ 不要定义类（class xxx）
❌ 不要包含import语句
❌ 不要return任何值
❌ 不要创建名为data的变量（应直接使用df）
❌ 不要输出除代码外的任何文字

## 正确示例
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

## 关键提醒
1. 信号变量名必须是 `signals`（复数）
2. 使用 `signals.iloc[i]` 或 `signals.loc[date]` 赋值
3. 使用 `df['close']` 等访问价格数据
4. 代码必须是可直接执行的语句序列，不是函数定义"""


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
