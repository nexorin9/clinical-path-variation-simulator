"""国际化和多语言支持模块

提供中英文报告模板切换支持。
"""

from enum import Enum
from typing import Callable


class Language(Enum):
    """支持的语种枚举"""
    ZH = "zh"
    EN = "en"


# =============================================================================
# 中英文标签映射
# =============================================================================

class VariationTypeLabels:
    """变异类型标签（中英文）"""

    _labels = {
        Language.ZH: {
            "MISSING": "缺失",
            "DELAYED": "延迟",
            "EXTRA": "额外",
            "REORDERED": "顺序错误",
            "TIME_WINDOW": "时间窗口",
        },
        Language.EN: {
            "MISSING": "Missing",
            "DELAYED": "Delayed",
            "EXTRA": "Extra",
            "REORDERED": "Reordered",
            "TIME_WINDOW": "Time Window",
        },
    }

    @classmethod
    def get(cls, variation_type_value: str, lang: Language = Language.ZH) -> str:
        """获取变异类型标签"""
        return cls._labels.get(lang, cls._labels[Language.ZH]).get(
            variation_type_value.upper(),
            variation_type_value
        )


class SeverityLabels:
    """严重程度标签（中英文）"""

    _labels = {
        Language.ZH: {
            "reasonable": "合理变异",
            "execution_miss": "执行遗漏",
            "quality_issue": "疑似质控问题",
        },
        Language.EN: {
            "reasonable": "Reasonable Variation",
            "execution_miss": "Execution Miss",
            "quality_issue": "Quality Issue",
        },
    }

    @classmethod
    def get(cls, severity_value: str, lang: Language = Language.ZH) -> str:
        """获取严重程度标签"""
        return cls._labels.get(lang, cls._labels[Language.ZH]).get(
            severity_value.lower(),
            severity_value
        )


class ReportLabels:
    """报告通用标签（中英文）"""

    _labels = {
        Language.ZH: {
            "patient_id": "患者ID",
            "path_name": "路径名称",
            "path_id": "路径ID",
            "completion_rate": "完成率",
            "total_variations": "变异总数",
            "variation_classification": "变异分类统计",
            "variation_details": "变异详情",
            "overall_stats": "整体统计摘要",
            "overall": "整体统计",
            "patient_summary": "患者变异摘要",
            "total_patients": "患者总数",
            "total_operations": "总操作数",
            "completed_operations": "已完成",
            "missing_operations": "缺失操作",
            "delayed_operations": "延迟执行",
            "extra_operations": "额外操作",
            "severity_distribution": "严重程度分布",
            "operation_code": "操作编码",
            "operation_name": "操作名称",
            "expected_day": "期望日",
            "actual_day": "实际日",
            "delay_days": "延迟天数",
            "phase": "阶段",
            "severity": "严重程度",
            "variation_type": "变异类型",
            "no_variations": "无变异",
            "no_report_data": "没有可显示的报告数据",
        },
        Language.EN: {
            "patient_id": "Patient ID",
            "path_name": "Path Name",
            "path_id": "Path ID",
            "completion_rate": "Completion Rate",
            "total_variations": "Total Variations",
            "variation_classification": "Variation Classification",
            "variation_details": "Variation Details",
            "overall_stats": "Overall Statistics Summary",
            "overall": "Overall",
            "patient_summary": "Patient Variation Summary",
            "total_patients": "Total Patients",
            "total_operations": "Total Operations",
            "completed_operations": "Completed",
            "missing_operations": "Missing Operations",
            "delayed_operations": "Delayed Operations",
            "extra_operations": "Extra Operations",
            "severity_distribution": "Severity Distribution",
            "operation_code": "Operation Code",
            "operation_name": "Operation Name",
            "expected_day": "Expected Day",
            "actual_day": "Actual Day",
            "delay_days": "Delay Days",
            "phase": "Phase",
            "severity": "Severity",
            "variation_type": "Variation Type",
            "no_variations": "No Variations",
            "no_report_data": "No report data available",
        },
    }

    @classmethod
    def get(cls, key: str, lang: Language = Language.ZH) -> str:
        """获取报告标签"""
        return cls._labels.get(lang, cls._labels[Language.ZH]).get(key, key)


# =============================================================================
# 运行时语言配置
# =============================================================================

_current_language = Language.ZH


def set_language(lang: Language | str) -> None:
    """设置当前语言

    Args:
        lang: 语言代码 ("zh"/"en") 或 Language 枚举值
    """
    global _current_language
    if isinstance(lang, str):
        lang = Language(lang.lower())
    _current_language = lang


def get_language() -> Language:
    """获取当前语言"""
    return _current_language


def get_current_language() -> Language:
    """获取当前语言（同 get_language）"""
    return _current_language


def t(label_key: str, lang: Language | None = None) -> str:
    """翻译标签

    Args:
        label_key: 标签键名
        lang: 语言（若为 None，则使用当前语言）

    Returns:
        翻译后的标签文本
    """
    if lang is None:
        lang = _current_language
    return ReportLabels.get(label_key, lang)


def t_variation_type(variation_type_value: str, lang: Language | None = None) -> str:
    """翻译变异类型标签"""
    if lang is None:
        lang = _current_language
    return VariationTypeLabels.get(variation_type_value, lang)


def t_severity(severity_value: str, lang: Language | None = None) -> str:
    """翻译严重程度标签"""
    if lang is None:
        lang = _current_language
    return SeverityLabels.get(severity_value, lang)


# =============================================================================
# 格式化模板函数
# =============================================================================

def format_variation_type_label(value: str, lang: Language | None = None) -> str:
    """格式化变异类型标签（兼容旧接口）"""
    return t_variation_type(value, lang)


def format_severity_label(value: str, lang: Language | None = None) -> str:
    """格式化严重程度标签（兼容旧接口）"""
    return t_severity(value, lang)


def create_formatter(lang: Language) -> Callable[[str], str]:
    """创建指定语言的格式化函数

    Args:
        lang: 语言

    Returns:
        格式化函数
    """
    def formatter(key: str) -> str:
        return ReportLabels.get(key, lang)
    return formatter