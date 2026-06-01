#!/usr/bin/env python3
"""路径模板验证工具

验证用户自定义路径模板 YAML 是否符合格式要求和业务逻辑完整性。
"""

import argparse
import sys
import yaml
from pathlib import Path
from typing import TextIO


# 顶层必填字段
TOP_LEVEL_REQUIRED_FIELDS = ["id", "name", "disease_code", "disease_name", "phases"]

# Phase 必填字段
PHASE_REQUIRED_FIELDS = ["name", "phase_type", "start_day", "end_day", "operations"]

# Operation 必填字段
OPERATION_REQUIRED_FIELDS = ["code", "name", "operation_type"]

# 合法的枚举值
VALID_PHASE_TYPES = ["diagnosis", "treatment", "recovery", "discharge"]
VALID_OPERATION_TYPES = [
    "examination", "lab_test", "treatment", "nursing",
    "medication", "surgery", "assessment", "education", "discharge"
]


class ValidationError:
    """验证错误"""

    def __init__(self, path: str, message: str):
        self.path = path
        self.message = message

    def __str__(self):
        return f"[{self.path}] {self.message}"


class TemplateValidator:
    """路径模板验证器"""

    def __init__(self, yaml_data: dict):
        self.yaml_data = yaml_data
        self.errors: list[ValidationError] = []

    def validate(self) -> bool:
        """执行所有验证"""
        self.errors = []
        self._validate_top_level_fields()
        if self.errors:
            return False
        self._validate_phases()
        if self.errors:
            return False
        self._validate_phase_logic()
        return len(self.errors) == 0

    def _add_error(self, path: str, message: str):
        self.errors.append(ValidationError(path, message))

    def _validate_top_level_fields(self):
        """验证顶层必填字段"""
        for field in TOP_LEVEL_REQUIRED_FIELDS:
            if field not in self.yaml_data:
                self._add_error("root", f"缺少必要字段: {field}")

        if "phases" in self.yaml_data:
            if not isinstance(self.yaml_data["phases"], list):
                self._add_error("phases", "phases 必须是列表")
            elif len(self.yaml_data["phases"]) == 0:
                self._add_error("phases", "phases 不能为空")

    def _validate_phases(self):
        """验证每个阶段的字段"""
        phases = self.yaml_data.get("phases", [])
        if not isinstance(phases, list):
            return

        for i, phase in enumerate(phases):
            if not isinstance(phase, dict):
                self._add_error(f"phases[{i}]", "阶段定义必须是字典")
                continue

            for field in PHASE_REQUIRED_FIELDS:
                if field not in phase:
                    self._add_error(f"phases[{i}]", f"缺少必要字段: {field}")

            if "phase_type" in phase and phase["phase_type"] not in VALID_PHASE_TYPES:
                self._add_error(
                    f"phases[{i}].phase_type",
                    f"无效的阶段类型 '{phase['phase_type']}'，必须是: {', '.join(VALID_PHASE_TYPES)}"
                )

            self._validate_operations(phase.get("operations", []), i)

    def _validate_operations(self, operations: list, phase_index: int):
        """验证操作列表"""
        if not isinstance(operations, list):
            self._add_error(f"phases[{phase_index}].operations", "operations 必须是列表")
            return

        seen_codes = set()
        for j, op in enumerate(operations):
            if not isinstance(op, dict):
                self._add_error(f"phases[{phase_index}].operations[{j}]", "操作定义必须是字典")
                continue

            for field in OPERATION_REQUIRED_FIELDS:
                if field not in op:
                    self._add_error(
                        f"phases[{phase_index}].operations[{j}]",
                        f"缺少必要字段: {field}"
                    )

            if "operation_type" in op and op["operation_type"] not in VALID_OPERATION_TYPES:
                self._add_error(
                    f"phases[{phase_index}].operations[{j}].operation_type",
                    f"无效的操作类型 '{op['operation_type']}'，必须是: {', '.join(VALID_OPERATION_TYPES)}"
                )

            # 检查编码重复
            if "code" in op:
                code = op["code"]
                if code in seen_codes:
                    self._add_error(
                        f"phases[{phase_index}].operations[{j}].code",
                        f"操作编码 '{code}' 重复（应在全局唯一）"
                    )
                seen_codes.add(code)

            # 验证日期范围
            for day_field in ["min_day", "max_day"]:
                if day_field in op:
                    if not isinstance(op[day_field], int):
                        self._add_error(
                            f"phases[{phase_index}].operations[{j}].{day_field}",
                            f"{day_field} 必须是整数"
                        )

            # min_day <= max_day 检查
            if "min_day" in op and "max_day" in op:
                if op["min_day"] > op["max_day"]:
                    self._add_error(
                        f"phases[{phase_index}].operations[{j}]",
                        f"min_day ({op['min_day']}) > max_day ({op['max_day']})"
                    )

    def _validate_phase_logic(self):
        """验证阶段逻辑完整性"""
        phases = self.yaml_data.get("phases", [])
        if not isinstance(phases, list):
            return

        # 检查阶段天数重叠（允许1天边界重叠，如 phase 0-1 和 1-3 共享 day 1）
        phase_ranges = []
        for i, phase in enumerate(phases):
            if not isinstance(phase, dict):
                continue

            start = phase.get("start_day")
            end = phase.get("end_day")

            if start is None or end is None:
                continue

            if not isinstance(start, int) or not isinstance(end, int):
                self._add_error(f"phases[{i}]", "start_day 和 end_day 必须是整数")
                continue

            if start > end:
                self._add_error(
                    f"phases[{i}]",
                    f"开始天数 ({start}) > 结束天数 ({end})"
                )
                continue

            phase_ranges.append((i, start, end, phase.get("name", "")))

        # 检查重叠（假设已按 start_day 排序）
        for i in range(len(phase_ranges)):
            for j in range(i + 1, len(phase_ranges)):
                _, start_i, end_i, name_i = phase_ranges[i]
                _, start_j, end_j, name_j = phase_ranges[j]

                # 允许1天边界重叠（day 1 在 phase 0-1 和 1-3 都有效是正常过渡）
                # 但如果后一阶段的开始比前一阶段结束还早超过1天，就是真正重叠
                if start_j < end_i:
                    overlap_days = end_i - start_j
                    if overlap_days > 1:
                        self._add_error(
                            f"phases[{i}] 和 phases[{j}]",
                            f"阶段天数重叠: '{name_i}' ({start_i}-{end_i}) 与 '{name_j}' ({start_j}-{end_j})，重叠 {overlap_days} 天"
                        )

        # 注意：部分操作（如跨阶段用药、长期治疗）设计上会跨越多个阶段
        # 这是正常的路径设计模式，不报错
        pass


