"""数据质量监控与异常处理

提供数据源健康检查、数据完整性验证、异常检测与告警。
"""

import logging
import time
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class DataSourceHealth:
    """数据源健康状态"""
    name: str
    status: str  # healthy, degraded, down
    last_check: str
    response_time_ms: float = 0
    error_message: str = ""
    success_rate: float = 100.0  # 最近N次请求的成功率
    check_count: int = 0


@dataclass
class DataQualityReport:
    """数据质量报告"""
    timestamp: str
    source: str
    completeness: float = 100.0  # 数据完整性(%)
    accuracy: float = 100.0  # 数据准确性(%)
    freshness: str = ""  # 数据新鲜度
    issues: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


class DataQualityMonitor:
    """数据质量监控器"""

    def __init__(self):
        self._health_cache: Dict[str, DataSourceHealth] = {}
        self._check_history: Dict[str, List[bool]] = {}  # 最近N次检查结果
        self._max_history = 20  # 保留最近20次检查

    def check_source_health(self, source_name: str, check_func) -> DataSourceHealth:
        """检查数据源健康状态

        Args:
            source_name: 数据源名称
            check_func: 检查函数，返回 (success: bool, response_time_ms: float, error: str)
        """
        start = time.time()
        try:
            success, response_time, error = check_func()
        except Exception as e:
            success = False
            response_time = (time.time() - start) * 1000
            error = str(e)

        # 更新历史记录
        if source_name not in self._check_history:
            self._check_history[source_name] = []
        self._check_history[source_name].append(success)
        if len(self._check_history[source_name]) > self._max_history:
            self._check_history[source_name] = self._check_history[source_name][-self._max_history:]

        # 计算成功率
        history = self._check_history[source_name]
        success_rate = (sum(history) / len(history) * 100) if history else 100.0

        # 判断状态
        if success_rate >= 90:
            status = "healthy"
        elif success_rate >= 50:
            status = "degraded"
        else:
            status = "down"

        health = DataSourceHealth(
            name=source_name,
            status=status,
            last_check=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            response_time_ms=round(response_time, 2),
            error_message=error if not success else "",
            success_rate=round(success_rate, 2),
            check_count=len(history),
        )
        self._health_cache[source_name] = health
        return health

    def get_all_health(self) -> Dict[str, DataSourceHealth]:
        """获取所有数据源健康状态"""
        return self._health_cache.copy()

    def validate_data_completeness(self, data: Dict[str, Any], required_fields: List[str]) -> DataQualityReport:
        """验证数据完整性

        Args:
            data: 待验证的数据字典
            required_fields: 必填字段列表
        """
        issues = []
        warnings = []
        missing = [f for f in required_fields if f not in data or data[f] is None]
        completeness = ((len(required_fields) - len(missing)) / len(required_fields) * 100) if required_fields else 100.0

        if missing:
            issues.append(f"缺失字段: {', '.join(missing)}")

        # 检查空值
        empty_fields = [f for f in required_fields if f in data and (data[f] == "" or data[f] == [] or data[f] == {})]
        if empty_fields:
            warnings.append(f"空值字段: {', '.join(empty_fields)}")

        return DataQualityReport(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            source="completeness_check",
            completeness=round(completeness, 2),
            issues=issues,
            warnings=warnings,
        )

    def validate_numeric_range(self, value: float, field_name: str, min_val: float = None, max_val: float = None) -> Optional[str]:
        """验证数值范围"""
        if min_val is not None and value < min_val:
            return f"{field_name} 值 {value} 低于最小值 {min_val}"
        if max_val is not None and value > max_val:
            return f"{field_name} 值 {value} 超过最大值 {max_val}"
        return None

    def detect_anomalies(self, values: List[float], threshold_sigma: float = 3.0) -> List[int]:
        """异常值检测（基于标准差）

        Args:
            values: 数值序列
            threshold_sigma: 阈值（标准差倍数）

        Returns:
            异常值的索引列表
        """
        if len(values) < 3:
            return []

        import numpy as np
        arr = np.array(values)
        mean = np.mean(arr)
        std = np.std(arr)
        if std == 0:
            return []

        z_scores = np.abs((arr - mean) / std)
        anomaly_indices = np.where(z_scores > threshold_sigma)[0]
        return anomaly_indices.tolist()

    def check_data_freshness(self, data_timestamp: str, max_age_hours: int = 24) -> bool:
        """检查数据新鲜度

        Args:
            data_timestamp: 数据时间戳 (YYYY-MM-DD 或 YYYY-MM-DD HH:MM:SS)
            max_age_hours: 最大允许年龄（小时）

        Returns:
            是否新鲜
        """
        try:
            if len(data_timestamp) == 10:
                dt = datetime.strptime(data_timestamp, "%Y-%m-%d")
            else:
                dt = datetime.strptime(data_timestamp[:19], "%Y-%m-%d %H:%M:%S")
            age = datetime.now() - dt
            return age.total_seconds() < max_age_hours * 3600
        except Exception:
            return False

    def generate_quality_report(self, source_name: str, data: Dict[str, Any], required_fields: List[str] = None) -> DataQualityReport:
        """生成综合数据质量报告"""
        report = DataQualityReport(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            source=source_name,
        )

        # 完整性检查
        if required_fields:
            completeness_report = self.validate_data_completeness(data, required_fields)
            report.completeness = completeness_report.completeness
            report.issues.extend(completeness_report.issues)
            report.warnings.extend(completeness_report.warnings)

        # 新鲜度检查
        if "date" in data or "report_date" in data:
            ts = data.get("date") or data.get("report_date", "")
            if ts:
                report.freshness = ts
                if not self.check_data_freshness(ts):
                    report.warnings.append(f"数据可能过期: {ts}")

        # 健康状态
        health = self._health_cache.get(source_name)
        if health:
            if health.status == "down":
                report.issues.append(f"数据源 {source_name} 不可用")
                report.accuracy = 0
            elif health.status == "degraded":
                report.warnings.append(f"数据源 {source_name} 性能下降 (成功率: {health.success_rate}%)")
                report.accuracy = health.success_rate

        return report


