"""操作编码映射模块单元测试"""

import pytest
from pathlib import Path

from code_mapper import (
    CodeMapper,
    map_trajectory_codes,
    create_default_mapping_yaml,
)


@pytest.fixture
def sample_mapping_yaml(tmp_path):
    """创建示例映射 YAML 文件"""
    yaml_content = """
code_mappings:
  - source_code: "HIS_ECG_001"
    target_code: "ECG"
    operation_name: "心电图"
    category: "examination"

  - source_code: "HIS_CAG_001"
    target_code: "CAG"
    operation_name: "冠状动脉造影"
    category: "examination"

  - source_code: "HIS_PCI_001"
    target_code: "PCI"
    operation_name: "经皮冠状动脉介入治疗"
    category: "treatment"
"""
    yaml_file = tmp_path / "mapping.yaml"
    yaml_file.write_text(yaml_content, encoding="utf-8")
    return yaml_file


class TestCodeMapper:
    """测试 CodeMapper 类"""

    def test_from_yaml(self, sample_mapping_yaml):
        """测试从 YAML 文件加载"""
        mapper = CodeMapper.from_yaml(sample_mapping_yaml)
        assert mapper.is_mapped("HIS_ECG_001")
        assert mapper.is_mapped("HIS_CAG_001")
        assert not mapper.is_mapped("UNKNOWN_CODE")

    def test_map_code(self, sample_mapping_yaml):
        """测试编码映射"""
        mapper = CodeMapper.from_yaml(sample_mapping_yaml)

        assert mapper.map_code("HIS_ECG_001") == "ECG"
        assert mapper.map_code("HIS_CAG_001") == "CAG"
        assert mapper.map_code("HIS_PCI_001") == "PCI"
        assert mapper.map_code("UNKNOWN") is None

    def test_get_mapping_info(self, sample_mapping_yaml):
        """测试获取映射信息"""
        mapper = CodeMapper.from_yaml(sample_mapping_yaml)

        info = mapper.get_mapping_info("HIS_ECG_001")
        assert info is not None
        assert info["target_code"] == "ECG"
        assert info["operation_name"] == "心电图"
        assert info["category"] == "examination"

        assert mapper.get_mapping_info("UNKNOWN") is None

    def test_reverse_map(self, sample_mapping_yaml):
        """测试反向映射"""
        mapper = CodeMapper.from_yaml(sample_mapping_yaml)

        assert mapper.reverse_map("ECG") == "HIS_ECG_001"
        assert mapper.reverse_map("CAG") == "HIS_CAG_001"
        assert mapper.reverse_map("UNKNOWN") is None

    def test_add_mapping(self):
        """测试添加映射"""
        mapper = CodeMapper()
        mapper.add_mapping("NEW_CODE", "TARGET_CODE", "新操作", "test")

        assert mapper.map_code("NEW_CODE") == "TARGET_CODE"
        assert mapper.reverse_map("TARGET_CODE") == "NEW_CODE"

    def test_remove_mapping(self):
        """测试移除映射"""
        mapper = CodeMapper()
        mapper.add_mapping("TEST_CODE", "TARGET", "测试", "test")

        assert mapper.is_mapped("TEST_CODE")
        assert mapper.remove_mapping("TEST_CODE") is True
        assert not mapper.is_mapped("TEST_CODE")

        # 移除不存在的映射
        assert mapper.remove_mapping("NONEXISTENT") is False

    def test_unmapped_codes_tracking(self, sample_mapping_yaml):
        """测试未映射编码跟踪"""
        mapper = CodeMapper.from_yaml(sample_mapping_yaml)

        # 映射已知的编码
        mapper.map_code("HIS_ECG_001")

        # 映射未知的编码
        mapper.map_code("UNKNOWN_CODE_1")
        mapper.map_code("UNKNOWN_CODE_2")

        unmapped = mapper.get_unmapped_codes()
        assert "UNKNOWN_CODE_1" in unmapped
        assert "UNKNOWN_CODE_2" in unmapped
        assert "HIS_ECG_001" not in unmapped

        # 清除跟踪
        mapper.clear_unmapped_tracking()
        assert len(mapper.get_unmapped_codes()) == 0

    def test_get_all_mappings(self, sample_mapping_yaml):
        """测试获取所有映射"""
        mapper = CodeMapper.from_yaml(sample_mapping_yaml)

        all_mappings = mapper.get_all_mappings()
        assert len(all_mappings) == 3
        assert "HIS_ECG_001" in all_mappings
        assert "HIS_CAG_001" in all_mappings
        assert "HIS_PCI_001" in all_mappings


class TestMapTrajectoryCodes:
    """测试批量映射函数"""

    def test_map_trajectory_codes(self, sample_mapping_yaml):
        """测试批量映射轨迹事件"""
        mapper = CodeMapper.from_yaml(sample_mapping_yaml)

        events = [
            {"event_id": "E1", "operation_code": "HIS_ECG_001", "operation_name": "心电图检查"},
            {"event_id": "E2", "operation_code": "HIS_CAG_001", "operation_name": "冠脉造影"},
            {"event_id": "E3", "operation_code": "UNKNOWN_CODE", "operation_name": "未知操作"},
        ]

        mapped = map_trajectory_codes(events, mapper)

        assert mapped[0]["operation_code"] == "ECG"
        assert mapped[1]["operation_code"] == "CAG"
        assert mapped[2]["operation_code"] == "UNKNOWN_CODE"  # 未映射，保留原值

    def test_map_trajectory_codes_custom_field(self, sample_mapping_yaml):
        """测试自定义编码字段"""
        mapper = CodeMapper.from_yaml(sample_mapping_yaml)

        events = [
            {"event_id": "E1", "his_code": "HIS_ECG_001", "name": "心电图"},
        ]

        mapped = map_trajectory_codes(events, mapper, code_field="his_code")

        assert mapped[0]["his_code"] == "ECG"


class TestCreateDefaultMappingYaml:
    """测试创建默认映射 YAML"""

    def test_create_default_mapping_yaml(self, tmp_path):
        """测试创建默认映射文件"""
        output_file = tmp_path / "default_mapping.yaml"
        create_default_mapping_yaml(output_file)

        assert output_file.exists()

        mapper = CodeMapper.from_yaml(output_file)
        assert mapper.is_mapped("HIS_ECG_001")
        assert mapper.map_code("HIS_ECG_001") == "ECG"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])