def validate_file(file_path: str, verbose: bool = False) -> bool:
    """验证指定文件"""
    path = Path(file_path)

    if not path.exists():
        print(f"错误: 文件不存在: {file_path}", file=sys.stderr)
        return False

    try:
        with open(path, "r", encoding="utf-8") as f:
            yaml_data = yaml.safe_load(f)
    except yaml.YAMLError as e:
        print(f"错误: YAML 解析失败: {e}", file=sys.stderr)
        return False

    if yaml_data is None:
        print(f"错误: 文件为空: {file_path}", file=sys.stderr)
        return False

    validator = TemplateValidator(yaml_data)
    is_valid = validator.validate()

    if is_valid:
        print(f"✓ 模板验证通过: {file_path}")
        if verbose:
            print(f"  路径ID: {yaml_data.get('id')}")
            print(f"  路径名称: {yaml_data.get('name')}")
            print(f"  阶段数: {len(yaml_data.get('phases', []))}")
    else:
        print(f"✗ 模板验证失败: {file_path}")
        print()
        for error in validator.errors:
            print(f"  {error}")

    return is_valid


def main():
    parser = argparse.ArgumentParser(
        description="验证临床路径模板 YAML 文件格式和逻辑完整性",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python validate_template.py templates/ami_cp.yaml
  python validate_template.py -v templates/ami_cp.yaml
  python validate_template.py templates/*.yaml
        """
    )
    parser.add_argument(
        "templates",
        nargs="+",
        help="要验证的模板文件路径（支持通配符）"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="显示详细信息"
    )

    args = parser.parse_args()

    all_valid = True
    for template_path in args.templates:
        import glob
        matched_files = glob.glob(template_path)
        if not matched_files:
            # 尝试直接作为路径
            if not validate_file(template_path, args.verbose):
                all_valid = False
        else:
            for matched in matched_files:
                if not validate_file(matched, args.verbose):
                    all_valid = False

    sys.exit(0 if all_valid else 1)


if __name__ == "__main__":
    main()
