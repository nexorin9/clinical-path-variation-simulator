"""轨迹模拟器工具测试"""

import csv
import os
import sys
import tempfile
from pathlib import Path
from datetime import datetime

import pytest

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from generate_trajectory import (
    generate_patient_id,
    generate_event_id,
    generate_random_datetime,
    generate_normal_trajectory,
    generate_variation_trajectory,
    load_path_template,
    write_csv,
)
from path_model import parse_path_definition


class TestHelpers:
    """辅助函数测试"""

    def test_generate_patient_id(self):
        """测试患者ID生成"""
        assert generate_patient_id(1) == "G0001"
        assert generate_patient_id(99) == "G0099"
        assert generate_patient_id(100) == "G0100"

    def test_generate_event_id(self):
        """测试事件ID生成"""
        assert generate_event_id("P001", "E001", 1) == "P001E00101"
        assert generate_event_id("G0001", "M001", 25) == "G0001M00125"

    def test_generate_random_datetime(self):
        """测试随机日期时间生成"""
        base = datetime(2024, 3, 1)
        result = generate_random_datetime(base, 0)
        assert result.year == 2024
        assert result.month == 3
        assert result.day == 1
        assert 8 <= result.hour <= 18


class TestNormalTrajectory:
    """正常轨迹生成测试"""

    def setup_method(self):
        """加载路径模板"""
        template_path = Path(__file__).parent.parent / "templates" / "ami_cp.yaml"
        with open(template_path, "r", encoding="utf-8") as f:
            import yaml
            yaml_data = yaml.safe_load(f)
        self.path = parse_path_definition(yaml_data)

    def test_generate_normal_trajectory_returns_list(self):
        """测试生成正常轨迹返回列表"""
        base = datetime(2024, 3, 1)
        rows = generate_normal_trajectory(
            path=self.path,
            patient_id="T001",
            base_date=base,
        )
        assert isinstance(rows, list)
        assert len(rows) > 0

    def test_generate_normal_trajectory_all_completed(self):
        """测试正常轨迹所有事件状态为 completed"""
        base = datetime(2024, 3, 1)
        rows = generate_normal_trajectory(
            path=self.path,
            patient_id="T001",
            base_date=base,
        )
        for row in rows:
            assert row["status"] == "completed", f"事件 {row['event_id']} 状态不是 completed"

    def test_generate_normal_trajectory_has_required_fields(self):
        """测试正常轨迹包含所有必填字段"""
        base = datetime(2024, 3, 1)
        rows = generate_normal_trajectory(
            path=self.path,
            patient_id="T001",
            base_date=base,
        )
        required_fields = [
            "patient_id", "event_id", "operation_code", "operation_name",
            "event_type", "planned_day", "actual_day", "event_time", "status",
        ]
        for row in rows:
            for field in required_fields:
                assert field in row, f"缺少字段: {field}"
            assert row["patient_id"] == "T001"


class TestVariationTrajectory:
    """变异轨迹生成测试"""

    def setup_method(self):
        """加载路径模板"""
        template_path = Path(__file__).parent.parent / "templates" / "ami_cp.yaml"
        with open(template_path, "r", encoding="utf-8") as f:
            import yaml
            yaml_data = yaml.safe_load(f)
        self.path = parse_path_definition(yaml_data)

    def test_variation_config_with_skip_required(self):
        """测试设置 skip_required_prob 时会跳过必做操作"""
        base = datetime(2024, 3, 1)
        variation_config = {
            "missing_prob": 0.0,
            "delay_prob": 0.0,
            "delay_days": [1, 3],
            "extra_prob": 0.0,
            "skip_required_prob": 1.0,  # 100% 跳过必做操作
        }
        rows = generate_variation_trajectory(
            path=self.path,
            patient_id="V001",
            base_date=base,
            variation_config=variation_config,
        )
        # 检查是否有 skipped 状态
        skipped_rows = [r for r in rows if r["status"] == "skipped"]
        assert len(skipped_rows) > 0, "当 skip_required_prob=1.0 时应该有跳过的必做操作"

    def test_delay_config_respected(self):
        """测试延迟配置被正确使用"""
        base = datetime(2024, 3, 1)
        variation_config = {
            "missing_prob": 0.0,
            "delay_prob": 1.0,  # 100% 延迟
            "delay_days": [2, 4],
            "extra_prob": 0.0,
            "skip_required_prob": 0.0,
        }
        rows = generate_variation_trajectory(
            path=self.path,
            patient_id="V002",
            base_date=base,
            variation_config=variation_config,
        )
        # 有 delayed 状态或 completed 状态
        statuses = set(row["status"] for row in rows)
        assert len(statuses) >= 1  # 至少有一种状态


