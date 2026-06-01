"""变异检测引擎测试"""

import pytest
import sys
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from path_model import ClinicalPath, Phase, Operation, OperationType, PhaseType, parse_path_definition
from trajectory_model import (
    PatientTrajectory, TrajectoryEvent, EventType, EventStatus, parse_trajectory_csv
)
from variation_engine import (
    VariationEngine, VariationType, VariationSeverity, Variation, VariationReport,
    detect_variations
)


class TestVariationEngine:
    """变异检测引擎测试类"""

    @pytest.fixture
    def sample_path(self) -> ClinicalPath:
        """创建示例临床路径"""
        yaml_data = {
            "id": "test_cp",
            "name": "测试临床路径",
            "disease_code": "test",
            "disease_name": "测试疾病",
            "phases": [
                {
                    "name": "阶段一",
                    "phase_type": "diagnosis",
                    "start_day": 0,
                    "end_day": 2,
                    "operations": [
                        {
                            "code": "OP001",
                            "name": "操作一",
                            "operation_type": "examination",
                            "required": True,
                            "min_day": 0,
                            "max_day": 0,
                        },
                        {
                            "code": "OP002",
                            "name": "操作二",
                            "operation_type": "lab_test",
                            "required": True,
                            "min_day": 0,
                            "max_day": 1,
                        },
                    ],
                },
                {
                    "name": "阶段二",
                    "phase_type": "treatment",
                    "start_day": 2,
                    "end_day": 5,
                    "operations": [
                        {
                            "code": "OP003",
                            "name": "操作三",
                            "operation_type": "treatment",
                            "required": True,
                            "min_day": 2,
                            "max_day": 3,
                        },
                        {
                            "code": "OP004",
                            "name": "操作四",
                            "operation_type": "medication",
                            "required": False,
                            "min_day": 2,
                            "max_day": 5,
                        },
                    ],
                },
            ],
        }
        return parse_path_definition(yaml_data)

    @pytest.fixture
    def normal_trajectory(self) -> PatientTrajectory:
        """创建正常患者轨迹（无变异）"""
        csv_content = """patient_id,patient_name,age,gender,admission_date,discharge_date,path_id,path_name,event_id,operation_code,operation_name,event_type,planned_day,actual_day,event_time,status,department,performer,notes
P001,张三,50,男,2024-03-01 08:00:00,2024-03-06 10:00:00,test_cp,测试临床路径,E001,OP001,操作一,examination,0,0,2024-03-01 08:30:00,completed,内科,医生A,正常完成
P001,张三,50,男,2024-03-01 08:00:00,2024-03-06 10:00:00,test_cp,测试临床路径,E002,OP002,操作二,lab_test,0,1,2024-03-02 09:00:00,completed,检验科,医生B,正常完成
P001,张三,50,男,2024-03-01 08:00:00,2024-03-06 10:00:00,test_cp,测试临床路径,E003,OP003,操作三,treatment,2,2,2024-03-03 10:00:00,completed,内科,医生A,正常完成
"""
        trajectories = parse_trajectory_csv(csv_content)
        return trajectories[0]

    @pytest.fixture
    def delayed_trajectory(self) -> PatientTrajectory:
        """创建延迟执行的患者轨迹"""
        csv_content = """patient_id,patient_name,age,gender,admission_date,discharge_date,path_id,path_name,event_id,operation_code,operation_name,event_type,planned_day,actual_day,event_time,status,department,performer,notes
P002,李四,55,男,2024-03-01 08:00:00,2024-03-08 10:00:00,test_cp,测试临床路径,E001,OP001,操作一,examination,0,0,2024-03-01 08:30:00,completed,内科,医生A,正常完成
P002,李四,55,男,2024-03-01 08:00:00,2024-03-08 10:00:00,test_cp,测试临床路径,E002,OP002,操作二,lab_test,0,2,2024-03-03 09:00:00,completed,检验科,医生B,延迟2天执行
P002,李四,55,男,2024-03-01 08:00:00,2024-03-08 10:00:00,test_cp,测试临床路径,E003,OP003,操作三,treatment,2,4,2024-03-05 10:00:00,completed,内科,医生A,延迟2天执行
"""
        trajectories = parse_trajectory_csv(csv_content)
        return trajectories[0]

    @pytest.fixture
    def missing_trajectory(self) -> PatientTrajectory:
        """创建缺失操作的轨迹"""
        # OP001 缺失（必需操作），只包含 OP002 和 OP003
        csv_content = """patient_id,patient_name,age,gender,admission_date,discharge_date,path_id,path_name,event_id,operation_code,operation_name,event_type,planned_day,actual_day,event_time,status,department,performer,notes
P003,王五,60,男,2024-03-01 08:00:00,2024-03-06 10:00:00,test_cp,测试临床路径,E002,OP002,操作二,lab_test,0,1,2024-03-02 09:00:00,completed,检验科,医生B,正常完成
P003,王五,60,男,2024-03-01 08:00:00,2024-03-06 10:00:00,test_cp,测试临床路径,E003,OP003,操作三,treatment,2,2,2024-03-03 10:00:00,completed,内科,医生A,正常完成
"""
        trajectories = parse_trajectory_csv(csv_content)
        return trajectories[0]

    def test_detect_variations_normal(self, sample_path, normal_trajectory):
        """测试正常轨迹（无变异）"""
        report = detect_variations(sample_path, normal_trajectory)

        assert report.patient_id == "P001"
        assert report.total_required_operations == 3  # OP001, OP002, OP003 都是 required
        assert len(report.variations) == 0

    def test_detect_variations_delayed(self, sample_path, delayed_trajectory):
        """测试延迟执行检测"""
        engine = VariationEngine(sample_path, delayed_trajectory, window_tolerance_days=1)

        # OP002 计划 day=0-1，实际 day=2，延迟2天（超出容差1天）
        # OP003 计划 day=2-3，实际 day=4，延迟2天（超出容差1天）
        variations = engine._check_time_window()

        # OP002 和 OP003 都延迟2天，超出容差
        delayed_variations = [v for v in variations if v.variation_type == VariationType.TIME_WINDOW]
        assert len(delayed_variations) == 2
        codes = {v.operation_code for v in delayed_variations}
        assert codes == {"OP002", "OP003"}

    def test_detect_missing_operations(self, sample_path, missing_trajectory):
        """测试缺失操作检测"""
        engine = VariationEngine(sample_path, missing_trajectory)
        missing = engine.detect_missing_operations()

        # OP001 是必需操作，但在轨迹中缺失
        assert len(missing) == 1
        assert missing[0].operation_code == "OP001"
        assert missing[0].variation_type == VariationType.MISSING

    def test_detect_extra_operations(self, sample_path, normal_trajectory):
        """测试额外操作检测"""
        # 创建一个有额外操作的轨迹
        csv_content = """patient_id,patient_name,age,gender,admission_date,discharge_date,path_id,path_name,event_id,operation_code,operation_name,event_type,planned_day,actual_day,event_time,status,department,performer,notes
P004,赵六,45,男,2024-03-01 08:00:00,2024-03-06 10:00:00,test_cp,测试临床路径,E001,OP001,操作一,examination,0,0,2024-03-01 08:30:00,completed,内科,医生A,正常完成
P004,赵六,45,男,2024-03-01 08:00:00,2024-03-06 10:00:00,test_cp,测试临床路径,E002,OP002,操作二,lab_test,0,1,2024-03-02 09:00:00,completed,检验科,医生B,正常完成
P004,赵六,45,男,2024-03-01 08:00:00,2024-03-06 10:00:00,test_cp,测试临床路径,E003,OP003,操作三,treatment,2,2,2024-03-03 10:00:00,completed,内科,医生A,正常完成
P004,赵六,45,男,2024-03-01 08:00:00,2024-03-06 10:00:00,test_cp,测试临床路径,E004,OP999,额外检查,examination,1,1,2024-03-02 08:00:00,completed,内科,医生A,额外项目
"""
        trajectories = parse_trajectory_csv(csv_content)
        extra_trajectory = trajectories[0]

        engine = VariationEngine(sample_path, extra_trajectory)
        extra = engine.detect_extra_operations()

        assert len(extra) == 1
        assert extra[0].operation_code == "OP999"
        assert extra[0].variation_type == VariationType.EXTRA

    def test_variation_severity_classification(self, sample_path):
        """测试变异严重程度分类"""
        # 测试合理变异
        reasonable_variation = Variation(
            variation_type=VariationType.TIME_WINDOW,
            operation_code="OP001",
            operation_name="操作一",
            severity=VariationSeverity.REASONABLE,
            delay_days=2,
        )
        assert reasonable_variation.severity == VariationSeverity.REASONABLE

        # 测试执行遗漏
        miss_variation = Variation(
            variation_type=VariationType.MISSING,
            operation_code="OP001",
            operation_name="操作一",
            severity=VariationSeverity.EXECUTION_MISS,
        )
        assert miss_variation.severity == VariationSeverity.EXECUTION_MISS

    def test_variation_report_statistics(self, sample_path, normal_trajectory):
        """测试变异报告统计功能"""
        report = detect_variations(sample_path, normal_trajectory)

        assert report.total_required_operations > 0
        assert report.completed_operations > 0
        # 正常轨迹应该没有变异
        assert len(report.variations) == 0

    def test_variation_to_dict(self):
        """测试 Variation 序列化"""
        variation = Variation(
            variation_type=VariationType.MISSING,
            operation_code="OP001",
            operation_name="测试操作",
            severity=VariationSeverity.EXECUTION_MISS,
            expected_day=0,
            actual_day=None,
            phase_name="测试阶段",
            description="缺失操作",
            department="内科",
        )

        result = variation.to_dict()
        assert result["variation_type"] == "missing"
        assert result["operation_code"] == "OP001"
        assert result["severity"] == "execution_miss"
        assert result["expected_day"] == 0
        assert result["actual_day"] is None

    def test_variation_report_to_dict(self, sample_path, normal_trajectory):
        """测试 VariationReport 序列化"""
        report = detect_variations(sample_path, normal_trajectory)
        result = report.to_dict()

        assert result["patient_id"] == "P001"
        assert "statistics" in result
        assert result["statistics"]["total_required_operations"] == 3


