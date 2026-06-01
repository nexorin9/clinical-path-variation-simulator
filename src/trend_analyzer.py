"""变异趋势分析模块

对批量患者轨迹进行变异趋势分析，
输出「高发变异操作」「变异集中科室」等统计。
"""

from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from report_model import VariationReport, VariationType, VariationSeverity


class TrendAnalyzer:
    """变异趋势分析器"""

    def __init__(self, reports: list[VariationReport]):
        """初始化分析器

        Args:
            reports: 变异报告列表
        """
        self.reports = reports

    def get_variation_frequency(self) -> dict[str, int]:
        """获取变异操作频率统计

        Returns:
            操作编码 -> 出现次数 映射
        """
        frequency = defaultdict(int)
        for report in self.reports:
            for variation in report.variations:
                frequency[variation.operation_code] += 1
        return dict(sorted(frequency.items(), key=lambda x: x[1], reverse=True))

    def get_variation_type_distribution(self) -> dict[str, int]:
        """获取变异类型分布

        Returns:
            变异类型 -> 数量 映射
        """
        distribution = defaultdict(int)
        for report in self.reports:
            for variation in report.variations:
                distribution[variation.variation_type.value] += 1
        return dict(distribution)

    def get_severity_distribution(self) -> dict[str, int]:
        """获取严重程度分布

        Returns:
            严重程度 -> 数量 映射
        """
        distribution = defaultdict(int)
        for report in self.reports:
            for variation in report.variations:
                distribution[variation.severity.value] += 1
        return dict(distribution)

    def get_department_distribution(self) -> dict[str, int]:
        """获取变异集中科室分布

        Returns:
            科室 -> 变异数量 映射
        """
        distribution = defaultdict(int)
        for report in self.reports:
            for variation in report.variations:
                if variation.department:
                    distribution[variation.department] += 1
        return dict(sorted(distribution.items(), key=lambda x: x[1], reverse=True))

    def get_operation_name_frequency(self) -> dict[str, int]:
        """获取按操作名称的频率统计

        Returns:
            操作名称 -> 出现次数 映射
        """
        frequency = defaultdict(int)
        for report in self.reports:
            for variation in report.variations:
                frequency[variation.operation_name] += 1
        return dict(sorted(frequency.items(), key=lambda x: x[1], reverse=True))

    def get_phase_distribution(self) -> dict[str, int]:
        """获取各阶段变异分布

        Returns:
            阶段名称 -> 变异数量 映射
        """
        distribution = defaultdict(int)
        for report in self.reports:
            for variation in report.variations:
                if variation.phase_name:
                    distribution[variation.phase_name] += 1
        return dict(sorted(distribution.items(), key=lambda x: x[1], reverse=True))

    def get_delay_days_stats(self) -> dict[str, Any]:
        """获取延迟天数统计

        Returns:
            延迟天数统计字典
        """
        delay_days_list = []
        for report in self.reports:
            for variation in report.variations:
                if variation.delay_days is not None and variation.delay_days > 0:
                    delay_days_list.append(variation.delay_days)

        if not delay_days_list:
            return {
                "count": 0,
                "min": 0,
                "max": 0,
                "avg": 0.0,
                "total": 0,
            }

        return {
            "count": len(delay_days_list),
            "min": min(delay_days_list),
            "max": max(delay_days_list),
            "avg": sum(delay_days_list) / len(delay_days_list),
            "total": sum(delay_days_list),
        }

    def get_reasonable_vs_unreasonable(self) -> dict[str, int]:
        """获取合理变异与不合理变异统计

        Returns:
            分类统计字典
        """
        reasonable = 0
        unreasonable = 0
        for report in self.reports:
            reasonable += report.reasonable_variations
            unreasonable += report.execution_misses + report.quality_issues

        return {
            "reasonable": reasonable,
            "unreasonable": unreasonable,
            "total": reasonable + unreasonable,
            "reasonable_rate": reasonable / (reasonable + unreasonable) if (reasonable + unreasonable) > 0 else 0,
        }

    def get_top_variations(self, n: int = 10) -> list[dict[str, Any]]:
        """获取 Top N 高发变异操作

        Args:
            n: 返回数量

        Returns:
            高发变异列表
        """
        frequency = defaultdict(lambda: {"code": "", "name": "", "count": 0, "severity": defaultdict(int)})

        for report in self.reports:
            for variation in report.variations:
                key = variation.operation_code
                frequency[key]["code"] = variation.operation_code
                frequency[key]["name"] = variation.operation_name
                frequency[key]["count"] += 1
                frequency[key]["severity"][variation.severity.value] += 1

        sorted_freq = sorted(frequency.values(), key=lambda x: x["count"], reverse=True)
        return sorted_freq[:n]

    def generate_summary(self) -> dict[str, Any]:
        """生成趋势分析汇总报告

        Returns:
            汇总报告字典
        """
        total_variations = sum(len(r.variations) for r in self.reports)
        total_patients = len(self.reports)

        return {
            "generated_at": datetime.now().isoformat(),
            "total_patients": total_patients,
            "total_variations": total_variations,
            "variation_frequency": self.get_variation_frequency(),
            "operation_name_frequency": self.get_operation_name_frequency(),
            "variation_type_distribution": self.get_variation_type_distribution(),
            "severity_distribution": self.get_severity_distribution(),
            "department_distribution": self.get_department_distribution(),
            "phase_distribution": self.get_phase_distribution(),
            "delay_days_stats": self.get_delay_days_stats(),
            "reasonable_vs_unreasonable": self.get_reasonable_vs_unreasonable(),
            "top_variations": self.get_top_variations(10),
        }


