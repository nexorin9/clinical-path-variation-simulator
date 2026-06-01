"""变异报告数据模型单元测试"""

import pytest
import sys
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from report_model import (
    Variation,
    VariationReport,
    VariationType,
    VariationSeverity,
)


class TestVariationType:
    """VariationType 枚举测试"""

    def test_variation_type_values(self):
        """验证变异类型枚举值"""
        assert VariationType.MISSING.value == "missing"
        assert VariationType.DELAYED.value == "delayed"
        assert VariationType.EXTRA.value == "extra"
        assert VariationType.REORDERED.value == "reordered"
        assert VariationType.TIME_WINDOW.value == "time_window"


class TestVariationSeverity:
    """VariationSeverity 枚举测试"""

    def test_severity_values(self):
        """验证严重程度枚举值"""
        assert VariationSeverity.REASONABLE.value == "reasonable"
        assert VariationSeverity.EXECUTION_MISS.value == "execution_miss"
        assert VariationSeverity.QUALITY_ISSUE.value == "quality_issue"


class TestVariation:
    """Variation 数据类测试"""

    def test_variation_creation(self):
        """测试变异对象创建"""
        var = Variation(
            variation_type=VariationType.MISSING,
            operation_code="C001",
            operation_name="冠脉造影",
            severity=VariationSeverity.EXECUTION_MISS,
            expected_day=2,
            actual_day=None,
            phase_name="诊断阶段",
            description="缺失必需操作",
            department="心内科",
        )

        assert var.variation_type == VariationType.MISSING
        assert var.operation_code == "C001"
        assert var.operation_name == "冠脉造影"
        assert var.severity == VariationSeverity.EXECUTION_MISS
        assert var.expected_day == 2
        assert var.actual_day is None
        assert var.phase_name == "诊断阶段"
        assert var.department == "心内科"

    def test_variation_to_dict(self):
        """测试变异序列化"""
        var = Variation(
            variation_type=VariationType.DELAYED,
            operation_code="C002",
            operation_name="PCI手术",
            severity=VariationSeverity.REASONABLE,
            expected_day=3,
            actual_day=5,
            delay_days=2,
            phase_name="治疗阶段",
            description="手术延迟",
            department="心内科",
        )

        var_dict = var.to_dict()

        assert var_dict["variation_type"] == "delayed"
        assert var_dict["operation_code"] == "C002"
        assert var_dict["operation_name"] == "PCI手术"
        assert var_dict["severity"] == "reasonable"
        assert var_dict["expected_day"] == 3
        assert var_dict["actual_day"] == 5
        assert var_dict["delay_days"] == 2
        assert var_dict["phase_name"] == "治疗阶段"

    def test_variation_from_dict(self):
        """测试变异反序列化"""
        var_dict = {
            "variation_type": "extra",
            "operation_code": "C003",
            "operation_name": "额外检查",
            "severity": "reasonable",
            "expected_day": None,
            "actual_day": 4,
            "delay_days": None,
            "phase_name": "",
            "description": "额外操作",
            "department": "放射科",
            "notes": "医生根据病情额外开的医嘱",
        }

        var = Variation.from_dict(var_dict)

        assert var.variation_type == VariationType.EXTRA
        assert var.operation_code == "C003"
        assert var.severity == VariationSeverity.REASONABLE
        assert var.actual_day == 4


