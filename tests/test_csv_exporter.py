"""CSV 导出模块单元测试"""

import csv
import tempfile
import os
from pathlib import Path

import pytest
import sys

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from report_model import (
    VariationReport,
    Variation,
    VariationType,
    VariationSeverity,
)
from csv_exporter import (
    export_patient_variations,
    export_batch_summary,
    export_batch_variations,
    variation_to_row,
    report_to_patient_csv_row,
    report_to_summary_row,
    _get_variation_type_label,
    _get_severity_label,
    get_field_labels,
    PATIENT_VARIATION_FIELDS,
    BATCH_SUMMARY_FIELDS,
)


class TestVariationTypeLabel:
    """测试变异类型标签转换"""

    def test_missing_label(self):
        assert _get_variation_type_label(VariationType.MISSING) == "缺失操作"

    def test_delayed_label(self):
        assert _get_variation_type_label(VariationType.DELAYED) == "延迟执行"

    def test_extra_label(self):
        assert _get_variation_type_label(VariationType.EXTRA) == "额外操作"

    def test_reordered_label(self):
        assert _get_variation_type_label(VariationType.REORDERED) == "顺序错误"

    def test_time_window_label(self):
        assert _get_variation_type_label(VariationType.TIME_WINDOW) == "时间窗口违规"


class TestSeverityLabel:
    """测试严重程度标签转换"""

    def test_reasonable_label(self):
        assert _get_severity_label(VariationSeverity.REASONABLE) == "合理变异"

    def test_execution_miss_label(self):
        assert _get_severity_label(VariationSeverity.EXECUTION_MISS) == "执行遗漏"

    def test_quality_issue_label(self):
        assert _get_severity_label(VariationSeverity.QUALITY_ISSUE) == "疑似质控问题"


class TestVariationToRow:
    """测试变异转CSV行"""

    def test_variation_to_row_basic(self):
        variation = Variation(
            variation_type=VariationType.MISSING,
            operation_code="OP001",
            operation_name="血常规检查",
            severity=VariationSeverity.EXECUTION_MISS,
            expected_day=1,
            actual_day=None,
            phase_name="入院检查",
            department="检验科",
            description="缺失必需操作",
        )
        row = variation_to_row(variation, "P001", "急性心肌梗死")

        assert row["patient_id"] == "P001"
        assert row["path_name"] == "急性心肌梗死"
        assert row["variation_type"] == "缺失操作"
        assert row["operation_code"] == "OP001"
        assert row["operation_name"] == "血常规检查"
        assert row["severity"] == "执行遗漏"
        assert row["expected_day"] == 1
        assert row["actual_day"] == ""
        assert row["phase_name"] == "入院检查"
        assert row["department"] == "检验科"

    def test_variation_to_row_with_delay(self):
        variation = Variation(
            variation_type=VariationType.DELAYED,
            operation_code="OP002",
            operation_name="心电图检查",
            severity=VariationSeverity.REASONABLE,
            expected_day=1,
            actual_day=3,
            delay_days=2,
            phase_name="入院检查",
            description="执行时间延迟",
        )
        row = variation_to_row(variation)

        assert row["variation_type"] == "延迟执行"
        assert row["delay_days"] == 2
        assert row["expected_day"] == 1
        assert row["actual_day"] == 3


class TestReportToSummaryRow:
    """测试报告转汇总行"""

    def test_report_to_summary_row_basic(self):
        report = VariationReport(
            patient_id="P001",
            path_id="AMI_CP",
            path_name="急性心肌梗死",
            variations=[],
            total_required_operations=10,
            completed_operations=8,
            missing_operations=1,
            delayed_operations=1,
            extra_operations=0,
            reasonable_variations=1,
            execution_misses=1,
            quality_issues=0,
        )
        row = report_to_summary_row(report)

        assert row["patient_id"] == "P001"
        assert row["path_name"] == "急性心肌梗死"
        assert row["total_variations"] == 0
        assert row["missing_operations"] == 1
        assert row["delayed_operations"] == 1
        assert row["completion_rate"] == "8/10"

    def test_report_with_variations(self):
        variation = Variation(
            variation_type=VariationType.MISSING,
            operation_code="OP001",
            operation_name="血常规",
            severity=VariationSeverity.EXECUTION_MISS,
        )
        report = VariationReport(
            patient_id="P001",
            path_id="AMI_CP",
            path_name="急性心肌梗死",
            variations=[variation],
            total_required_operations=5,
            completed_operations=4,
        )
        report.missing_operations = 1

        row = report_to_summary_row(report)

        assert row["total_variations"] == 1
        assert row["missing_operations"] == 1
        assert row["completion_rate"] == "4/5"


