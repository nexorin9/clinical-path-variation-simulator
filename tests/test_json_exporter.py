"""JSON 导出模块单元测试"""

import json
import tempfile
import shutil
from pathlib import Path

import pytest

from report_model import (
    VariationReport, Variation, VariationType, VariationSeverity
)
from json_exporter import (
    export_patient_variations_json,
    export_batch_summary_json,
    export_batch_variations_json,
    variation_to_dict,
    report_to_dict,
    load_variations_from_json,
)


class TestVariationToDict:
    """测试变异转换为字典"""

    def test_basic_conversion(self):
        """测试基本转换"""
        variation = Variation(
            variation_type=VariationType.MISSING,
            operation_code="C01",
            operation_name="冠脉造影",
            severity=VariationSeverity.EXECUTION_MISS,
            expected_day=2,
            actual_day=None,
            delay_days=None,
            phase_name="Phase 2",
            description="缺失冠脉造影检查",
            department="心内科",
            notes="",
        )

        result = variation_to_dict(variation)

        assert result["variation_type"] == "missing"
        assert result["operation_code"] == "C01"
        assert result["operation_name"] == "冠脉造影"
        assert result["severity"] == "execution_miss"
        assert result["expected_day"] == 2
        assert result["actual_day"] is None
        assert result["phase_name"] == "Phase 2"

    def test_all_variation_types(self):
        """测试所有变异类型"""
        for var_type in VariationType:
            variation = Variation(
                variation_type=var_type,
                operation_code="T01",
                operation_name="测试操作",
                severity=VariationSeverity.REASONABLE,
            )
            result = variation_to_dict(variation)
            assert result["variation_type"] == var_type.value


class TestReportToDict:
    """测试报告转换为字典"""

    def test_basic_conversion(self):
        """测试基本转换"""
        variation = Variation(
            variation_type=VariationType.DELAYED,
            operation_code="P01",
            operation_name="PCI手术",
            severity=VariationSeverity.REASONABLE,
            expected_day=3,
            actual_day=5,
            delay_days=2,
            phase_name="Phase 3",
        )

        report = VariationReport(
            patient_id="P001",
            path_id="AMI-CP-001",
            path_name="急性心肌梗死临床路径",
            variations=[variation],
            total_required_operations=10,
            completed_operations=8,
            missing_operations=0,
            delayed_operations=1,
            extra_operations=0,
            reasonable_variations=1,
            execution_misses=0,
            quality_issues=0,
        )

        result = report_to_dict(report)

        assert result["patient_id"] == "P001"
        assert result["path_id"] == "AMI-CP-001"
        assert result["path_name"] == "急性心肌梗死临床路径"
        assert len(result["variations"]) == 1
        assert result["statistics"]["total_required_operations"] == 10
        assert result["statistics"]["completed_operations"] == 8
        assert result["statistics"]["delayed_operations"] == 1

    def test_empty_report(self):
        """测试空报告"""
        report = VariationReport(
            patient_id="P002",
            path_id="AMI-CP-001",
            path_name="急性心肌梗死临床路径",
        )

        result = report_to_dict(report)

        assert result["patient_id"] == "P002"
        assert len(result["variations"]) == 0
        assert result["statistics"]["total_required_operations"] == 0