class TestVariationReport:
    """VariationReport 数据类测试"""

    def test_report_creation(self):
        """测试报告对象创建"""
        report = VariationReport(
            patient_id="P001",
            path_id="AMI-CP-001",
            path_name="急性心肌梗死临床路径",
        )

        assert report.patient_id == "P001"
        assert report.path_id == "AMI-CP-001"
        assert report.path_name == "急性心肌梗死临床路径"
        assert len(report.variations) == 0
        assert report.total_required_operations == 0

    def test_add_variation(self):
        """测试添加变异并更新统计"""
        report = VariationReport(
            patient_id="P001",
            path_id="AMI-CP-001",
            path_name="急性心肌梗死临床路径",
        )

        var1 = Variation(
            variation_type=VariationType.MISSING,
            operation_code="C001",
            operation_name="冠脉造影",
            severity=VariationSeverity.EXECUTION_MISS,
            expected_day=2,
        )

        report.add_variation(var1)

        assert len(report.variations) == 1
        assert report.missing_operations == 1
        assert report.execution_misses == 1

        var2 = Variation(
            variation_type=VariationType.DELAYED,
            operation_code="C002",
            operation_name="PCI手术",
            severity=VariationSeverity.REASONABLE,
            expected_day=3,
            actual_day=4,
            delay_days=1,
        )

        report.add_variation(var2)

        assert len(report.variations) == 2
        assert report.missing_operations == 1
        assert report.delayed_operations == 1
        assert report.reasonable_variations == 1

    def test_report_to_dict(self):
        """测试报告序列化"""
        report = VariationReport(
            patient_id="P001",
            path_id="AMI-CP-001",
            path_name="急性心肌梗死临床路径",
            total_required_operations=10,
            completed_operations=8,
        )

        var = Variation(
            variation_type=VariationType.MISSING,
            operation_code="C001",
            operation_name="冠脉造影",
            severity=VariationSeverity.EXECUTION_MISS,
            expected_day=2,
        )
        report.add_variation(var)

        report_dict = report.to_dict()

        assert report_dict["patient_id"] == "P001"
        assert report_dict["path_id"] == "AMI-CP-001"
        assert len(report_dict["variations"]) == 1
        assert report_dict["statistics"]["total_required_operations"] == 10
        assert report_dict["statistics"]["completed_operations"] == 8
        assert report_dict["statistics"]["missing_operations"] == 1

    def test_report_from_dict(self):
        """测试报告反序列化"""
        report_dict = {
            "patient_id": "P002",
            "path_id": "CHOLE-CP-001",
            "path_name": "胆囊炎临床路径",
            "variations": [
                {
                    "variation_type": "delayed",
                    "operation_code": "G001",
                    "operation_name": "腹腔镜手术",
                    "severity": "reasonable",
                    "expected_day": 3,
                    "actual_day": 4,
                    "delay_days": 1,
                    "phase_name": "治疗阶段",
                    "description": "手术延迟",
                    "department": "普外科",
                    "notes": "",
                }
            ],
            "statistics": {
                "total_required_operations": 8,
                "completed_operations": 7,
                "missing_operations": 0,
                "delayed_operations": 1,
                "extra_operations": 0,
                "reasonable_variations": 1,
                "execution_misses": 0,
                "quality_issues": 0,
            },
            "metadata": {"source": "test"},
        }

        report = VariationReport.from_dict(report_dict)

        assert report.patient_id == "P002"
        assert report.path_name == "胆囊炎临床路径"
        assert len(report.variations) == 1
        assert report.variations[0].operation_code == "G001"
        assert report.delayed_operations == 1
        assert report.metadata["source"] == "test"

    def test_get_variations_by_type(self):
        """测试按类型过滤变异"""
        report = VariationReport(
            patient_id="P001",
            path_id="CP001",
            path_name="测试路径",
        )

        report.add_variation(Variation(
            variation_type=VariationType.MISSING,
            operation_code="O1",
            operation_name="操作1",
            severity=VariationSeverity.EXECUTION_MISS,
        ))
        report.add_variation(Variation(
            variation_type=VariationType.DELAYED,
            operation_code="O2",
            operation_name="操作2",
            severity=VariationSeverity.REASONABLE,
        ))
        report.add_variation(Variation(
            variation_type=VariationType.MISSING,
            operation_code="O3",
            operation_name="操作3",
            severity=VariationSeverity.QUALITY_ISSUE,
        ))

        missing_vars = report.get_variations_by_type(VariationType.MISSING)
        assert len(missing_vars) == 2

        delayed_vars = report.get_variations_by_type(VariationType.DELAYED)
        assert len(delayed_vars) == 1

    def test_get_variations_by_severity(self):
        """测试按严重程度过滤变异"""
        report = VariationReport(
            patient_id="P001",
            path_id="CP001",
            path_name="测试路径",
        )

        report.add_variation(Variation(
            variation_type=VariationType.MISSING,
            operation_code="O1",
            operation_name="操作1",
            severity=VariationSeverity.EXECUTION_MISS,
        ))
        report.add_variation(Variation(
            variation_type=VariationType.DELAYED,
            operation_code="O2",
            operation_name="操作2",
            severity=VariationSeverity.REASONABLE,
        ))
        report.add_variation(Variation(
            variation_type=VariationType.MISSING,
            operation_code="O3",
            operation_name="操作3",
            severity=VariationSeverity.EXECUTION_MISS,
        ))

        exec_miss = report.get_variations_by_severity(VariationSeverity.EXECUTION_MISS)
        assert len(exec_miss) == 2

        reasonable = report.get_variations_by_severity(VariationSeverity.REASONABLE)
        assert len(reasonable) == 1

    def test_get_summary(self):
        """测试获取报告摘要"""
        report = VariationReport(
            patient_id="P001",
            path_id="AMI-CP-001",
            path_name="急性心肌梗死临床路径",
            total_required_operations=10,
            completed_operations=8,
            missing_operations=1,
            delayed_operations=1,
            extra_operations=0,
            reasonable_variations=1,
            execution_misses=1,
            quality_issues=0,
        )

        summary = report.get_summary()

        assert summary["patient_id"] == "P001"
        assert summary["path_name"] == "急性心肌梗死临床路径"
        assert summary["total_variations"] == 0  # 刚创建时无变异
        assert summary["completion_rate"] == "8/10"
