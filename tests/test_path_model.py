"""路径定义解析单元测试"""

import pytest
import sys
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from path_model import (
    ClinicalPath,
    Phase,
    Operation,
    OperationType,
    PhaseType,
    parse_path_definition,
    serialize_path,
)


class TestOperation:
    """Operation 数据类测试"""

    def test_operation_to_dict(self):
        """测试 Operation 序列化"""
        op = Operation(
            code="CBC001",
            name="血常规检查",
            operation_type=OperationType.LAB_TEST,
            required=True,
            min_day=1,
            max_day=1,
            department="检验科",
        )
        result = op.to_dict()

        assert result["code"] == "CBC001"
        assert result["name"] == "血常规检查"
        assert result["operation_type"] == "lab_test"
        assert result["required"] is True
        assert result["department"] == "检验科"

    def test_operation_from_dict(self):
        """测试 Operation 反序列化"""
        data = {
            "code": "ECG001",
            "name": "心电图",
            "operation_type": "examination",
            "required": True,
            "min_day": 0,
            "max_day": 0,
        }
        op = Operation.from_dict(data)

        assert op.code == "ECG001"
        assert op.name == "心电图"
        assert op.operation_type == OperationType.EXAMINATION


class TestPhase:
    """Phase 数据类测试"""

    def test_phase_to_dict(self):
        """测试 Phase 序列化"""
        op = Operation(
            code="LAB001",
            name="生化检查",
            operation_type=OperationType.LAB_TEST,
        )
        phase = Phase(
            name="诊断阶段",
            phase_type=PhaseType.DIAGNOSIS,
            start_day=1,
            end_day=3,
            operations=[op],
        )
        result = phase.to_dict()

        assert result["name"] == "诊断阶段"
        assert result["phase_type"] == "diagnosis"
        assert len(result["operations"]) == 1
        assert result["operations"][0]["code"] == "LAB001"

    def test_phase_from_dict(self):
        """测试 Phase 反序列化"""
        data = {
            "name": "治疗阶段",
            "phase_type": "treatment",
            "start_day": 4,
            "end_day": 7,
            "operations": [
                {
                    "code": "MED001",
                    "name": "药物治疗",
                    "operation_type": "medication",
                }
            ],
        }
        phase = Phase.from_dict(data)

        assert phase.name == "治疗阶段"
        assert phase.phase_type == PhaseType.TREATMENT
        assert len(phase.operations) == 1
        assert phase.operations[0].code == "MED001"

    def test_get_operations_by_code(self):
        """测试根据编码获取操作"""
        op1 = Operation(code="OP001", name="操作1", operation_type=OperationType.EXAMINATION)
        op2 = Operation(code="OP002", name="操作2", operation_type=OperationType.LAB_TEST)
        phase = Phase(
            name="测试阶段",
            phase_type=PhaseType.DIAGNOSIS,
            start_day=1,
            end_day=2,
            operations=[op1, op2],
        )

        found = phase.get_operations_by_code("OP001")
        assert len(found) == 1
        assert found[0].name == "操作1"


