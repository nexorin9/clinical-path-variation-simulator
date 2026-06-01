"""变异报告数据模型

定义 Variation、VariationReport 等数据类，统一管理变异检测结果。
提供独立的报告数据模型，便于其他模块（CLI、CSV导出、HTML报告）引用。
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class VariationType(Enum):
    """变异类型枚举"""
    MISSING = "missing"            # 缺失操作
    DELAYED = "delayed"            # 延迟执行
    EXTRA = "extra"                # 额外操作
    REORDERED = "reordered"        # 顺序错误
    TIME_WINDOW = "time_window"    # 时间窗口违规


class VariationSeverity(Enum):
    """变异严重程度枚举"""
    REASONABLE = "reasonable"           # 合理变异
    EXECUTION_MISS = "execution_miss"   # 执行遗漏
    QUALITY_ISSUE = "quality_issue"      # 疑似质控问题


@dataclass
class Variation:
    """单个变异记录"""
    variation_type: VariationType
    operation_code: str
    operation_name: str
    severity: VariationSeverity
    expected_day: int | None = None      # 期望执行日
    actual_day: int | None = None       # 实际执行日
    delay_days: int | None = None        # 延迟天数
    phase_name: str = ""                 # 所属阶段
    description: str = ""                # 变异描述
    department: str = ""                 # 科室
    notes: str = ""                      # 备注

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "variation_type": self.variation_type.value,
            "operation_code": self.operation_code,
            "operation_name": self.operation_name,
            "severity": self.severity.value,
            "expected_day": self.expected_day,
            "actual_day": self.actual_day,
            "delay_days": self.delay_days,
            "phase_name": self.phase_name,
            "description": self.description,
            "department": self.department,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Variation":
        """从字典创建 Variation 对象"""
        var_type = data.get("variation_type", "missing")
        if isinstance(var_type, str):
            var_type = VariationType(var_type)

        severity = data.get("severity", "execution_miss")
        if isinstance(severity, str):
            severity = VariationSeverity(severity)

        return cls(
            variation_type=var_type,
            operation_code=data["operation_code"],
            operation_name=data["operation_name"],
            severity=severity,
            expected_day=data.get("expected_day"),
            actual_day=data.get("actual_day"),
            delay_days=data.get("delay_days"),
            phase_name=data.get("phase_name", ""),
            description=data.get("description", ""),
            department=data.get("department", ""),
            notes=data.get("notes", ""),
        )


@dataclass
class VariationReport:
    """变异检测报告"""
    patient_id: str
    path_id: str
    path_name: str
    variations: list[Variation] = field(default_factory=list)
    total_required_operations: int = 0
    completed_operations: int = 0
    missing_operations: int = 0
    delayed_operations: int = 0
    extra_operations: int = 0
    reasonable_variations: int = 0
    execution_misses: int = 0
    quality_issues: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "patient_id": self.patient_id,
            "path_id": self.path_id,
            "path_name": self.path_name,
            "variations": [v.to_dict() for v in self.variations],
            "statistics": {
                "total_required_operations": self.total_required_operations,
                "completed_operations": self.completed_operations,
                "missing_operations": self.missing_operations,
                "delayed_operations": self.delayed_operations,
                "extra_operations": self.extra_operations,
                "reasonable_variations": self.reasonable_variations,
                "execution_misses": self.execution_misses,
                "quality_issues": self.quality_issues,
            },
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "VariationReport":
        """从字典创建 VariationReport 对象"""
        variations = []
        for v_data in data.get("variations", []):
            variations.append(Variation.from_dict(v_data))

        stats = data.get("statistics", {})

        return cls(
            patient_id=data["patient_id"],
            path_id=data["path_id"],
            path_name=data["path_name"],
            variations=variations,
            total_required_operations=stats.get("total_required_operations", 0),
            completed_operations=stats.get("completed_operations", 0),
            missing_operations=stats.get("missing_operations", 0),
            delayed_operations=stats.get("delayed_operations", 0),
            extra_operations=stats.get("extra_operations", 0),
            reasonable_variations=stats.get("reasonable_variations", 0),
            execution_misses=stats.get("execution_misses", 0),
            quality_issues=stats.get("quality_issues", 0),
            metadata=data.get("metadata", {}),
        )

    def add_variation(self, variation: Variation) -> None:
        """添加变异并更新统计"""
        self.variations.append(variation)

        if variation.variation_type == VariationType.MISSING:
            self.missing_operations += 1
        elif variation.variation_type == VariationType.DELAYED:
            self.delayed_operations += 1
        elif variation.variation_type == VariationType.EXTRA:
            self.extra_operations += 1

        if variation.severity == VariationSeverity.REASONABLE:
            self.reasonable_variations += 1
        elif variation.severity == VariationSeverity.EXECUTION_MISS:
            self.execution_misses += 1
        elif variation.severity == VariationSeverity.QUALITY_ISSUE:
            self.quality_issues += 1

    def get_variations_by_type(self, var_type: VariationType) -> list[Variation]:
        """根据类型获取变异列表"""
        return [v for v in self.variations if v.variation_type == var_type]

    def get_variations_by_severity(self, severity: VariationSeverity) -> list[Variation]:
        """根据严重程度获取变异列表"""
        return [v for v in self.variations if v.severity == severity]

    def get_summary(self) -> dict:
        """获取报告摘要"""
        return {
            "patient_id": self.patient_id,
            "path_name": self.path_name,
            "total_variations": len(self.variations),
            "missing_operations": self.missing_operations,
            "delayed_operations": self.delayed_operations,
            "extra_operations": self.extra_operations,
            "reasonable_variations": self.reasonable_variations,
            "execution_misses": self.execution_misses,
            "quality_issues": self.quality_issues,
            "completion_rate": (
                f"{self.completed_operations}/{self.total_required_operations}"
                if self.total_required_operations > 0 else "N/A"
            ),
        }
