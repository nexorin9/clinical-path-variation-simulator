"""变异趋势分析模块单元测试"""

import json
import tempfile
from pathlib import Path

import pytest

from report_model import (
    VariationReport, Variation, VariationType, VariationSeverity
)
from trend_analyzer import (
    TrendAnalyzer,
    analyze_trends,
    export_trends_to_json,
    export_trends_to_csv,
)


@pytest.fixture
def sample_reports():
    """示例变异报告数据"""
    variation1 = Variation(
        variation_type=VariationType.MISSING,
        operation_code="CAG",
        operation_name="冠脉造影",
        severity=VariationSeverity.EXECUTION_MISS,
        expected_day=1,
        actual_day=None,
        phase_name="诊断阶段",
        department="心内科",
    )
    variation2 = Variation(
        variation_type=VariationType.DELAYED,
        operation_code="PCI",
        operation_name="经皮冠状动脉介入治疗",
        severity=VariationSeverity.REASONABLE,
        expected_day=3,
        actual_day=5,
        delay_days=2,
        phase_name="治疗阶段",
        department="心内科",
    )
    variation3 = Variation(
        variation_type=VariationType.EXTRA,
        operation_code="LAB1",
        operation_name="额外实验室检查",
        severity=VariationSeverity.QUALITY_ISSUE,
        phase_name="诊断阶段",
        department="检验科",
    )
    variation4 = Variation(
        variation_type=VariationType.DELAYED,
        operation_code="CAG",
        operation_name="冠脉造影",
        severity=VariationSeverity.REASONABLE,
        expected_day=1,
        actual_day=2,
        delay_days=1,
        phase_name="诊断阶段",
        department="心内科",
    )

    reports = [
        VariationReport(
            patient_id="P001",
            path_id="AMI-CP-001",
            path_name="急性心肌梗死临床路径",
            variations=[variation1, variation2],
            missing_operations=1,
            delayed_operations=1,
            extra_operations=0,
            reasonable_variations=1,
            execution_misses=1,
            quality_issues=0,
        ),
        VariationReport(
            patient_id="P002",
            path_id="AMI-CP-001",
            path_name="急性心肌梗死临床路径",
            variations=[variation3, variation4],
            missing_operations=0,
            delayed_operations=1,
            extra_operations=1,
            reasonable_variations=1,
            execution_misses=0,
            quality_issues=1,
        ),
    ]
    return reports