class TestVariationTypeEnum:
    """变异类型枚举测试"""

    def test_variation_types(self):
        """验证所有变异类型存在"""
        assert VariationType.MISSING.value == "missing"
        assert VariationType.DELAYED.value == "delayed"
        assert VariationType.EXTRA.value == "extra"
        assert VariationType.REORDERED.value == "reordered"
        assert VariationType.TIME_WINDOW.value == "time_window"

    def test_variation_severity_types(self):
        """验证所有严重程度类型存在"""
        assert VariationSeverity.REASONABLE.value == "reasonable"
        assert VariationSeverity.EXECUTION_MISS.value == "execution_miss"
        assert VariationSeverity.QUALITY_ISSUE.value == "quality_issue"


class TestReasonableVariationConfiguration:
    """合理变异配置测试"""

    def test_reasonable_codes_excluded_from_miss(self):
        """测试合理变异编码被排除在执行遗漏之外"""
        # 创建本地 sample_path
        yaml_data = {
            "id": "test_cp",
            "name": "测试临床路径",
            "disease_code": "test",
            "disease_name": "测试疾病",
            "phases": [
                {
                    "name": "阶段一",
                    "phase_type": "diagnosis",
                    "start_day": 0,
                    "end_day": 2,
                    "operations": [
                        {
                            "code": "OP001",
                            "name": "操作一",
                            "operation_type": "examination",
                            "required": True,
                            "min_day": 0,
                            "max_day": 0,
                        },
                        {
                            "code": "OP002",
                            "name": "操作二",
                            "operation_type": "lab_test",
                            "required": True,
                            "min_day": 0,
                            "max_day": 1,
                        },
                    ],
                },
            ],
        }
        path = parse_path_definition(yaml_data)

        csv_content = """patient_id,patient_name,age,gender,admission_date,discharge_date,path_id,path_name,event_id,operation_code,operation_name,event_type,planned_day,actual_day,event_time,status,department,performer,notes
P005,孙七,50,男,2024-03-01 08:00:00,2024-03-06 10:00:00,test_cp,测试临床路径,E001,OP001,操作一,examination,0,0,2024-03-01 08:30:00,completed,内科,医生A,正常完成
"""
        trajectories = parse_trajectory_csv(csv_content)
        trajectory = trajectories[0]

        # OP002 缺失，但将其配置为合理变异
        engine = VariationEngine(path, trajectory, reasonable_codes={"OP002"})
        missing = engine.detect_missing_operations()

        assert len(missing) == 1
        assert missing[0].operation_code == "OP002"
        assert missing[0].severity == VariationSeverity.REASONABLE


if __name__ == "__main__":
    pytest.main([__file__, "-v"])