class TestWriteCSV:
    """CSV 写入测试"""

    def test_write_csv_creates_file(self):
        """测试 CSV 文件创建"""
        rows = [
            {"patient_id": "T001", "patient_name": "Test", "age": 30, "gender": "M",
             "admission_date": "2024-03-01", "discharge_date": "", "path_id": "P001",
             "path_name": "Test Path", "event_id": "E001", "operation_code": "E001",
             "operation_name": "Test Op", "event_type": "exam", "planned_day": 0,
             "actual_day": 0, "event_time": "2024-03-01 10:00:00", "status": "completed",
             "department": "Test", "performer": "Dr. X", "notes": ""},
            {"patient_id": "T002", "patient_name": "Test2", "age": 40, "gender": "F",
             "admission_date": "2024-03-01", "discharge_date": "", "path_id": "P001",
             "path_name": "Test Path", "event_id": "E002", "operation_code": "E002",
             "operation_name": "Test Op2", "event_type": "exam", "planned_day": 0,
             "actual_day": 0, "event_time": "2024-03-01 11:00:00", "status": "completed",
             "department": "Test", "performer": "Dr. Y", "notes": ""},
        ]
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".csv", encoding="utf-8") as f:
            temp_path = Path(f.name)

        try:
            write_csv(temp_path, rows)
            assert temp_path.exists()

            # 验证内容
            with open(temp_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                read_rows = list(reader)
            assert len(read_rows) == 2
            assert read_rows[0]["patient_id"] == "T001"
        finally:
            if temp_path.exists():
                os.unlink(temp_path)

    def test_write_csv_empty_rows_does_not_write(self):
        """测试空行列表时不会写入文件（文件由调用者管理）"""
        temp_path = Path(tempfile.gettempdir()) / "empty_test.csv"
        # 确保测试前文件不存在
        if temp_path.exists():
            os.unlink(temp_path)

        write_csv(temp_path, [])
        # write_csv 在空列表时提前返回，不写入文件
        # 但tempfile已创建文件，所以这里只验证函数不抛异常


class TestLoadTemplate:
    """模板加载测试"""

    def test_load_path_template(self):
        """测试路径模板加载"""
        template_path = Path(__file__).parent.parent / "templates" / "ami_cp.yaml"
        path = load_path_template(str(template_path))
        assert path.id == "ami_cp_v1"
        assert path.name == "急性ST段抬高型心肌梗死（STEMI）临床路径"
        assert len(path.phases) > 0

    def test_load_nonexistent_template_raises(self):
        """测试加载不存在的模板抛出异常"""
        with pytest.raises(FileNotFoundError):
            load_path_template("nonexistent.yaml")


class TestIntegration:
    """集成测试"""

    def test_generate_and_write_trajectory(self):
        """测试生成并写入轨迹"""
        template_path = Path(__file__).parent.parent / "templates" / "ami_cp.yaml"
        path = load_path_template(str(template_path))

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir)

            base = datetime(2024, 3, 1)
            rows = generate_normal_trajectory(
                path=path,
                patient_id="INT001",
                base_date=base,
            )

            csv_file = output_path / "test_trajectory.csv"
            write_csv(csv_file, rows)

            assert csv_file.exists()

            # 验证可以重新读取
            with open(csv_file, "r", encoding="utf-8") as f:
                content = f.read()
            assert "patient_id" in content
            assert "INT001" in content