class TestTrendAnalyzer:
    """测试 TrendAnalyzer 类"""

    def test_init(self, sample_reports):
        """测试初始化"""
        analyzer = TrendAnalyzer(sample_reports)
        assert len(analyzer.reports) == 2

    def test_get_variation_frequency(self, sample_reports):
        """测试变异频率统计"""
        analyzer = TrendAnalyzer(sample_reports)
        freq = analyzer.get_variation_frequency()

        assert freq["CAG"] == 2
        assert freq["PCI"] == 1
        assert freq["LAB1"] == 1

    def test_get_variation_type_distribution(self, sample_reports):
        """测试变异类型分布"""
        analyzer = TrendAnalyzer(sample_reports)
        dist = analyzer.get_variation_type_distribution()

        assert dist["missing"] == 1
        assert dist["delayed"] == 2
        assert dist["extra"] == 1

    def test_get_severity_distribution(self, sample_reports):
        """测试严重程度分布"""
        analyzer = TrendAnalyzer(sample_reports)
        dist = analyzer.get_severity_distribution()

        assert dist["execution_miss"] == 1
        assert dist["reasonable"] == 2
        assert dist["quality_issue"] == 1

    def test_get_department_distribution(self, sample_reports):
        """测试科室分布"""
        analyzer = TrendAnalyzer(sample_reports)
        dist = analyzer.get_department_distribution()

        assert dist["心内科"] == 3  # CAG x2 + PCI x1
        assert dist["检验科"] == 1  # LAB1 x1

    def test_get_operation_name_frequency(self, sample_reports):
        """测试操作名称频率"""
        analyzer = TrendAnalyzer(sample_reports)
        freq = analyzer.get_operation_name_frequency()

        assert freq["冠脉造影"] == 2
        assert freq["经皮冠状动脉介入治疗"] == 1
        assert freq["额外实验室检查"] == 1

    def test_get_phase_distribution(self, sample_reports):
        """测试阶段分布"""
        analyzer = TrendAnalyzer(sample_reports)
        dist = analyzer.get_phase_distribution()

        assert dist["诊断阶段"] == 3  # CAG x2 + LAB1 x1
        assert dist["治疗阶段"] == 1  # PCI x1

    def test_get_delay_days_stats(self, sample_reports):
        """测试延迟天数统计"""
        analyzer = TrendAnalyzer(sample_reports)
        stats = analyzer.get_delay_days_stats()

        assert stats["count"] == 2  # 两个延迟变异
        assert stats["min"] == 1
        assert stats["max"] == 2
        assert stats["avg"] == 1.5
        assert stats["total"] == 3

    def test_get_delay_days_stats_no_delays(self):
        """测试无延迟时的统计"""
        reports = [
            VariationReport(
                patient_id="P003",
                path_id="TEST",
                path_name="测试路径",
                variations=[],
            ),
        ]
        analyzer = TrendAnalyzer(reports)
        stats = analyzer.get_delay_days_stats()

        assert stats["count"] == 0
        assert stats["min"] == 0
        assert stats["max"] == 0
        assert stats["avg"] == 0.0

    def test_get_reasonable_vs_unreasonable(self, sample_reports):
        """测试合理与不合理变异统计"""
        analyzer = TrendAnalyzer(sample_reports)
        result = analyzer.get_reasonable_vs_unreasonable()

        assert result["reasonable"] == 2
        assert result["unreasonable"] == 2  # execution_miss(1) + quality_issue(1)
        assert result["total"] == 4
        assert result["reasonable_rate"] == 0.5

    def test_get_top_variations(self, sample_reports):
        """测试 Top N 高发变异"""
        analyzer = TrendAnalyzer(sample_reports)
        top = analyzer.get_top_variations(n=3)

        assert len(top) <= 3
        # CAG 出现最多应该在第一位
        assert top[0]["code"] == "CAG"
        assert top[0]["count"] == 2

    def test_generate_summary(self, sample_reports):
        """测试生成汇总报告"""
        analyzer = TrendAnalyzer(sample_reports)
        summary = analyzer.generate_summary()

        assert summary["total_patients"] == 2
        assert summary["total_variations"] == 4
        assert "variation_frequency" in summary
        assert "variation_type_distribution" in summary
        assert "severity_distribution" in summary
        assert "department_distribution" in summary
        assert "top_variations" in summary
        assert "generated_at" in summary


class TestAnalyzeTrends:
    """测试快捷函数"""

    def test_analyze_trends(self, sample_reports):
        """测试 analyze_trends 函数"""
        result = analyze_trends(sample_reports)

        assert result["total_patients"] == 2
        assert result["total_variations"] == 4


class TestExportTrends:
    """测试导出功能"""

    def test_export_trends_to_json(self, sample_reports, tmp_path):
        """测试导出 JSON"""
        output_file = tmp_path / "trends.json"
        export_trends_to_json(sample_reports, output_file)

        assert output_file.exists()

        with open(output_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert data["total_patients"] == 2
        assert data["total_variations"] == 4

    def test_export_trends_to_csv(self, sample_reports, tmp_path):
        """测试导出 CSV"""
        export_trends_to_csv(sample_reports, tmp_path)

        # 检查生成的文件
        assert (tmp_path / "trend_operation_frequency.csv").exists()
        assert (tmp_path / "trend_variation_type.csv").exists()
        assert (tmp_path / "trend_department.csv").exists()
        assert (tmp_path / "trend_severity.csv").exists()

        # 验证操作频率 CSV 内容
        freq_file = tmp_path / "trend_operation_frequency.csv"
        with open(freq_file, "r", encoding="utf-8-sig") as f:
            content = f.read()
        assert "CAG" in content
        assert "冠脉造影" in content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])