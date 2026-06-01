"""变异检测引擎

将患者实际执行轨迹与标准临床路径做对比，检测并分类变异。
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

from path_model import ClinicalPath, Operation, Phase
from trajectory_model import PatientTrajectory, TrajectoryEvent, EventStatus
from config_manager import VariationRulesConfig


# 获取日志记录器
def _get_logger():
    """获取变异引擎日志记录器（延迟导入避免循环依赖）"""
    from logger import get_logger
    return get_logger("variation_engine")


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


class SeverityRatingLevel(Enum):
    """变异严重程度评级"""
    MINOR = "minor"       # 轻微
    MODERATE = "moderate" # 中等
    SEVERE = "severe"     # 严重
    CRITICAL = "critical" # 危急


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


class VariationEngine:
    """变异检测引擎"""

    def __init__(self, path: ClinicalPath, trajectory: PatientTrajectory,
                 window_tolerance_days: int = 1, reasonable_codes: set[str] | None = None,
                 config: VariationRulesConfig | None = None):
        """初始化变异检测引擎

        Args:
            path: 临床路径定义
            trajectory: 患者轨迹
            window_tolerance_days: 时间窗口容差（天）
            reasonable_codes: 合理变异操作编码集合
            config: 变异规则配置（可选，用于从配置文件加载）
        """
        self.path = path
        self.trajectory = trajectory
        self.window_tolerance_days = window_tolerance_days
        self.reasonable_codes = reasonable_codes or set()
        self._config = config

    def set_config(self, config: VariationRulesConfig) -> None:
        """设置变异规则配置（支持热重载）

        Args:
            config: 变异规则配置对象
        """
        self._config = config

    def get_config(self) -> VariationRulesConfig | None:
        """获取当前配置

        Returns:
            变异规则配置对象，若未设置则返回 None
        """
        return self._config

    def _get_effective_tolerance(self, operation_code: str) -> int:
        """获取有效的时间窗口容差（优先使用配置文件的操作类型容差）

        Args:
            operation_code: 操作编码

        Returns:
            有效容差天数
        """
        if self._config is None:
            return self.window_tolerance_days

        # 从配置获取默认容差
        default_tolerance = self._config.get_default_tolerance()

        # 尝试根据操作编码推断操作类型并获取特定容差
        # 这里简化处理，实际可以从路径定义中获取操作类型
        operation_type = self._infer_operation_type(operation_code)
        if operation_type:
            return self._config.get_operation_tolerance(operation_type)

        return default_tolerance

    def _infer_operation_type(self, operation_code: str) -> str | None:
        """根据操作编码推断操作类型

        Args:
            operation_code: 操作编码

        Returns:
            操作类型（如 diagnostic, lab_test, treatment 等），若无法推断则返回 None
        """
        code_lower = operation_code.lower()
        if "lab" in code_lower or "test" in code_lower or "检验" in operation_code:
            return "lab_test"
        if "diagnos" in code_lower or "检查" in operation_code or "imaging" in code_lower:
            return "diagnostic"
        if "surg" in code_lower or "手术" in operation_code:
            return "surgery"
        if "treatment" in code_lower or "治疗" in operation_code or "therapy" in code_lower:
            return "treatment"
        if "discharge" in code_lower or "出院" in operation_code:
            return "discharge_assessment"
        return None

    def _is_reasonable_variation(self, operation_code: str) -> bool:
        """检查操作是否属于合理变异

        Args:
            operation_code: 操作编码

        Returns:
            是否为合理变异
        """
        if operation_code in self.reasonable_codes:
            return True
        if self._config and self._config.is_whitelisted(operation_code):
            return True
        return False

    def detect_all_variations(self) -> VariationReport:
        """检测所有变异

        Returns:
            变异检测报告
        """
        logger = _get_logger()
        logger.debug(f"开始变异检测: 患者 {self.trajectory.patient_id}, 路径 {self.path.id}")

        report = VariationReport(
            patient_id=self.trajectory.patient_id,
            path_id=self.path.id,
            path_name=self.path.name,
        )

        # 统计路径必需操作
        all_ops = self.path.get_all_operations()
        required_ops = [op for op in all_ops if op.required]
        report.total_required_operations = len(required_ops)

        # 已完成操作统计
        completed_events = self.trajectory.get_completed_events()
        report.completed_operations = len(completed_events)

        # 1. 时间窗口校验（根据配置决定是否启用）
        if self._config is None or self._config.is_detection_enabled("check_time_windows"):
            time_window_variations = self._check_time_window()
            for v in time_window_variations:
                report.add_variation(v)
            logger.debug(f"时间窗口检测: {len(time_window_variations)} 个变异")

        # 2. 操作顺序校验（根据配置决定是否启用）
        if self._config is None or self._config.is_detection_enabled("detect_reordered"):
            sequence_variations = self._check_operation_sequence()
            for v in sequence_variations:
                report.add_variation(v)
            logger.debug(f"顺序检测: {len(sequence_variations)} 个变异")

        # 3. 缺失操作检测（根据配置决定是否启用）
        if self._config is None or self._config.is_detection_enabled("detect_missing"):
            missing_variations = self.detect_missing_operations()
            for v in missing_variations:
                report.add_variation(v)
            logger.debug(f"缺失检测: {len(missing_variations)} 个变异")

        # 4. 额外操作检测
        extra_variations = self.detect_extra_operations()
        for v in extra_variations:
            report.add_variation(v)
        logger.debug(f"额外操作检测: {len(extra_variations)} 个变异")

        logger.debug(f"变异检测完成: 患者 {self.trajectory.patient_id}, 共 {len(report.variations)} 个变异")
        return report

    def check_time_window(self, event: TrajectoryEvent, operation: Operation) -> Variation | None:
        """检查单个事件的时间窗口

        Args:
            event: 轨迹事件
            operation: 路径操作定义

        Returns:
            若超时返回 Variation，否则返回 None
        """
        if event.actual_day is None:
            return None

        # 计算实际执行日与计划日的偏差
        delay = event.actual_day - event.planned_day

        # 获取有效容差（优先使用配置文件的操作类型容差）
        effective_tolerance = self._get_effective_tolerance(operation.code)

        # 在容差范围内视为正常
        if abs(delay) <= effective_tolerance:
            return None

        # 判断严重程度（优先使用配置文件的合理变异判断）
        if self._is_reasonable_variation(operation.code):
            severity = VariationSeverity.REASONABLE
        elif operation.required:
            severity = VariationSeverity.EXECUTION_MISS
        else:
            severity = VariationSeverity.QUALITY_ISSUE

        phase_name = ""
        for phase in self.path.phases:
            if phase.start_day <= event.actual_day <= phase.end_day:
                phase_name = phase.name
                break

        return Variation(
            variation_type=VariationType.TIME_WINDOW,
            operation_code=operation.code,
            operation_name=operation.name,
            severity=severity,
            expected_day=event.planned_day,
            actual_day=event.actual_day,
            delay_days=delay,
            phase_name=phase_name,
            description=f"执行时间超出允许范围，延迟{delay}天" if delay > 0 else f"执行时间提前{-delay}天",
            department=event.department,
        )

    def _check_time_window(self) -> list[Variation]:
        """检查所有事件的时间窗口合规性"""
        variations = []
        completed_events = self.trajectory.get_completed_events()

        for event in completed_events:
            operation = self.path.get_operation_by_code(event.operation_code)
            if operation is None:
                continue

            variation = self.check_time_window(event, operation)
            if variation:
                variations.append(variation)

        return variations

    def check_operation_sequence(self, events: list[TrajectoryEvent]) -> list[Variation]:
        """检查操作顺序

        核心原则：后续阶段的操作不能先于前置阶段执行

        Args:
            events: 已排序的事件列表

        Returns:
            顺序违规变异列表
        """
        variations = []
        # 按日期排序事件
        sorted_events = sorted(events, key=lambda e: (e.actual_day or e.planned_day, e.event_time or datetime.min))

        # 建立阶段顺序映射
        phase_order = {phase.name: idx for idx, phase in enumerate(self.path.phases)}

        # 获取每个操作的阶段
        event_phase_map: dict[str, str] = {}
        for event in sorted_events:
            for phase in self.path.phases:
                for op in phase.operations:
                    if op.code == event.operation_code:
                        event_phase_map[event.event_id] = phase.name

        # 检查顺序违规
        prev_phase_idx = -1
        for event in sorted_events:
            if event.event_id not in event_phase_map:
                continue

            phase_name = event_phase_map[event.event_id]
            curr_phase_idx = phase_order.get(phase_name, 0)

            # 如果当前操作在更早的阶段，但实际执行日晚于已执行的操作，则违规
            # 这是一个简化的顺序检测，实际更复杂
            if curr_phase_idx < prev_phase_idx:
                operation = self.path.get_operation_by_code(event.operation_code)
                if operation and operation.required:
                    severity = VariationSeverity.QUALITY_ISSUE
                else:
                    severity = VariationSeverity.REASONABLE

                variations.append(Variation(
                    variation_type=VariationType.REORDERED,
                    operation_code=event.operation_code,
                    operation_name=event.operation_name,
                    severity=severity,
                    expected_day=event.planned_day,
                    actual_day=event.actual_day,
                    phase_name=phase_name,
                    description=f"操作顺序违规：应在{phase_name}阶段执行",
                    department=event.department,
                ))

            prev_phase_idx = max(prev_phase_idx, curr_phase_idx)

        return variations

    def _check_operation_sequence(self) -> list[Variation]:
        """检查所有操作顺序"""
        completed_events = self.trajectory.get_completed_events()
        return self.check_operation_sequence(completed_events)

    def detect_missing_operations(self) -> list[Variation]:
        """检测缺失的操作

        Returns:
            缺失操作变异列表
        """
        variations = []
        all_ops = self.path.get_all_operations()

        # 获取已完成的操作编码
        completed_codes = {
            e.operation_code for e in self.trajectory.get_completed_events()
        }

        for phase in self.path.phases:
            for op in phase.operations:
                # 只检查必需操作
                if not op.required:
                    continue

                # 检查是否缺失
                if op.code not in completed_codes:
                    # 判断严重程度（使用配置文件的合理变异判断）
                    if self._is_reasonable_variation(op.code):
                        severity = VariationSeverity.REASONABLE
                    else:
                        severity = VariationSeverity.EXECUTION_MISS

                    variations.append(Variation(
                        variation_type=VariationType.MISSING,
                        operation_code=op.code,
                        operation_name=op.name,
                        severity=severity,
                        expected_day=op.min_day,
                        actual_day=None,
                        phase_name=phase.name,
                        description=f"缺失必需操作：{op.name}",
                        department=op.department,
                    ))

        return variations

    def detect_extra_operations(self) -> list[Variation]:
        """检测额外操作（患者轨迹中有但路径定义中无的操作）

        Returns:
            额外操作变异列表
        """
        variations = []
        path_codes = {op.code for op in self.path.get_all_operations()}

        completed_events = self.trajectory.get_completed_events()

        for event in completed_events:
            if event.operation_code not in path_codes:
                # 额外操作默认标记为合理变异（可能是医生根据病情额外开的医嘱）
                variations.append(Variation(
                    variation_type=VariationType.EXTRA,
                    operation_code=event.operation_code,
                    operation_name=event.operation_name,
                    severity=VariationSeverity.REASONABLE,
                    actual_day=event.actual_day,
                    phase_name="",
                    description=f"额外操作：{event.operation_name}",
                    department=event.department,
                    notes="可能是根据病情需要的额外医嘱",
                ))

        return variations

    def classify_variation(self, variation: Variation) -> VariationSeverity:
        """对变异进行分类

        Args:
            variation: 变异记录

        Returns:
            变异严重程度
        """
        # 已在创建时分类，此处可作调整
        return variation.severity


class VariationSeverityRating:
    """变异严重程度自动评级器

    根据变异类型、延迟天数、影响范围综合评分。
    """

    # 变异类型权重
    VARIATION_TYPE_WEIGHTS = {
        VariationType.MISSING: 1.0,
        VariationType.EXTRA: 0.7,
        VariationType.DELAYED: 0.5,
        VariationType.REORDERED: 0.3,
        VariationType.TIME_WINDOW: 0.4,
    }

    # 严重程度阈值配置
    DEFAULT_THRESHOLDS = {
        "minor": 0.3,
        "moderate": 0.6,
        "severe": 0.8,
        "critical": 1.0,
    }

    def __init__(self, thresholds: dict | None = None):
        """初始化评级器

        Args:
            thresholds: 严重程度阈值配置，若为 None 则使用默认值
        """
        self.thresholds = thresholds or self.DEFAULT_THRESHOLDS.copy()

    def calculate_score(self, variation: Variation) -> float:
        """计算变异严重程度评分

        Args:
            variation: 变异记录

        Returns:
            评分分数（0-1），分数越高越严重
        """
        # 基础分数：根据变异类型
        base_score = self.VARIATION_TYPE_WEIGHTS.get(variation.variation_type, 0.5)

        # 延迟因子：延迟天数越多越严重
        delay_factor = 0.0
        if variation.delay_days is not None and variation.delay_days > 0:
            # 延迟天数越多，因子越大（每天增加 0.05，最多增加 0.3）
            delay_factor = min(variation.delay_days * 0.05, 0.3)

        # 严重程度因子
        severity_factor = 0.0
        if variation.severity == VariationSeverity.EXECUTION_MISS:
            severity_factor = 0.2
        elif variation.severity == VariationSeverity.QUALITY_ISSUE:
            severity_factor = 0.3

        # 综合评分
        total_score = base_score + delay_factor + severity_factor
        return min(total_score, 1.0)

    def get_rating(self, variation: Variation) -> SeverityRatingLevel:
        """获取变异严重程度评级

        Args:
            variation: 变异记录

        Returns:
            严重程度评级
        """
        score = self.calculate_score(variation)

        if score >= self.thresholds["critical"]:
            return SeverityRatingLevel.CRITICAL
        elif score >= self.thresholds["severe"]:
            return SeverityRatingLevel.SEVERE
        elif score >= self.thresholds["moderate"]:
            return SeverityRatingLevel.MODERATE
        else:
            return SeverityRatingLevel.MINOR

    def rate_report(self, report: VariationReport) -> dict[str, int]:
        """对报告中的所有变异进行评级

        Args:
            report: 变异检测报告

        Returns:
            各评级数量统计
        """
        ratings = {
            "minor": 0,
            "moderate": 0,
            "severe": 0,
            "critical": 0,
        }

        for variation in report.variations:
            rating = self.get_rating(variation)
            ratings[rating.value] += 1

        return ratings


def detect_variations(path: ClinicalPath, trajectory: PatientTrajectory,
                     window_tolerance_days: int = 1,
                     reasonable_codes: set[str] | None = None,
                     config: VariationRulesConfig | None = None) -> VariationReport:
    """便捷函数：检测患者轨迹相对于临床路径的变异

    Args:
        path: 临床路径定义
        trajectory: 患者轨迹
        window_tolerance_days: 时间窗口容差（天）
        reasonable_codes: 合理变异操作编码集合
        config: 变异规则配置（可选，用于从配置文件加载）

    Returns:
        变异检测报告
    """
    engine = VariationEngine(path, trajectory, window_tolerance_days, reasonable_codes, config)
    return engine.detect_all_variations()