# 预定义的数据源检查函数
def check_eastmoney_api() -> tuple:
    """检查东财API可用性"""
    import requests
    start = time.time()
    try:
        r = requests.get(
            "https://push2.eastmoney.com/api/qt/clist/get",
            params={"pn": 1, "pz": 1, "fs": "m:1+t:2"},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
        elapsed = (time.time() - start) * 1000
        if r.status_code == 200:
            return True, elapsed, ""
        return False, elapsed, f"HTTP {r.status_code}"
    except Exception as e:
        return False, (time.time() - start) * 1000, str(e)


def check_tencent_api() -> tuple:
    """检查腾讯API可用性"""
    import requests
    start = time.time()
    try:
        r = requests.get(
            "https://qt.gtimg.cn/q=sh000001",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
        elapsed = (time.time() - start) * 1000
        if r.status_code == 200 and len(r.text) > 10:
            return True, elapsed, ""
        return False, elapsed, "Empty response"
    except Exception as e:
        return False, (time.time() - start) * 1000, str(e)


def check_ths_api() -> tuple:
    """检查同花顺API可用性"""
    import requests
    start = time.time()
    try:
        r = requests.get(
            "https://dq.10jqka.com.cn/fuyao/hot_list_data/out/hot_list/v1/stock",
            params={"stock_type": "a", "type": "hour", "list_type": "normal"},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
        elapsed = (time.time() - start) * 1000
        if r.status_code == 200:
            return True, elapsed, ""
        return False, elapsed, f"HTTP {r.status_code}"
    except Exception as e:
        return False, (time.time() - start) * 1000, str(e)


# 全局单例
data_quality_monitor = DataQualityMonitor()
