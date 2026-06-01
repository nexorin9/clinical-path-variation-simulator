"""患者轨迹数据模型单元测试"""

import pytest
import sys
from datetime import datetime
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from trajectory_model import (
    TrajectoryEvent,
    PatientTrajectory,
    EventType,
    EventStatus,
    parse_trajectory_csv,
)


class TestTrajectoryEvent:
    """TrajectoryEvent 测试"""

    def test_to_dict(self):
        """测试转换为字典"""
        event = TrajectoryEvent(
            patient_id="P001",
            event_id="E001",
            operation_code="LAB001",
            operation_name="血常规",
            event_type=EventType.LAB_TEST,
            planned_day=1,
            actual_day=1,
            event_time=datetime(2026, 6, 1, 8, 0),
            status=EventStatus.COMPLETED,
            department="检验科",
        )
        d = event.to_dict()
        assert d["patient_id"] == "P001"
        assert d["operation_code"] == "LAB001"
        assert d["event_type"] == "lab_test"
        assert d["status"] == "completed"

    def test_from_dict(self):
        """测试从字典创建"""
        data = {
            "patient_id": "P001",
            "event_id": "E001",
            "operation_code": "LAB001",
            "operation_name": "血常规",
            "event_type": "lab_test",
            "planned_day": 1,
            "actual_day": 1,
            "status": "completed",
        }
        event = TrajectoryEvent.from_dict(data)
        assert event.patient_id == "P001"
        assert event.event_type == EventType.LAB_TEST
        assert event.status == EventStatus.COMPLETED


class TestPatientTrajectory:
    """PatientTrajectory 测试"""

    def test_get_event_by_code(self):
        """测试按编码获取事件"""
        trajectory = PatientTrajectory(patient_id="P001")
        trajectory.events = [
            TrajectoryEvent(
                patient_id="P001",
                event_id="E001",
                operation_code="LAB001",
                operation_name="血常规",
                event_type=EventType.LAB_TEST,
                planned_day=1,
            ),
            TrajectoryEvent(
                patient_id="P001",
                event_id="E002",
                operation_code="LAB001",
                operation_name="血常规",
                event_type=EventType.LAB_TEST,
                planned_day=3,
            ),
            TrajectoryEvent(
                patient_id="P001",
                event_id="E003",
                operation_code="IMG001",
                operation_name="CT检查",
                event_type=EventType.EXAMINATION,
                planned_day=2,
            ),
        ]
        lab_events = trajectory.get_event_by_code("LAB001")
        assert len(lab_events) == 2

        ct_events = trajectory.get_event_by_code("IMG001")
        assert len(ct_events) == 1

    def test_get_completed_events(self):
        """测试获取已完成事件"""
        trajectory = PatientTrajectory(patient_id="P001")
        trajectory.events = [
            TrajectoryEvent(
                patient_id="P001",
                event_id="E001",
                operation_code="LAB001",
                operation_name="血常规",
                event_type=EventType.LAB_TEST,
                planned_day=1,
                status=EventStatus.COMPLETED,
            ),
            TrajectoryEvent(
                patient_id="P001",
                event_id="E002",
                operation_code="IMG001",
                operation_name="CT检查",
                event_type=EventType.EXAMINATION,
                planned_day=2,
                status=EventStatus.SKIPPED,
            ),
        ]
        completed = trajectory.get_completed_events()
        assert len(completed) == 1
        assert completed[0].status == EventStatus.COMPLETED


class TestParseTrajectoryCsv:
    """CSV 解析测试"""

    def test_parse_valid_csv(self):
        """测试解析有效 CSV"""
        csv_content = """patient_id,patient_name,age,gender,admission_date,discharge_date,path_id,path_name,event_id,operation_code,operation_name,event_type,planned_day,actual_day,event_time,status,department,performer,notes
P001,张三,65,男,2026-06-01,2026-06-08,AMI_CP,急性心肌梗死临床路径,E001,LAB001,血常规,lab_test,1,1,2026-06-01 08:00:00,completed,检验科,李医生,
P001,张三,65,男,2026-06-01,2026-06-08,AMI_CP,急性心肌梗死临床路径,E002,ECG001,心电图,examination,1,1,2026-06-01 09:00:00,completed,心电图室,王医生,
P001,张三,65,男,2026-06-01,2026-06-08,AMI_CP,急性心肌梗死临床路径,E003,CAG001,冠脉造影,examination,2,0,2026-06-02 00:00:00,skipped,导管室,赵医生,延迟检查"""

        trajectories = parse_trajectory_csv(csv_content)

        assert len(trajectories) == 1
        assert trajectories[0].patient_id == "P001"
        assert trajectories[0].patient_name == "张三"
        assert len(trajectories[0].events) == 3

        # 检查第一个事件
        event1 = trajectories[0].events[0]
        assert event1.operation_code == "LAB001"
        assert event1.status == EventStatus.COMPLETED

        # 检查跳过的第三个事件
        event3 = trajectories[0].events[2]
        assert event3.operation_code == "CAG001"
        assert event3.status == EventStatus.SKIPPED

    def test_parse_multiple_patients(self):
        """测试解析多个患者"""
        csv_content = """patient_id,patient_name,age,gender,admission_date,discharge_date,path_id,path_name,event_id,operation_code,operation_name,event_type,planned_day,actual_day,event_time,status,department,performer,notes
P001,张三,65,男,2026-06-01,2026-06-08,AMI_CP,急性心肌梗死临床路径,E001,LAB001,血常规,lab_test,1,1,2026-06-01 08:00:00,completed,检验科,李医生,
P002,李四,70,男,2026-06-02,2026-06-09,AMI_CP,急性心肌梗死临床路径,E101,LAB001,血常规,lab_test,1,1,2026-06-02 08:00:00,completed,检验科,李医生,"""

        trajectories = parse_trajectory_csv(csv_content)

        assert len(trajectories) == 2
        patient_ids = [t.patient_id for t in trajectories]
        assert "P001" in patient_ids
        assert "P002" in patient_ids

    def test_parse_empty_csv_raises(self):
        """测试解析空 CSV 抛出异常"""
        with pytest.raises(ValueError, match="CSV 内容为空"):
            parse_trajectory_csv("")

    def test_parse_missing_required_field_raises(self):
        """测试解析缺少必填字段的 CSV 抛出异常"""
        # operation_code 不在 header 中
        csv_content = """patient_id,patient_name,event_id
P001,张三,E001"""

        with pytest.raises(ValueError, match="缺少必填字段"):
            parse_trajectory_csv(csv_content)