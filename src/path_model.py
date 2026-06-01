"""临床路径定义数据模型

定义 ClinicalPath、Phase、Operation 等数据类，解析 YAML 格式路径定义文件。
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class OperationType(Enum):
    """操作类型枚举"""
    EXAMINATION = "examination"      # 检查
    LAB_TEST = "lab_test"            # 检验
    TREATMENT = "treatment"          # 治疗
    NURSING = "nursing"              # 护理
    MEDICATION = "medication"        # 用药
    SURGERY = "surgery"              # 手术
    ASSESSMENT = "assessment"        # 评估
    EDUCATION = "education"          # 健康教育
    DISCHARGE = "discharge"         # 出院


class PhaseType(Enum):
    """阶段类型枚举"""
    DIAGNOSIS = "diagnosis"         # 诊断阶段
    TREATMENT = "treatment"         # 治疗阶段
    RECOVERY = "recovery"           # 恢复阶段
    DISCHARGE = "discharge"         # 出院阶段


@dataclass
class Operation:
    """单个操作/医嘱定义"""
    code: str                           # 操作编码
    name: str                           # 操作名称
    operation_type: OperationType       # 操作类型
    required: bool = True               # 是否必做
    min_day: int = 0                    # 最早执行日（相对路径开始）
    max_day: int = 0                    # 最晚执行日
    description: str = ""               # 描述
    department: str = ""                 # 执行科室
    notes: str = ""                     # 备注

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "code": self.code,
            "name": self.name,
            "operation_type": self.operation_type.value,
            "required": self.required,
            "min_day": self.min_day,
            "max_day": self.max_day,
            "description": self.description,
            "department": self.department,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Operation":
        """从字典创建 Operation 对象"""
        op_type = data.get("operation_type", "examination")
        if isinstance(op_type, str):
            op_type = OperationType(op_type)
        return cls(
            code=data["code"],
            name=data["name"],
            operation_type=op_type,
            required=data.get("required", True),
            min_day=data.get("min_day", 0),
            max_day=data.get("max_day", 0),
            description=data.get("description", ""),
            department=data.get("department", ""),
            notes=data.get("notes", ""),
        )


@dataclass
class Phase:
    """临床路径阶段定义"""
    name: str                           # 阶段名称
    phase_type: PhaseType                # 阶段类型
    start_day: int                       # 开始天数
    end_day: int                         # 结束天数
    description: str = ""                # 阶段描述
    operations: list[Operation] = field(default_factory=list)  # 该阶段的操作列表

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "name": self.name,
            "phase_type": self.phase_type.value,
            "start_day": self.start_day,
            "end_day": self.end_day,
            "description": self.description,
            "operations": [op.to_dict() for op in self.operations],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Phase":
        """从字典创建 Phase 对象"""
        phase_type = data.get("phase_type", "diagnosis")
        if isinstance(phase_type, str):
            phase_type = PhaseType(phase_type)

        operations = []
        for op_data in data.get("operations", []):
            operations.append(Operation.from_dict(op_data))

        return cls(
            name=data["name"],
            phase_type=phase_type,
            start_day=data["start_day"],
            end_day=data["end_day"],
            description=data.get("description", ""),
            operations=operations,
        )

    def get_operations_by_code(self, code: str) -> list[Operation]:
        """根据编码获取操作列表"""
        return [op for op in self.operations if op.code == code]

    def is_operation_required(self, code: str) -> bool:
        """检查操作是否必做"""
        for op in self.operations:
            if op.code == code:
                return op.required
        return False


@dataclass
class ClinicalPath:
    """完整临床路径定义"""
    id: str                              # 路径ID
    name: str                             # 路径名称
    disease_code: str                    # 疾病编码（如ICD-10）
    disease_name: str                    # 疾病名称
    description: str = ""                # 路径描述
    version: str = "1.0"                 # 版本号
    created_date: str = ""               # 创建日期
    phases: list[Phase] = field(default_factory=list)  # 阶段列表
    metadata: dict[str, Any] = field(default_factory=dict)  # 元数据

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "name": self.name,
            "disease_code": self.disease_code,
            "disease_name": self.disease_name,
            "description": self.description,
            "version": self.version,
            "created_date": self.created_date,
            "phases": [phase.to_dict() for phase in self.phases],
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ClinicalPath":
        """从字典创建 ClinicalPath 对象"""
        phases = []
        for phase_data in data.get("phases", []):
            phases.append(Phase.from_dict(phase_data))

        return cls(
            id=data["id"],
            name=data["name"],
            disease_code=data["disease_code"],
            disease_name=data["disease_name"],
            description=data.get("description", ""),
            version=data.get("version", "1.0"),
            created_date=data.get("created_date", ""),
            phases=phases,
            metadata=data.get("metadata", {}),
        )

    def get_all_operations(self) -> list[Operation]:
        """获取所有操作列表"""
        all_ops = []
        for phase in self.phases:
            all_ops.extend(phase.operations)
        return all_ops

    def get_operation_by_code(self, code: str) -> Operation | None:
        """根据编码获取操作（全局）"""
        for phase in self.phases:
            for op in phase.operations:
                if op.code == code:
                    return op
        return None

    def get_phase_for_day(self, day: int) -> Phase | None:
        """获取指定天数对应的阶段"""
        for phase in self.phases:
            if phase.start_day <= day <= phase.end_day:
                return phase
        return None

    def get_total_days(self) -> int:
        """获取路径总天数"""
        if not self.phases:
            return 0
        return max(phase.end_day for phase in self.phases)


def parse_path_definition(yaml_data: dict) -> ClinicalPath:
    """解析 YAML 数据为 ClinicalPath 对象

    Args:
        yaml_data: YAML 解析后的字典数据

    Returns:
        ClinicalPath 对象

    Raises:
        ValueError: 当必要字段缺失或格式错误时
    """
    required_fields = ["id", "name", "disease_code", "disease_name", "phases"]
    for field_name in required_fields:
        if field_name not in yaml_data:
            raise ValueError(f"缺少必要字段: {field_name}")

    if not isinstance(yaml_data["phases"], list):
        raise ValueError("phases 必须是列表")

    return ClinicalPath.from_dict(yaml_data)


def serialize_path(path: ClinicalPath) -> dict:
    """将 ClinicalPath 对象序列化为字典"""
    return path.to_dict()
