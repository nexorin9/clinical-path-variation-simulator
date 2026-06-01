"""CLI 报告渲染器测试"""

import pytest
import sys
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from cli_reporter import (
    set_verbose,
    set_quiet,
    is_quiet,
    is_verbose,
    _severity_color,
    _severity_label,
    _variation_type_label,
    render_patient_summary,
    render_variation_table,
    render_overall_stats,
    render_batch_progress,
    print_report,
    create_progress_bar,
)
from report_model import (
    VariationReport,
    Variation,
    VariationType,
    VariationSeverity,
)


def create_sample_report(
    patient_id: str = "P001",
    path_name: str = "急性心肌梗死临床路径",
    missing: int = 0,
    delayed: int = 1,
    extra: int = 0,
) -> VariationReport:
    """创建示例报告"""
    report = VariationReport(
        patient_id=patient_id,
        path_id="AMI_CP_001",
        path_name=path_name,
        total_required_operations=5,
        completed_operations=4,
        missing_operations=missing,
        delayed_operations=delayed,
        extra_operations=extra,
    )

    if delayed > 0:
        report.add_variation(
            Variation(
                variation_type=VariationType.DELAYED,
                operation_code="CAG",
                operation_name="冠脉造影",
                severity=VariationSeverity.REASONABLE,
                expected_day=1,
                actual_day=3,
                delay_days=2,
                phase_name="治疗阶段",
            )
        )

    return report


class TestVerboseQuietMode:
    """verbose/quiet 模式测试"""

    def test_set_verbose(self):
        """测试设置 verbose 模式"""
        set_verbose(True)
        assert is_verbose() is True

        set_verbose(False)
        assert is_verbose() is False

    def test_set_quiet(self):
        """测试设置 quiet 模式"""
        set_quiet(True)
        assert is_quiet() is True
        assert is_verbose() is False  # quiet 模式下 verbose 也为 False

        set_quiet(False)
        assert is_quiet() is False

    def test_quiet_mode_returns_none(self):
        """测试 quiet 模式下渲染函数返回 None"""
        set_quiet(True)

        report = create_sample_report()
        assert render_patient_summary(report) is None
        assert render_variation_table([report]) is None
        assert render_overall_stats([report]) is None
        assert render_batch_progress(1, 10) is None

        set_quiet(False)


class TestSeverityAndTypeLabels:
    """严重程度和类型标签测试"""

    def test_severity_color(self):
        """测试严重程度颜色映射"""
        assert _severity_color(VariationSeverity.REASONABLE) == "green"
        assert _severity_color(VariationSeverity.EXECUTION_MISS) == "yellow"
        assert _severity_color(VariationSeverity.QUALITY_ISSUE) == "red"

    def test_severity_label(self):
        """测试严重程度标签"""
        assert _severity_label(VariationSeverity.REASONABLE) == "合理变异"
        assert _severity_label(VariationSeverity.EXECUTION_MISS) == "执行遗漏"
        assert _severity_label(VariationSeverity.QUALITY_ISSUE) == "疑似质控问题"

    def test_variation_type_label(self):
        """测试变异类型标签"""
        assert _variation_type_label(VariationType.MISSING) == "缺失"
        assert _variation_type_label(VariationType.DELAYED) == "延迟"
        assert _variation_type_label(VariationType.EXTRA) == "额外"
        assert _variation_type_label(VariationType.REORDERED) == "顺序错误"
        assert _variation_type_label(VariationType.TIME_WINDOW) == "时间窗口"


class TestRenderPatientSummary:
    """单患者变异摘要渲染测试"""

    def test_render_summary_with_variations(self):
        """测试有变异时的摘要渲染"""
        set_quiet(False)
        set_verbose(True)

        report = create_sample_report(delayed=1)
        result = render_patient_summary(report)

        assert result is not None
        assert "P001" in result
        assert "4/5" in result  # 完成率

    def test_render_summary_without_variations(self):
        """测试无变异时的摘要渲染"""
        set_quiet(False)
        set_verbose(True)

        report = create_sample_report(missing=0, delayed=0, extra=0)
        result = render_patient_summary(report)

        assert result is not None
        assert "P001" in result
        assert "合理变异" not in result  # 无变异时不显示分类统计
        assert "执行遗漏" not in result
        assert "疑似质控问题" not in result


class TestRenderVariationTable:
    """变异列表表格渲染测试"""

    def test_render_table_with_reports(self):
        """测试渲染变异表格"""
        set_quiet(False)
        set_verbose(True)

        report = create_sample_report(delayed=1)
        result = render_variation_table([report])

        assert result is not None
        assert "P001" in result
        assert "CAG" in result
        assert "冠脉" in result  # 允许表格截断

    def test_render_table_empty_reports(self):
        """测试空报告列表"""
        set_quiet(False)
        set_verbose(True)

        result = render_variation_table([])
        assert result is not None


class TestRenderOverallStats:
    """整体统计摘要渲染测试"""

    def test_render_stats_single_report(self):
        """测试单报告统计渲染"""
        set_quiet(False)
        set_verbose(True)

        report = create_sample_report(delayed=1)
        result = render_overall_stats([report])

        assert result is not None
        assert "1" in result  # 患者总数
        assert "变异总数" in result

    def test_render_stats_multiple_reports(self):
        """测试多报告统计渲染"""
        set_quiet(False)
        set_verbose(True)

        report1 = create_sample_report(patient_id="P001", delayed=1)
        report2 = create_sample_report(patient_id="P002", missing=1)
        result = render_overall_stats([report1, report2])

        assert result is not None
        assert "2" in result  # 患者总数
        assert "缺失" in result
        assert "延迟" in result


class TestRenderBatchProgress:
    """批量处理进度渲染测试"""

    def test_render_progress_normal(self):
        """测试正常进度渲染"""
        set_quiet(False)
        result = render_batch_progress(5, 10, "处理中")
        assert result is not None
        assert "5/10" in result
        assert "50.0%" in result

    def test_render_progress_zero_total(self):
        """测试总数为0时的处理"""
        set_quiet(False)
        result = render_batch_progress(0, 0, "处理中")
        assert result is not None

    def test_render_progress_full(self):
        """测试100%进度渲染"""
        set_quiet(False)
        result = render_batch_progress(10, 10, "完成")
        assert result is not None
        assert "100.0%" in result


class TestCreateProgressBar:
    """Rich 进度条创建测试"""

    def test_create_progress_bar(self):
        """测试进度条创建"""
        progress = create_progress_bar()
        assert progress is not None
        assert hasattr(progress, "add_task")


class TestPrintReport:
    """完整报告打印测试"""

    def test_print_report_empty(self, capsys):
        """测试空报告打印"""
        set_quiet(False)
        set_verbose(True)

        print_report([])
        captured = capsys.readouterr()
        # 空报告时会打印提示信息
        assert "没有可显示的报告数据" in captured.out or captured.out == ""

    def test_print_report_with_data(self, capsys):
        """测试有数据时的报告打印"""
        set_quiet(False)
        set_verbose(True)

        report = create_sample_report(delayed=1)
        print_report([report])
        # 不应抛出异常

    def test_print_report_summary_only(self, capsys):
        """测试仅显示汇总模式"""
        set_quiet(False)
        set_verbose(True)

        report = create_sample_report(delayed=1)
        print_report([report], verbose=True, summary_only=True)
        # 不应抛出异常


if __name__ == "__main__":
    pytest.main([__file__, "-v"])