"""患者轨迹数据模型

定义 PatientTrajectory、TrajectoryEvent 等数据类，解析患者执行轨迹 CSV 文件。
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class EventType(Enum):
    """事件类型枚举"""
    EXAMINATION = "examination"      # 检查
    LAB_TEST = "lab_test"            # 检验
    TREATMENT = "treatment"          # 治疗
    NURSING = "nursing"              # 护理
    MEDICATION = "medication"        # 用药
    SURGERY = "surgery"              # 手术
    ASSESSMENT = "assessment"        # 评估
    EDUCATION = "education"          # 健康教育
    DISCHARGE = "discharge"         # 出院
    ADMISSION = "admission"          # 入院
    OTHER = "other"                  # 其他


class EventStatus(Enum):
    """事件状态枚举"""
    COMPLETED = "completed"         # 已完成
    SKIPPED = "skipped"              # 已跳过/未执行
    DELAYED = "delayed"              # 延迟执行
    CANCELLED = "cancelled"          # 已取消
    IN_PROGRESS = "in_progress"      # 执行中


@dataclass
class TrajectoryEvent:
    """患者轨迹中的单个事件"""
    patient_id: str                  # 患者ID
    event_id: str                    # 事件唯一标识
    operation_code: str               # 操作编码（对应路径模板中的编码）
    operation_name: str              # 操作名称
    event_type: EventType            # 事件类型
    planned_day: int                  # 计划执行日（路径开始后第N天）
    actual_day: int | None = None    # 实际执行日（None表示未执行）
    event_time: datetime | None = None  # 实际执行时间
    status: EventStatus = EventStatus.COMPLETED  # 执行状态
    department: str = ""              # 执行科室
    performer: str = ""               # 执行人
    notes: str = ""                   # 备注
    extra_data: dict[str, Any] = field(default_factory=dict)  # 额外数据

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "patient_id": self.patient_id,
            "event_id": self.event_id,
            "operation_code": self.operation_code,
            "operation_name": self.operation_name,
            "event_type": self.event_type.value,
            "planned_day": self.planned_day,
            "actual_day": self.actual_day,
            "event_time": self.event_time.isoformat() if self.event_time else None,
            "status": self.status.value,
            "department": self.department,
            "performer": self.performer,
            "notes": self.notes,
            "extra_data": self.extra_data,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "TrajectoryEvent":
        """从字典创建 TrajectoryEvent 对象"""
        event_type = data.get("event_type", "other")
        if isinstance(event_type, str):
            event_type = EventType(event_type)

        status = data.get("status", "completed")
        if isinstance(status, str):
            status = EventStatus(status)

        event_time = data.get("event_time")
        if event_time and isinstance(event_time, str):
            event_time = datetime.fromisoformat(event_time)

        return cls(
            patient_id=data["patient_id"],
            event_id=data["event_id"],
            operation_code=data["operation_code"],
            operation_name=data["operation_name"],
            event_type=event_type,
            planned_day=data.get("planned_day", 0),
            actual_day=data.get("actual_day"),
            event_time=event_time,
            status=status,
            department=data.get("department", ""),
            performer=data.get("performer", ""),
            notes=data.get("notes", ""),
            extra_data=data.get("extra_data", {}),
        )


@dataclass
class PatientTrajectory:
    """患者完整轨迹"""
    patient_id: str                  # 患者ID
    patient_name: str = ""            # 患者姓名
    age: int = 0                       # 年龄
    gender: str = ""                  # 性别
    admission_date: datetime | None = None  # 入院日期
    discharge_date: datetime | None = None  # 出院日期
    path_id: str = ""                  # 关联的路径ID
    path_name: str = ""               # 路径名称
    events: list[TrajectoryEvent] = field(default_factory=list)  # 事件列表
    metadata: dict[str, Any] = field(default_factory=dict)  # 元数据

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "patient_id": self.patient_id,
            "patient_name": self.patient_name,
            "age": self.age,
            "gender": self.gender,
            "admission_date": self.admission_date.isoformat() if self.admission_date else None,
            "discharge_date": self.discharge_date.isoformat() if self.discharge_date else None,
            "path_id": self.path_id,
            "path_name": self.path_name,
            "events": [e.to_dict() for e in self.events],
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PatientTrajectory":
        """从字典创建 PatientTrajectory 对象"""
        admission_date = data.get("admission_date")
        if admission_date and isinstance(admission_date, str):
            admission_date = datetime.fromisoformat(admission_date)

        discharge_date = data.get("discharge_date")
        if discharge_date and isinstance(discharge_date, str):
            discharge_date = datetime.fromisoformat(discharge_date)

        events = []
        for event_data in data.get("events", []):
            events.append(TrajectoryEvent.from_dict(event_data))

        return cls(
            patient_id=data["patient_id"],
            patient_name=data.get("patient_name", ""),
            age=data.get("age", 0),
            gender=data.get("gender", ""),
            admission_date=admission_date,
            discharge_date=discharge_date,
            path_id=data.get("path_id", ""),
            path_name=data.get("path_name", ""),
            events=events,
            metadata=data.get("metadata", {}),
        )

    def get_event_by_code(self, operation_code: str) -> list[TrajectoryEvent]:
        """根据操作编码获取事件列表"""
        return [e for e in self.events if e.operation_code == operation_code]

    def get_completed_events(self) -> list[TrajectoryEvent]:
        """获取已完成的事件"""
        return [e for e in self.events if e.status == EventStatus.COMPLETED]

    def get_skipped_events(self) -> list[TrajectoryEvent]:
        """获取跳过/未执行的事件"""
        return [e for e in self.events if e.status == EventStatus.SKIPPED]

    def get_delayed_events(self) -> list[TrajectoryEvent]:
        """获取延迟执行的事件"""
        return [e for e in self.events if e.status == EventStatus.DELAYED]


def parse_trajectory_csv(csv_content: str) -> list[PatientTrajectory]:
    """解析 CSV 内容为患者轨迹列表

    CSV 格式：
    patient_id,patient_name,age,gender,admission_date,discharge_date,path_id,path_name,event_id,operation_code,operation_name,event_type,planned_day,actual_day,event_time,status,department,performer,notes

    Args:
        csv_content: CSV 文件内容字符串

    Returns:
        PatientTrajectory 对象列表

    Raises:
        ValueError: 当 CSV 格式错误或缺少必填字段时
    """
    import csv
    import io

    if not csv_content.strip():
        raise ValueError("CSV 内容为空")

    reader = csv.DictReader(io.StringIO(csv_content))
    rows = list(reader)

    if not rows:
        raise ValueError("CSV 无数据行")

    # 必填字段检查
    required_fields = ["patient_id", "event_id", "operation_code"]
    for field_name in required_fields:
        if field_name not in rows[0]:
            raise ValueError(f"缺少必填字段: {field_name}")

    # 按患者 ID 分组
    patient_map: dict[str, dict] = {}

    for row in rows:
        patient_id = row.get("patient_id", "").strip()
        if not patient_id:
            raise ValueError("存在无患者ID的数据行")

        if patient_id not in patient_map:
            patient_map[patient_id] = {
                "patient_id": patient_id,
                "patient_name": row.get("patient_name", "").strip(),
                "age": _parse_int(row.get("age", "")),
                "gender": row.get("gender", "").strip(),
                "admission_date": _parse_datetime(row.get("admission_date", "")),
                "discharge_date": _parse_datetime(row.get("discharge_date", "")),
                "path_id": row.get("path_id", "").strip(),
                "path_name": row.get("path_name", "").strip(),
                "events": [],
            }

        # 解析事件
        event = _parse_event_row(row)
        patient_map[patient_id]["events"].append(event.to_dict())

    # 转换为对象列表
    trajectories = []
    for data in patient_map.values():
        trajectories.append(PatientTrajectory.from_dict(data))

    return trajectories


def _parse_event_row(row: dict) -> TrajectoryEvent:
    """解析单行事件数据"""
    event_type_str = row.get("event_type", "other").strip().lower()
    try:
        event_type = EventType(event_type_str)
    except ValueError:
        event_type = EventType.OTHER

    status_str = row.get("status", "completed").strip().lower()
    try:
        status = EventStatus(status_str)
    except ValueError:
        status = EventStatus.COMPLETED

    return TrajectoryEvent(
        patient_id=row.get("patient_id", "").strip(),
        event_id=row.get("event_id", "").strip(),
        operation_code=row.get("operation_code", "").strip(),
        operation_name=row.get("operation_name", "").strip(),
        event_type=event_type,
        planned_day=_parse_int(row.get("planned_day", "0")),
        actual_day=_parse_int(row.get("actual_day")),
        event_time=_parse_datetime(row.get("event_time", "")),
        status=status,
        department=row.get("department", "").strip(),
        performer=row.get("performer", "").strip(),
        notes=row.get("notes", "").strip(),
    )


def _parse_int(value: str) -> int | None:
    """解析整数，失败返回 None"""
    if not value or not value.strip():
        return None
    try:
        return int(value.strip())
    except ValueError:
        return None


def _parse_datetime(value: str) -> datetime | None:
    """解析日期时间，支持多种格式"""
    if not value or not value.strip():
        return None

    value = value.strip()

    # 尝试多种日期格式
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%Y/%m/%d %H:%M:%S",
        "%Y/%m/%d",
    ]

    for fmt in formats:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue

    return None


def serialize_trajectory(trajectory: PatientTrajectory) -> dict:
    """将 PatientTrajectory 对象序列化为字典"""
    return trajectory.to_dict()