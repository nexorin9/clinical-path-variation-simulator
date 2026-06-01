"""Pytest 配置和共享 fixtures"""

import sys
from pathlib import Path

import pytest

# 确保 src 目录在路径中
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))


@pytest.fixture
def sample_path_yaml():
    """示例路径 YAML 数据"""
    return {
        "id": "AMI_CP_001",
        "name": "急性心肌梗死临床路径",
        "disease_code": "I21.0",
        "disease_name": "急性心肌梗死",
        "version": "1.0",
        "phases": [
            {
                "name": "诊断阶段",
                "phase_type": "diagnosis",
                "start_day": 0,
                "end_day": 1,
                "description": "入院后检查与诊断",
                "operations": [
                    {
                        "code": "ECG",
                        "name": "心电图",
                        "operation_type": "examination",
                        "required": True,
                        "min_day": 0,
                        "max_day": 0,
                    },
                    {
                        "code": "CARDIAC_BIO",
                        "name": "心肌标志物",
                        "operation_type": "lab_test",
                        "required": True,
                        "min_day": 0,
                        "max_day": 1,
                    },
                ],
            },
            {
                "name": "治疗阶段",
                "phase_type": "treatment",
                "start_day": 1,
                "end_day": 3,
                "description": "冠脉造影与PCI",
                "operations": [
                    {
                        "code": "CAG",
                        "name": "冠脉造影",
                        "operation_type": "examination",
                        "required": True,
                        "min_day": 1,
                        "max_day": 2,
                    },
                    {
                        "code": "PCI",
                        "name": "经皮冠状动脉介入治疗",
                        "operation_type": "surgery",
                        "required": True,
                        "min_day": 1,
                        "max_day": 3,
                    },
                ],
            },
            {
                "name": "出院评估",
                "phase_type": "discharge",
                "start_day": 7,
                "end_day": 7,
                "description": "出院前评估",
                "operations": [
                    {
                        "code": "DISCHARGE_ASSESS",
                        "name": "出院评估",
                        "operation_type": "assessment",
                        "required": True,
                        "min_day": 7,
                        "max_day": 7,
                    },
                ],
            },
        ],
    }


@pytest.fixture
def sample_trajectory_csv():
    """示例轨迹 CSV 数据（正常执行）"""
    return """patient_id,patient_name,age,gender,admission_date,discharge_date,path_id,path_name,event_id,operation_code,operation_name,event_type,planned_day,actual_day,event_time,status,department,performer,notes
P001,张三,65,M,2024-01-01,2024-01-08,AMI_CP_001,急性心肌梗死临床路径,E001,ECG,心电图,examination,0,0,2024-01-01 09:00:00,completed,心内科,李医生,
P001,张三,65,M,2024-01-01,2024-01-08,AMI_CP_001,急性心肌梗死临床路径,E002,CARDIAC_BIO,心肌标志物,lab_test,0,0,2024-01-01 10:00:00,completed,检验科,王技师,
P001,张三,65,M,2024-01-01,2024-01-08,AMI_CP_001,急性心肌梗死临床路径,E003,CAG,冠脉造影,examination,1,1,2024-01-02 09:00:00,completed,心内科,李医生,
P001,张三,65,M,2024-01-01,2024-01-08,AMI_CP_001,急性心肌梗死临床路径,E004,PCI,经皮冠状动脉介入治疗,surgery,2,2,2024-01-03 10:00:00,completed,心内科,李医生,
P001,张三,65,M,2024-01-01,2024-01-08,AMI_CP_001,急性心肌梗死临床路径,E005,DISCHARGE_ASSESS,出院评估,assessment,7,7,2024-01-08 09:00:00,completed,心内科,李医生,"""


@pytest.fixture
def sample_trajectory_csv_with_variation():
    """示例轨迹 CSV 数据（含变异：延迟冠脉造影）"""
    return """patient_id,patient_name,age,gender,admission_date,discharge_date,path_id,path_name,event_id,operation_code,operation_name,event_type,planned_day,actual_day,event_time,status,department,performer,notes
P002,李四,70,M,2024-01-01,2024-01-08,AMI_CP_001,急性心肌梗死临床路径,E001,ECG,心电图,examination,0,0,2024-01-01 09:00:00,completed,心内科,李医生,
P002,李四,70,M,2024-01-01,2024-01-08,AMI_CP_001,急性心肌梗死临床路径,E002,CARDIAC_BIO,心肌标志物,lab_test,0,0,2024-01-01 10:00:00,completed,检验科,王技师,
P002,李四,70,M,2024-01-01,2024-01-08,AMI_CP_001,急性心肌梗死临床路径,E003,CAG,冠脉造影,examination,1,3,2024-01-04 09:00:00,delayed,心内科,李医生,设备排程延迟,
P002,李四,70,M,2024-01-01,2024-01-08,AMI_CP_001,急性心肌梗死临床路径,E004,PCI,经皮冠状动脉介入治疗,surgery,2,4,2024-01-05 10:00:00,completed,心内科,李医生,
P002,李四,70,M,2024-01-01,2024-01-08,AMI_CP_001,急性心肌梗死临床路径,E005,DISCHARGE_ASSESS,出院评估,assessment,7,7,2024-01-08 09:00:00,completed,心内科,李医生,"""


@pytest.fixture
def sample_trajectory_csv_with_missing():
    """示例轨迹 CSV 数据（含变异：缺失出院评估）"""
    return """patient_id,patient_name,age,gender,admission_date,discharge_date,path_id,path_name,event_id,operation_code,operation_name,event_type,planned_day,actual_day,event_time,status,department,performer,notes
P003,王五,55,F,2024-01-01,2024-01-08,AMI_CP_001,急性心肌梗死临床路径,E001,ECG,心电图,examination,0,0,2024-01-01 09:00:00,completed,心内科,李医生,
P003,王五,55,F,2024-01-01,2024-01-08,AMI_CP_001,急性心肌梗死临床路径,E002,CARDIAC_BIO,心肌标志物,lab_test,0,0,2024-01-01 10:00:00,completed,检验科,王技师,
P003,王五,55,F,2024-01-01,2024-01-08,AMI_CP_001,急性心肌梗死临床路径,E003,CAG,冠脉造影,examination,1,1,2024-01-02 09:00:00,completed,心内科,李医生,
P003,王五,55,F,2024-01-01,2024-01-08,AMI_CP_001,急性心肌梗死临床路径,E004,PCI,经皮冠状动脉介入治疗,surgery,2,2,2024-01-03 10:00:00,completed,心内科,李医生,"""


@pytest.fixture
def temp_output_dir(tmp_path):
    """临时输出目录"""
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    return output_dir