"""操作编码标准化映射模块

实现自定义操作编码到标准临床路径编码的映射，
解决「HIS操作编码与路径模板编码不一致」问题。
"""

import yaml
from pathlib import Path
from typing import Optional


class CodeMapper:
    """操作编码映射器

    管理 HIS 操作编码到标准路径编码的映射。
    """

    def __init__(self):
        self._mappings: dict[str, dict[str, str]] = {}  # source_code -> {target_code, name, category}
        self._reverse_mappings: dict[str, str] = {}  # target_code -> source_code
        self._unmapped_codes: set[str] = set()

    @classmethod
    def from_yaml(cls, yaml_path: str | Path) -> "CodeMapper":
        """从 YAML 文件加载映射表

        Args:
            yaml_path: 配置文件路径

        Returns:
            CodeMapper 实例
        """
        yaml_path = Path(yaml_path)

        if not yaml_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {yaml_path}")

        try:
            with open(yaml_path, "r", encoding="utf-8") as f:
                yaml_data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ValueError(f"YAML 格式错误: {e}")

        mapper = cls()
        mapper._parse_yaml(yaml_data)
        return mapper

    def _parse_yaml(self, yaml_data: dict) -> None:
        """解析 YAML 数据

        Args:
            yaml_data: YAML 解析后的字典数据
        """
        mapping_rules = yaml_data.get("code_mappings", [])

        for rule in mapping_rules:
            source_code = rule.get("source_code", "")
            target_code = rule.get("target_code", "")
            operation_name = rule.get("operation_name", "")
            category = rule.get("category", "")

            if source_code and target_code:
                self._mappings[source_code] = {
                    "target_code": target_code,
                    "operation_name": operation_name,
                    "category": category,
                }
                self._reverse_mappings[target_code] = source_code

    def map_code(self, source_code: str) -> Optional[str]:
        """将源编码映射到目标编码

        Args:
            source_code: HIS 操作编码

        Returns:
            标准路径编码，若无映射则返回 None
        """
        if source_code in self._mappings:
            return self._mappings[source_code]["target_code"]
        self._unmapped_codes.add(source_code)
        return None

    def get_mapping_info(self, source_code: str) -> Optional[dict]:
        """获取映射信息

        Args:
            source_code: HIS 操作编码

        Returns:
            映射信息字典（含 target_code, operation_name, category），若无则返回 None
        """
        return self._mappings.get(source_code)

    def reverse_map(self, target_code: str) -> Optional[str]:
        """反向映射：从标准编码到源编码

        Args:
            target_code: 标准路径编码

        Returns:
            HIS 操作编码，若无映射则返回 None
        """
        return self._reverse_mappings.get(target_code)

    def is_mapped(self, source_code: str) -> bool:
        """检查编码是否有映射

        Args:
            source_code: HIS 操作编码

        Returns:
            是否有映射
        """
        return source_code in self._mappings

    def get_unmapped_codes(self) -> set[str]:
        """获取未映射的编码集合

        Returns:
            未映射的编码集合
        """
        return self._unmapped_codes.copy()

    def clear_unmapped_tracking(self) -> None:
        """清除未映射编码跟踪"""
        self._unmapped_codes.clear()

    def add_mapping(
        self,
        source_code: str,
        target_code: str,
        operation_name: str = "",
        category: str = ""
    ) -> None:
        """添加映射规则

        Args:
            source_code: 源编码（HIS 操作编码）
            target_code: 目标编码（标准路径编码）
            operation_name: 操作名称
            category: 分类
        """
        self._mappings[source_code] = {
            "target_code": target_code,
            "operation_name": operation_name,
            "category": category,
        }
        self._reverse_mappings[target_code] = source_code

    def remove_mapping(self, source_code: str) -> bool:
        """移除映射规则

        Args:
            source_code: 源编码

        Returns:
            是否成功移除
        """
        if source_code not in self._mappings:
            return False

        target_code = self._mappings[source_code]["target_code"]
        del self._mappings[source_code]
        if target_code in self._reverse_mappings:
            del self._reverse_mappings[target_code]
        return True

    def get_all_mappings(self) -> dict[str, dict]:
        """获取所有映射

        Returns:
            映射字典
        """
        return self._mappings.copy()


def map_trajectory_codes(
    trajectory_events: list[dict],
    mapper: CodeMapper,
    code_field: str = "operation_code"
) -> list[dict]:
    """批量映射轨迹事件中的操作编码

    Args:
        trajectory_events: 轨迹事件列表
        mapper: 编码映射器
        code_field: 操作编码字段名

    Returns:
        映射后的事件列表
    """
    mapped_events = []
    unmapped = set()

    for event in trajectory_events:
        new_event = event.copy()
        source_code = event.get(code_field, "")

        if source_code:
            mapped_code = mapper.map_code(source_code)
            if mapped_code:
                new_event[code_field] = mapped_code
            else:
                unmapped.add(source_code)

        mapped_events.append(new_event)

    return mapped_events


def create_default_mapping_yaml(output_path: str | Path) -> None:
    """创建默认映射表 YAML 文件

    Args:
        output_path: 输出文件路径
    """
    default_mapping = {
        "code_mappings": [
            {
                "source_code": "HIS_ECG_001",
                "target_code": "ECG",
                "operation_name": "心电图",
                "category": "examination",
            },
            {
                "source_code": "HIS_CAG_001",
                "target_code": "CAG",
                "operation_name": "冠状动脉造影",
                "category": "examination",
            },
            {
                "source_code": "HIS_PCI_001",
                "target_code": "PCI",
                "operation_name": "经皮冠状动脉介入治疗",
                "category": "treatment",
            },
        ],
        "usage": """
        使用说明：
        - source_code: HIS 系统中的原始操作编码
        - target_code: 标准临床路径模板中的操作编码
        - operation_name: 操作名称（用于日志和错误提示）
        - category: 操作分类（如 examination, lab_test, treatment 等）
        """,
    }

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        yaml.dump(default_mapping, f, allow_unicode=True, indent=2)


if __name__ == "__main__":
    # 简单测试
    print("Code Mapper module loaded successfully")