class TestClinicalPath:
    """ClinicalPath 数据类测试"""

    def test_clinical_path_to_dict(self):
        """测试 ClinicalPath 序列化"""
        op = Operation(code="OP001", name="测试操作", operation_type=OperationType.TREATMENT)
        phase = Phase(
            name="阶段1",
            phase_type=PhaseType.TREATMENT,
            start_day=1,
            end_day=5,
            operations=[op],
        )
        path = ClinicalPath(
            id="CP001",
            name="急性心肌梗死临床路径",
            disease_code="I21",
            disease_name="急性心肌梗死",
            phases=[phase],
        )

        result = path.to_dict()

        assert result["id"] == "CP001"
        assert result["disease_code"] == "I21"
        assert len(result["phases"]) == 1

    def test_clinical_path_from_dict(self):
        """测试 ClinicalPath 反序列化"""
        data = {
            "id": "CP002",
            "name": "胆囊炎临床路径",
            "disease_code": "K80",
            "disease_name": "胆囊炎",
            "phases": [
                {
                    "name": "诊断",
                    "phase_type": "diagnosis",
                    "start_day": 1,
                    "end_day": 2,
                    "operations": [],
                }
            ],
        }
        path = ClinicalPath.from_dict(data)

        assert path.id == "CP002"
        assert path.name == "胆囊炎临床路径"
        assert len(path.phases) == 1

    def test_get_all_operations(self):
        """测试获取所有操作"""
        op1 = Operation(code="OP1", name="操作1", operation_type=OperationType.LAB_TEST)
        op2 = Operation(code="OP2", name="操作2", operation_type=OperationType.EXAMINATION)
        phase1 = Phase(name="P1", phase_type=PhaseType.DIAGNOSIS, start_day=1, end_day=3, operations=[op1])
        phase2 = Phase(name="P2", phase_type=PhaseType.TREATMENT, start_day=4, end_day=7, operations=[op2])

        path = ClinicalPath(
            id="CP001",
            name="测试路径",
            disease_code="T001",
            disease_name="测试疾病",
            phases=[phase1, phase2],
        )

        all_ops = path.get_all_operations()
        assert len(all_ops) == 2

    def test_get_operation_by_code(self):
        """测试根据编码全局查找操作"""
        op = Operation(code="GLOBAL001", name="全局操作", operation_type=OperationType.SURGERY)
        phase = Phase(
            name="手术阶段",
            phase_type=PhaseType.TREATMENT,
            start_day=1,
            end_day=1,
            operations=[op],
        )
        path = ClinicalPath(
            id="CP001",
            name="测试",
            disease_code="T001",
            disease_name="测试",
            phases=[phase],
        )

        found = path.get_operation_by_code("GLOBAL001")
        assert found is not None
        assert found.name == "全局操作"

        not_found = path.get_operation_by_code("NOTEXIST")
        assert not_found is None

    def test_get_phase_for_day(self):
        """测试获取指定天数对应的阶段"""
        phase1 = Phase(name="P1", phase_type=PhaseType.DIAGNOSIS, start_day=1, end_day=3, operations=[])
        phase2 = Phase(name="P2", phase_type=PhaseType.TREATMENT, start_day=4, end_day=7, operations=[])

        path = ClinicalPath(
            id="CP001",
            name="测试",
            disease_code="T001",
            disease_name="测试",
            phases=[phase1, phase2],
        )

        found_phase = path.get_phase_for_day(2)
        assert found_phase is not None
        assert found_phase.name == "P1"

        found_phase2 = path.get_phase_for_day(5)
        assert found_phase2 is not None
        assert found_phase2.name == "P2"

        not_found = path.get_phase_for_day(10)
        assert not_found is None

    def test_get_total_days(self):
        """测试获取路径总天数"""
        phase1 = Phase(name="P1", phase_type=PhaseType.DIAGNOSIS, start_day=1, end_day=3, operations=[])
        phase2 = Phase(name="P2", phase_type=PhaseType.TREATMENT, start_day=4, end_day=10, operations=[])

        path = ClinicalPath(
            id="CP001",
            name="测试",
            disease_code="T001",
            disease_name="测试",
            phases=[phase1, phase2],
        )

        assert path.get_total_days() == 10


class TestParsePathDefinition:
    """路径定义解析测试"""

    def test_parse_valid_yaml(self):
        """测试解析有效 YAML 数据"""
        yaml_data = {
            "id": "AMI001",
            "name": "急性心肌梗死临床路径",
            "disease_code": "I21",
            "disease_name": "急性心肌梗死",
            "phases": [
                {
                    "name": "急诊诊断",
                    "phase_type": "diagnosis",
                    "start_day": 0,
                    "end_day": 1,
                    "operations": [
                        {
                            "code": "ECG001",
                            "name": "心电图",
                            "operation_type": "examination",
                            "required": True,
                        }
                    ],
                }
            ],
        }

        path = parse_path_definition(yaml_data)

        assert path.id == "AMI001"
        assert path.name == "急性心肌梗死临床路径"
        assert len(path.phases) == 1
        assert len(path.phases[0].operations) == 1

    def test_parse_missing_required_field(self):
        """测试解析缺失必要字段的 YAML 数据"""
        invalid_data = {
            "id": "CP001",
            "name": "测试路径",
            # 缺少 disease_code 和 disease_name
            "phases": [],
        }

        with pytest.raises(ValueError, match="缺少必要字段"):
            parse_path_definition(invalid_data)

    def test_parse_invalid_phases_type(self):
        """测试解析 phases 类型错误的 YAML 数据"""
        invalid_data = {
            "id": "CP001",
            "name": "测试路径",
            "disease_code": "T001",
            "disease_name": "测试疾病",
            "phases": "not a list",  # 应该是 list
        }

        with pytest.raises(ValueError, match="phases 必须是列表"):
            parse_path_definition(invalid_data)


class TestSerializePath:
    """路径序列化测试"""

    def test_serialize_and_deserialize(self):
        """测试序列化和反序列化往返"""
        original_op = Operation(
            code="TEST001",
            name="测试操作",
            operation_type=OperationType.ASSESSMENT,
            required=False,
        )
        original_phase = Phase(
            name="测试阶段",
            phase_type=PhaseType.RECOVERY,
            start_day=5,
            end_day=10,
            operations=[original_op],
        )
        original_path = ClinicalPath(
            id="SERIAL001",
            name="序列化测试路径",
            disease_code="T001",
            disease_name="测试疾病",
            version="2.0",
            phases=[original_phase],
        )

        # 序列化
        serialized = serialize_path(original_path)

        # 反序列化
        restored_path = ClinicalPath.from_dict(serialized)

        assert restored_path.id == original_path.id
        assert restored_path.name == original_path.name
        assert restored_path.version == original_path.version
        assert len(restored_path.phases) == 1
        assert restored_path.phases[0].operations[0].code == "TEST001"
