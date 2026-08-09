"""回测相关 Pydantic Schema"""

from pydantic import BaseModel, Field
from typing import Optional, List


class BacktestRunRequest(BaseModel):
    """回测执行请求"""
    stock_code: Optional[str] = Field(default=None, max_length=6, description="股票代码（单股模式必填）")
    backtest_mode: str = Field(default="single", description="回测模式: single(单股) / all_a(全A选股)")
    start_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$", description="开始日期")
    end_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$", description="结束日期")
    strategy_code: Optional[str] = Field(default=None, description="策略代码")
    model_type: Optional[str] = Field(default=None, description="模型类型（即时训练）")
    model_id: Optional[str] = Field(default=None, description="已训练模型ID（从模型仓库选择）")
    initial_capital: float = Field(default=1000000, gt=0, description="初始资金")
    adjust: str = Field(default="qfq", description="复权方式: qfq/hfq/none")
    # 高级设置
    slippage: float = Field(default=0.002, ge=0, description="滑点比例，默认0.2%")
    commission_rate: float = Field(default=0.00025, ge=0, description="佣金比例，默认万分之二点五")
    commission_min: float = Field(default=5.0, gt=0, description="最低佣金，默认5元")
    stamp_duty_rate: float = Field(default=0.0005, ge=0, description="印花税比例，默认万分之五（仅卖方收取）")
    benchmark: str = Field(default="sh000300", description="基准指数代码，默认沪深300")
    # 增强因子开关
    use_enhanced_factors: bool = Field(default=False, description="是否使用增强因子（基本面+资金面+情绪面）")
    factor_weights: Optional[dict] = Field(default=None, description="因子权重配置，如 {'roe': 0.3, 'main_net_ratio': 0.2}")
    # 全A模式参数
    top_n: int = Field(default=10, ge=1, le=50, description="全A模式：选股数量（动量排名前N）")
    rebalance_days: int = Field(default=5, ge=1, le=20, description="全A模式：调仓周期（交易日）")


class DataPreviewResponse(BaseModel):
    """数据预拉取响应"""
    name: str
    count: int


class EquityPoint(BaseModel):
    date: str
    value: float


class TradeRecord(BaseModel):
    date: str
    type: str
    price: float
    volume: Optional[float] = None
    profit: Optional[float] = None
    cost: Optional[float] = None


class PerformanceMetrics(BaseModel):
    total_return: float
    annual_return: float
    sharpe_ratio: float
    max_drawdown: float
    win_rate: float
    total_trades: int
    alpha: float = 0.0
    beta: float = 0.0
    calmar_ratio: float = 0.0
    max_drawdown_duration: int = 0
    benchmark_return: float = 0.0


class BacktestResultResponse(BaseModel):
    """回测结果响应"""
    equity_curve: List[EquityPoint]
    drawdown_curve: List[EquityPoint]
    trades: List[TradeRecord]
    metrics: PerformanceMetrics
    kline_data: Optional[List[dict]] = None
    error: Optional[str] = None