class TestExportPatientVariations:
    """测试单患者变异导出"""

    def test_export_creates_file(self, tmp_path):
        report = VariationReport(
            patient_id="P001",
            path_id="AMI_CP",
            path_name="急性心肌梗死",
            total_required_operations=10,
            completed_operations=8,
        )
        report.add_variation(Variation(
            variation_type=VariationType.MISSING,
            operation_code="OP001",
            operation_name="血常规",
            severity=VariationSeverity.EXECUTION_MISS,
            expected_day=1,
            actual_day=None,
        ))

        output_file = tmp_path / "patient_variations.csv"
        export_patient_variations(report, output_file)

        assert output_file.exists()

    def test_export_csv_content(self, tmp_path):
        report = VariationReport(
            patient_id="P001",
            path_id="AMI_CP",
            path_name="急性心肌梗死",
            total_required_operations=10,
            completed_operations=8,
        )
        report.add_variation(Variation(
            variation_type=VariationType.MISSING,
            operation_code="OP001",
            operation_name="血常规检查",
            severity=VariationSeverity.EXECUTION_MISS,
            expected_day=1,
            actual_day=None,
            phase_name="入院检查",
            department="检验科",
            description="缺失必需操作",
        ))

        output_file = tmp_path / "patient_variations.csv"
        export_patient_variations(report, output_file)

        with open(output_file, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        # CSV 可能包含注释行，需要找到实际数据行
        data_rows = [r for r in rows if r.get("patient_id") == "P001"]
        assert len(data_rows) >= 1

        row = data_rows[0]
        assert row["patient_id"] == "P001"
        assert row["operation_code"] == "OP001"
        assert row["operation_name"] == "血常规检查"
        assert row["variation_type"] == "缺失操作"
        assert row["severity"] == "执行遗漏"

    def test_export_creates_parent_dir(self, tmp_path):
        report = VariationReport(
            patient_id="P001",
            path_id="AMI_CP",
            path_name="急性心肌梗死",
        )

        output_file = tmp_path / "subdir" / "patient_variations.csv"
        export_patient_variations(report, output_file)

        assert output_file.exists()
        assert output_file.parent.exists()


class TestExportBatchSummary:
    """测试批量患者汇总导出"""

    def test_export_batch_summary(self, tmp_path):
        reports = [
            VariationReport(
                patient_id="P001",
                path_id="AMI_CP",
                path_name="急性心肌梗死",
                total_required_operations=10,
                completed_operations=8,
                missing_operations=1,
                delayed_operations=1,
            ),
            VariationReport(
                patient_id="P002",
                path_id="AMI_CP",
                path_name="急性心肌梗死",
                total_required_operations=10,
                completed_operations=9,
                missing_operations=0,
                delayed_operations=1,
            ),
        ]

        output_file = tmp_path / "batch_summary.csv"
        export_batch_summary(reports, output_file)

        assert output_file.exists()

        with open(output_file, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == 2
        assert rows[0]["patient_id"] == "P001"
        assert rows[1]["patient_id"] == "P002"


class TestExportBatchVariations:
    """测试批量患者变异详情导出"""

    def test_export_batch_variations(self, tmp_path):
        reports = [
            VariationReport(
                patient_id="P001",
                path_id="AMI_CP",
                path_name="急性心肌梗死",
            ),
            VariationReport(
                patient_id="P002",
                path_id="AMI_CP",
                path_name="急性心肌梗死",
            ),
        ]

        # 添加变异
        v1 = Variation(
            variation_type=VariationType.MISSING,
            operation_code="OP001",
            operation_name="血常规",
            severity=VariationSeverity.EXECUTION_MISS,
        )
        v2 = Variation(
            variation_type=VariationType.DELAYED,
            operation_code="OP002",
            operation_name="心电图",
            severity=VariationSeverity.REASONABLE,
        )
        reports[0].add_variation(v1)
        reports[1].add_variation(v2)

        output_file = tmp_path / "batch_variations.csv"
        export_batch_variations(reports, output_file)

        assert output_file.exists()

        with open(output_file, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        # 过滤实际数据行
        data_rows = [r for r in rows if r.get("patient_id") in ("P001", "P002")]
        assert len(data_rows) == 2


class TestFieldLabels:
    """测试字段标签"""

    def test_get_field_labels(self):
        labels = get_field_labels()
        assert "patient_id" in labels
        assert "variation_type" in labels
        assert "severity" in labels
        assert "operation_code" in labels
        assert labels["patient_id"] == "患者ID"
        assert labels["variation_type"] == "变异类型"

    def test_patient_variation_fields_count(self):
        assert len(PATIENT_VARIATION_FIELDS) >= 10

    def test_batch_summary_fields_count(self):
        assert len(BATCH_SUMMARY_FIELDS) >= 8


class TestEdgeCases:
    """边界情况测试"""

    def test_empty_report(self, tmp_path):
        report = VariationReport(
            patient_id="P001",
            path_id="AMI_CP",
            path_name="急性心肌梗死",
        )

        output_file = tmp_path / "empty_variations.csv"
        export_patient_variations(report, output_file)

        assert output_file.exists()

        with open(output_file, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        data_rows = [r for r in rows if r.get("patient_id") == "P001"]
        assert len(data_rows) == 0

    def test_empty_batch(self, tmp_path):
        reports = []

        output_file = tmp_path / "empty_batch.csv"
        export_batch_summary(reports, output_file)

        assert output_file.exists()

        with open(output_file, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == 0

    def test_variation_with_none_values(self, tmp_path):
        variation = Variation(
            variation_type=VariationType.MISSING,
            operation_code="OP001",
            operation_name="血常规",
            severity=VariationSeverity.EXECUTION_MISS,
            expected_day=None,
            actual_day=None,
            delay_days=None,
        )
        report = VariationReport(
            patient_id="P001",
            path_id="AMI_CP",
            path_name="急性心肌梗死",
        )
        report.add_variation(variation)

        output_file = tmp_path / "none_values.csv"
        export_patient_variations(report, output_file)

        assert output_file.exists()
