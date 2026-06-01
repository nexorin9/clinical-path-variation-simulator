"""CSV 导出模块

将变异报告导出为 CSV 格式，便于质控员二次编辑。
支持单患者导出和批量患者汇总导出。
"""

import csv
from pathlib import Path
from typing import TextIO

from report_model import VariationReport, Variation, VariationType, VariationSeverity


# CSV 字段映射定义
PATIENT_VARIATION_FIELDS = [
    ("patient_id", "患者ID"),
    ("path_name", "路径名称"),
    ("variation_type", "变异类型"),
    ("operation_code", "操作编码"),
    ("operation_name", "操作名称"),
    ("severity", "严重程度"),
    ("expected_day", "期望执行日"),
    ("actual_day", "实际执行日"),
    ("delay_days", "延迟天数"),
    ("phase_name", "所属阶段"),
    ("department", "科室"),
    ("description", "变异描述"),
    ("notes", "备注"),
]

BATCH_SUMMARY_FIELDS = [
    ("patient_id", "患者ID"),
    ("path_name", "路径名称"),
    ("total_variations", "变异总数"),
    ("missing_operations", "缺失操作数"),
    ("delayed_operations", "延迟操作数"),
    ("extra_operations", "额外操作数"),
    ("reasonable_variations", "合理变异数"),
    ("execution_misses", "执行遗漏数"),
    ("quality_issues", "疑似质控问题数"),
    ("completion_rate", "完成率"),
]


def variation_to_row(variation: Variation, patient_id: str = "", path_name: str = "") -> dict:
    """将单个变异转换为 CSV 行

    Args:
        variation: 变异记录
        patient_id: 患者ID
        path_name: 路径名称

    Returns:
        CSV 行字典
    """
    return {
        "patient_id": patient_id,
        "path_name": path_name,
        "variation_type": _get_variation_type_label(variation.variation_type),
        "operation_code": variation.operation_code,
        "operation_name": variation.operation_name,
        "severity": _get_severity_label(variation.severity),
        "expected_day": variation.expected_day if variation.expected_day is not None else "",
        "actual_day": variation.actual_day if variation.actual_day is not None else "",
        "delay_days": variation.delay_days if variation.delay_days is not None else "",
        "phase_name": variation.phase_name,
        "department": variation.department,
        "description": variation.description,
        "notes": variation.notes,
    }


def report_to_patient_csv_row(report: VariationReport, variation: Variation) -> dict:
    """将报告中的变异转换为 CSV 行

    Args:
        report: 变异报告
        variation: 变异记录

    Returns:
        CSV 行字典
    """
    return variation_to_row(variation, report.patient_id, report.path_name)


def report_to_summary_row(report: VariationReport) -> dict:
    """将报告转换为汇总 CSV 行

    Args:
        report: 变异报告

    Returns:
        CSV 行字典
    """
    return {
        "patient_id": report.patient_id,
        "path_name": report.path_name,
        "total_variations": len(report.variations),
        "missing_operations": report.missing_operations,
        "delayed_operations": report.delayed_operations,
        "extra_operations": report.extra_operations,
        "reasonable_variations": report.reasonable_variations,
        "execution_misses": report.execution_misses,
        "quality_issues": report.quality_issues,
        "completion_rate": f"{report.completed_operations}/{report.total_required_operations}"
                          if report.total_required_operations > 0 else "N/A",
    }


def _get_variation_type_label(var_type: VariationType) -> str:
    """获取变异类型中文标签"""
    labels = {
        VariationType.MISSING: "缺失操作",
        VariationType.DELAYED: "延迟执行",
        VariationType.EXTRA: "额外操作",
        VariationType.REORDERED: "顺序错误",
        VariationType.TIME_WINDOW: "时间窗口违规",
    }
    return labels.get(var_type, var_type.value)


def _get_severity_label(severity: VariationSeverity) -> str:
    """获取严重程度中文标签"""
    labels = {
        VariationSeverity.REASONABLE: "合理变异",
        VariationSeverity.EXECUTION_MISS: "执行遗漏",
        VariationSeverity.QUALITY_ISSUE: "疑似质控问题",
    }
    return labels.get(severity, severity.value)


def export_patient_variations(report: VariationReport, output_file: str | Path) -> None:
    """导出单患者变异详情到 CSV

    Args:
        report: 变异报告
        output_file: 输出文件路径
    """
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [f[0] for f in PATIENT_VARIATION_FIELDS]

    with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        # 写入表头注释行（字段说明）
        header_comment = f"# 患者ID: {report.patient_id}, 路径: {report.path_name}"
        f.write(header_comment + "\n")

        # 重新写入表头（因为上面写入的是注释）
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        # 写入变异记录
        for variation in report.variations:
            row = report_to_patient_csv_row(report, variation)
            writer.writerow(row)


def export_batch_summary(reports: list[VariationReport], output_file: str | Path) -> None:
    """导出批量患者变异汇总到 CSV

    Args:
        reports: 变异报告列表
        output_file: 输出文件路径
    """
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [f[0] for f in BATCH_SUMMARY_FIELDS]

    with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        # 写入汇总统计
        for report in reports:
            row = report_to_summary_row(report)
            writer.writerow(row)


def export_batch_variations(reports: list[VariationReport], output_file: str | Path) -> None:
    """导出批量患者所有变异详情到 CSV

    Args:
        reports: 变异报告列表
        output_file: 输出文件路径
    """
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [f[0] for f in PATIENT_VARIATION_FIELDS]

    with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        # 写入所有患者的变异记录
        for report in reports:
            for variation in report.variations:
                row = report_to_patient_csv_row(report, variation)
                writer.writerow(row)


def get_field_labels() -> dict[str, str]:
    """获取字段标签映射（用于生成表头）"""
    labels = {}
    for field_key, field_label in PATIENT_VARIATION_FIELDS:
        labels[field_key] = field_label
    for field_key, field_label in BATCH_SUMMARY_FIELDS:
        if field_key not in labels:
            labels[field_key] = field_label
    return labels