def analyze_trends(reports: list[VariationReport]) -> dict[str, Any]:
    """分析变异趋势的快捷函数

    Args:
        reports: 变异报告列表

    Returns:
        趋势分析结果
    """
    analyzer = TrendAnalyzer(reports)
    return analyzer.generate_summary()


def export_trends_to_json(reports: list[VariationReport], output_file: str | Path) -> None:
    """导出趋势分析结果为 JSON

    Args:
        reports: 变异报告列表
        output_file: 输出文件路径
    """
    import json

    analyzer = TrendAnalyzer(reports)
    result = analyzer.generate_summary()

    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)


def export_trends_to_csv(reports: list[VariationReport], output_dir: str | Path) -> None:
    """导出趋势分析结果为 CSV

    Args:
        reports: 变异报告列表
        output_dir: 输出目录
    """
    import csv

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    analyzer = TrendAnalyzer(reports)

    # 1. 操作频率统计
    freq_file = output_path / "trend_operation_frequency.csv"
    with open(freq_file, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["操作编码", "操作名称", "变异次数"])
        for op_code, count in analyzer.get_variation_frequency().items():
            # 找到第一个报告中的对应操作名称
            op_name = op_code
            for report in reports:
                for var in report.variations:
                    if var.operation_code == op_code:
                        op_name = var.operation_name
                        break
                else:
                    continue
                break
            writer.writerow([op_code, op_name, count])

    # 2. 变异类型分布
    type_file = output_path / "trend_variation_type.csv"
    with open(type_file, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["变异类型", "数量"])
        for var_type, count in analyzer.get_variation_type_distribution().items():
            writer.writerow([var_type, count])

    # 3. 科室分布
    dept_file = output_path / "trend_department.csv"
    with open(dept_file, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["科室", "变异数量"])
        for dept, count in analyzer.get_department_distribution().items():
            writer.writerow([dept, count])

    # 4. 严重程度分布
    sev_file = output_path / "trend_severity.csv"
    with open(sev_file, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["严重程度", "数量"])
        for sev, count in analyzer.get_severity_distribution().items():
            writer.writerow([sev, count])


if __name__ == "__main__":
    # 简单测试
    print("Trend Analyzer module loaded successfully")