class TestExportPatientVariationsJson:
    """测试单患者 JSON 导出"""

    def test_export_single_patient(self, tmp_path):
        """测试单患者导出"""
        variation = Variation(
            variation_type=VariationType.EXTRA,
            operation_code="E01",
            operation_name="额外检查",
            severity=VariationSeverity.QUALITY_ISSUE,
            phase_name="Phase 1",
        )

        report = VariationReport(
            patient_id="P003",
            path_id="TEST-CP",
            path_name="测试路径",
            variations=[variation],
        )

        output_file = tmp_path / "patient_P003.json"
        export_patient_variations_json(report, output_file)

        assert output_file.exists()

        with open(output_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert data["patient_id"] == "P003"
        assert len(data["variations"]) == 1
        assert data["variations"][0]["operation_code"] == "E01"

    def test_export_creates_parent_dir(self, tmp_path):
        """测试自动创建父目录"""
        variation = Variation(
            variation_type=VariationType.MISSING,
            operation_code="M01",
            operation_name="缺失操作",
            severity=VariationSeverity.EXECUTION_MISS,
        )

        report = VariationReport(
            patient_id="P004",
            path_id="TEST-CP",
            path_name="测试路径",
            variations=[variation],
        )

        output_file = tmp_path / "subdir" / "nested" / "patient.json"
        export_patient_variations_json(report, output_file)

        assert output_file.exists()


class TestExportBatchSummaryJson:
    """测试批量汇总 JSON 导出"""

    def test_batch_summary_export(self, tmp_path):
        """测试批量汇总导出"""
        reports = [
            VariationReport(
                patient_id="P101",
                path_id="CP-001",
                path_name="路径1",
                variations=[],
                total_required_operations=10,
                completed_operations=9,
                missing_operations=0,
                delayed_operations=1,
                extra_operations=0,
                reasonable_variations=0,
                execution_misses=1,
                quality_issues=0,
            ),
            VariationReport(
                patient_id="P102",
                path_id="CP-001",
                path_name="路径1",
                variations=[],
                total_required_operations=10,
                completed_operations=10,
                missing_operations=0,
                delayed_operations=0,
                extra_operations=0,
                reasonable_variations=0,
                execution_misses=0,
                quality_issues=0,
            ),
        ]

        output_file = tmp_path / "batch_summary.json"
        export_batch_summary_json(reports, output_file)

        assert output_file.exists()

        with open(output_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert data["total_patients"] == 2
        assert "generated_at" in data
        assert data["overall_statistics"]["total_variations"] == 0
        assert data["overall_statistics"]["missing_operations"] == 0
        assert data["overall_statistics"]["delayed_operations"] == 1

    def test_batch_summary_with_variations(self, tmp_path):
        """测试带变异的批量汇总"""
        variation1 = Variation(
            variation_type=VariationType.MISSING,
            operation_code="M01",
            operation_name="缺失1",
            severity=VariationSeverity.EXECUTION_MISS,
        )
        variation2 = Variation(
            variation_type=VariationType.DELAYED,
            operation_code="D01",
            operation_name="延迟1",
            severity=VariationSeverity.REASONABLE,
            delay_days=2,
        )

        reports = [
            VariationReport(
                patient_id="P201",
                path_id="CP-002",
                path_name="路径2",
                variations=[variation1],
                missing_operations=1,
                execution_misses=1,
            ),
            VariationReport(
                patient_id="P202",
                path_id="CP-002",
                path_name="路径2",
                variations=[variation2],
                delayed_operations=1,
                reasonable_variations=1,
            ),
        ]

        output_file = tmp_path / "batch_with_vars.json"
        export_batch_summary_json(reports, output_file)

        with open(output_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert data["overall_statistics"]["missing_operations"] == 1
        assert data["overall_statistics"]["delayed_operations"] == 1
        assert data["overall_statistics"]["reasonable_variations"] == 1


class TestExportBatchVariationsJson:
    """测试批量变异详情 JSON 导出"""

    def test_batch_variations_export(self, tmp_path):
        """测试批量变异导出"""
        variation1 = Variation(
            variation_type=VariationType.MISSING,
            operation_code="M01",
            operation_name="缺失操作",
            severity=VariationSeverity.EXECUTION_MISS,
            phase_name="Phase 1",
        )
        variation2 = Variation(
            variation_type=VariationType.DELAYED,
            operation_code="D01",
            operation_name="延迟操作",
            severity=VariationSeverity.REASONABLE,
            phase_name="Phase 2",
        )

        reports = [
            VariationReport(
                patient_id="P301",
                path_id="CP-003",
                path_name="路径3",
                variations=[variation1],
            ),
            VariationReport(
                patient_id="P302",
                path_id="CP-003",
                path_name="路径3",
                variations=[variation2],
            ),
        ]

        output_file = tmp_path / "batch_variations.json"
        export_batch_variations_json(reports, output_file)

        assert output_file.exists()

        with open(output_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert data["total_variations"] == 2
        assert data["total_patients"] == 2
        assert len(data["variations"]) == 2

        # 验证每个变异都带有患者信息
        patient_ids = {v["patient_id"] for v in data["variations"]}
        assert patient_ids == {"P301", "P302"}


class TestLoadVariationsFromJson:
    """测试从 JSON 加载变异数据"""

    def test_load_from_variations_list(self, tmp_path):
        """测试从 variations 列表加载"""
        data = {
            "variations": [
                {"variation_type": "missing", "operation_code": "C01"},
                {"variation_type": "delayed", "operation_code": "C02"},
            ]
        }

        json_file = tmp_path / "variations.json"
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(data, f)

        result = load_variations_from_json(json_file)

        assert len(result) == 2
        assert result[0]["operation_code"] == "C01"

    def test_load_empty_file(self, tmp_path):
        """测试加载空数据"""
        data = {"variations": []}

        json_file = tmp_path / "empty.json"
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(data, f)

        result = load_variations_from_json(json_file)

        assert len(result) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])