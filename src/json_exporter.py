"""JSON 导出模块

将变异报告导出为 JSON 格式，便于第三方系统对接。
支持单患者导出和批量患者汇总导出。
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Any

from report_model import VariationReport, Variation, VariationType, VariationSeverity


def variation_to_dict(variation: Variation) -> dict:
    """将单个变异转换为字典

    Args:
        variation: 变异记录

    Returns:
        变异字典
    """
    return {
        "variation_type": variation.variation_type.value,
        "operation_code": variation.operation_code,
        "operation_name": variation.operation_name,
        "severity": variation.severity.value,
        "expected_day": variation.expected_day,
        "actual_day": variation.actual_day,
        "delay_days": variation.delay_days,
        "phase_name": variation.phase_name,
        "department": variation.department,
        "description": variation.description,
        "notes": variation.notes,
    }


def report_to_dict(report: VariationReport) -> dict:
    """将报告转换为字典

    Args:
        report: 变异报告

    Returns:
        报告字典
    """
    return {
        "patient_id": report.patient_id,
        "path_id": report.path_id,
        "path_name": report.path_name,
        "variations": [variation_to_dict(v) for v in report.variations],
        "statistics": {
            "total_required_operations": report.total_required_operations,
            "completed_operations": report.completed_operations,
            "missing_operations": report.missing_operations,
            "delayed_operations": report.delayed_operations,
            "extra_operations": report.extra_operations,
            "reasonable_variations": report.reasonable_variations,
            "execution_misses": report.execution_misses,
            "quality_issues": report.quality_issues,
        },
        "metadata": report.metadata,
    }


def export_patient_variations_json(report: VariationReport, output_file: str | Path) -> None:
    """导出单患者变异详情到 JSON

    Args:
        report: 变异报告
        output_file: 输出文件路径
    """
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    data = report_to_dict(report)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def export_batch_summary_json(reports: list[VariationReport], output_file: str | Path) -> None:
    """导出批量患者变异汇总到 JSON

    Args:
        reports: 变异报告列表
        output_file: 输出文件路径
    """
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # 汇总统计
    total_patients = len(reports)
    total_variations = sum(len(r.variations) for r in reports)
    total_missing = sum(r.missing_operations for r in reports)
    total_delayed = sum(r.delayed_operations for r in reports)
    total_extra = sum(r.extra_operations for r in reports)
    total_reasonable = sum(r.reasonable_variations for r in reports)
    total_execution_miss = sum(r.execution_misses for r in reports)
    total_quality_issue = sum(r.quality_issues for r in reports)
    total_completed = sum(r.completed_operations for r in reports)
    total_required = sum(r.total_required_operations for r in reports)

    summary = {
        "generated_at": datetime.now().isoformat(),
        "total_patients": total_patients,
        "overall_statistics": {
            "total_variations": total_variations,
            "missing_operations": total_missing,
            "delayed_operations": total_delayed,
            "extra_operations": total_extra,
            "reasonable_variations": total_reasonable,
            "execution_misses": total_execution_miss,
            "quality_issues": total_quality_issue,
            "overall_completion_rate": (
                f"{total_completed}/{total_required}"
                if total_required > 0 else "N/A"
            ),
        },
        "patients": [report_to_dict(r) for r in reports],
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)


def export_batch_variations_json(reports: list[VariationReport], output_file: str | Path) -> None:
    """导出批量患者所有变异详情到 JSON

    Args:
        reports: 变异报告列表
        output_file: 输出文件路径
    """
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    all_variations = []
    for report in reports:
        for variation in report.variations:
            variation_dict = variation_to_dict(variation)
            variation_dict["patient_id"] = report.patient_id
            variation_dict["path_name"] = report.path_name
            all_variations.append(variation_dict)

    result = {
        "generated_at": datetime.now().isoformat(),
        "total_variations": len(all_variations),
        "total_patients": len(reports),
        "variations": all_variations,
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)


def load_variations_from_json(json_file: str | Path) -> list[dict]:
    """从 JSON 文件加载变异数据

    Args:
        json_file: JSON 文件路径

    Returns:
        变异列表
    """
    with open(json_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    if "variations" in data:
        return data["variations"]
    elif "variations" in data.get("patients", [{}])[0]:
        # 单个患者报告格式
        return data.get("variations", [])
    return []


if __name__ == "__main__":
    # 简单测试
    print("JSON Exporter module loaded successfully")