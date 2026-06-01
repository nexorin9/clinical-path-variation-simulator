"""路径模板验证工具测试"""

import sys
from pathlib import Path

import pytest
import yaml

# 确保 scripts 目录在路径中
scripts_path = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(scripts_path))

from validate_template import TemplateValidator


class TestTemplateValidator:
    """模板验证器单元测试"""

    def test_valid_template(self, sample_path_yaml):
        """测试有效模板"""
        validator = TemplateValidator(sample_path_yaml)
        assert validator.validate() is True
        assert len(validator.errors) == 0

    def test_missing_top_level_field(self, sample_path_yaml):
        """测试缺少顶层必填字段"""
        del sample_path_yaml["id"]
        validator = TemplateValidator(sample_path_yaml)
        assert validator.validate() is False
        assert any("id" in str(e) for e in validator.errors)

    def test_empty_phases(self, sample_path_yaml):
        """测试空 phases 列表"""
        sample_path_yaml["phases"] = []
        validator = TemplateValidator(sample_path_yaml)
        assert validator.validate() is False
        assert any("空" in str(e) for e in validator.errors)

    def test_phases_not_list(self, sample_path_yaml):
        """测试 phases 不是列表"""
        sample_path_yaml["phases"] = "not a list"
        validator = TemplateValidator(sample_path_yaml)
        assert validator.validate() is False
        assert any("列表" in str(e) for e in validator.errors)

    def test_missing_phase_required_field(self, sample_path_yaml):
        """测试缺少阶段必填字段"""
        del sample_path_yaml["phases"][0]["phase_type"]
        validator = TemplateValidator(sample_path_yaml)
        assert validator.validate() is False
        assert any("phase_type" in str(e) for e in validator.errors)

    def test_invalid_phase_type(self, sample_path_yaml):
        """测试无效阶段类型"""
        sample_path_yaml["phases"][0]["phase_type"] = "invalid_type"
        validator = TemplateValidator(sample_path_yaml)
        assert validator.validate() is False
        assert any("无效的阶段类型" in str(e) for e in validator.errors)

    def test_missing_operation_required_field(self, sample_path_yaml):
        """测试缺少操作必填字段"""
        del sample_path_yaml["phases"][0]["operations"][0]["code"]
        validator = TemplateValidator(sample_path_yaml)
        assert validator.validate() is False
        assert any("code" in str(e) for e in validator.errors)

    def test_invalid_operation_type(self, sample_path_yaml):
        """测试无效操作类型"""
        sample_path_yaml["phases"][0]["operations"][0]["operation_type"] = "invalid"
        validator = TemplateValidator(sample_path_yaml)
        assert validator.validate() is False
        assert any("无效的操作类型" in str(e) for e in validator.errors)

    def test_duplicate_operation_code(self, sample_path_yaml):
        """测试操作编码重复"""
        sample_path_yaml["phases"][0]["operations"].append(
            sample_path_yaml["phases"][0]["operations"][0].copy()
        )
        validator = TemplateValidator(sample_path_yaml)
        assert validator.validate() is False
        assert any("重复" in str(e) for e in validator.errors)

    def test_min_day_greater_than_max_day(self, sample_path_yaml):
        """测试 min_day > max_day"""
        sample_path_yaml["phases"][0]["operations"][0]["min_day"] = 5
        sample_path_yaml["phases"][0]["operations"][0]["max_day"] = 1
        validator = TemplateValidator(sample_path_yaml)
        assert validator.validate() is False
        assert any("min_day" in str(e) for e in validator.errors)

    def test_phase_start_greater_than_end(self, sample_path_yaml):
        """测试阶段 start_day > end_day"""
        sample_path_yaml["phases"][0]["start_day"] = 5
        sample_path_yaml["phases"][0]["end_day"] = 1
        validator = TemplateValidator(sample_path_yaml)
        assert validator.validate() is False
        assert any("开始天数" in str(e) for e in validator.errors)

    def test_phase_overlap(self, sample_path_yaml):
        """测试阶段天数重叠（超过1天）"""
        sample_path_yaml["phases"][0]["start_day"] = 0
        sample_path_yaml["phases"][0]["end_day"] = 5  # 阶段1 结束于第5天
        sample_path_yaml["phases"][1]["start_day"] = 3  # 阶段2 从第3天开始 - 重叠3天
        sample_path_yaml["phases"][1]["end_day"] = 7
        validator = TemplateValidator(sample_path_yaml)
        assert validator.validate() is False
        assert any("重叠" in str(e) for e in validator.errors)

    def test_day_fields_not_integer(self, sample_path_yaml):
        """测试日期字段不是整数"""
        sample_path_yaml["phases"][0]["start_day"] = "not an int"
        validator = TemplateValidator(sample_path_yaml)
        assert validator.validate() is False
        assert any("整数" in str(e) for e in validator.errors)


class TestValidateFile:
    """文件验证测试"""

    def test_validate_nonexistent_file(self, tmp_path):
        """测试验证不存在的文件"""
        from validate_template import validate_file

        result = validate_file(str(tmp_path / "nonexistent.yaml"))
        assert result is False

    def test_validate_empty_file(self, tmp_path):
        """测试验证空文件"""
        from validate_template import validate_file

        empty_file = tmp_path / "empty.yaml"
        empty_file.write_text("")
        result = validate_file(str(empty_file))
        assert result is False

    def test_validate_invalid_yaml(self, tmp_path):
        """测试验证无效 YAML"""
        from validate_template import validate_file

        invalid_file = tmp_path / "invalid.yaml"
        invalid_file.write_text("key: [unclosed bracket")
        result = validate_file(str(invalid_file))
        assert result is False

    def test_validate_valid_template_file(self, tmp_path, sample_path_yaml):
        """测试验证有效模板文件"""
        from validate_template import validate_file

        valid_file = tmp_path / "valid_template.yaml"
        with open(valid_file, "w", encoding="utf-8") as f:
            yaml.dump(sample_path_yaml, f)

        result = validate_file(str(valid_file), verbose=True)
        assert result is True
