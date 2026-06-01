"""路径配置管理模块

管理路径模板的加载、切换和自定义配置。
"""

import os
from pathlib import Path
from typing import Optional, Any

import yaml

from path_model import ClinicalPath, parse_path_definition


class ConfigValidationError(Exception):
    """配置校验异常"""
    pass


class VariationRulesConfig:
    """变异规则配置类

    管理变异检测规则的配置参数。
    """

    def __init__(self):
        self.time_windows: dict[str, Any] = {}
        self.reasonable_variations: dict[str, list] = {}
        self.severity_thresholds: dict[str, Any] = {}
        self.variation_type_weights: dict[str, float] = {}
        self.detection_options: dict[str, bool] = {}
        self.whitelist_operations: list[str] = []

    @classmethod
    def from_yaml(cls, yaml_path: str | Path) -> "VariationRulesConfig":
        """从 YAML 文件加载配置

        Args:
            yaml_path: 配置文件路径

        Returns:
            VariationRulesConfig 实例

        Raises:
            FileNotFoundError: 配置文件不存在
            ConfigValidationError: YAML格式错误或必填字段缺失
        """
        yaml_path = Path(yaml_path)

        if not yaml_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {yaml_path}")

        try:
            with open(yaml_path, "r", encoding="utf-8") as f:
                yaml_data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ConfigValidationError(f"YAML 格式错误: {e}")

        if yaml_data is None:
            raise ConfigValidationError("YAML 文件为空")

        config = cls()
        config._parse_yaml(yaml_data)
        return config

    def _parse_yaml(self, yaml_data: dict) -> None:
        """解析 YAML 数据

        Args:
            yaml_data: YAML 解析后的字典数据
        """
        # 时间窗口容差配置
        if "time_windows" in yaml_data:
            tw = yaml_data["time_windows"]
            self.time_windows = {
                "default_tolerance_days": tw.get("default_tolerance_days", 1),
                "operation_tolerance": tw.get("operation_tolerance", {}),
                "cross_phase_tolerance_days": tw.get("cross_phase_tolerance_days", 2),
            }

        # 合理变异配置
        if "reasonable_variations" in yaml_data:
            self.reasonable_variations = yaml_data["reasonable_variations"]

        # 严重程度阈值
        if "severity_thresholds" in yaml_data:
            self.severity_thresholds = yaml_data["severity_thresholds"]

        # 变异类型权重
        if "variation_type_weights" in yaml_data:
            self.variation_type_weights = yaml_data["variation_type_weights"]

        # 检测开关
        if "detection_options" in yaml_data:
            self.detection_options = yaml_data["detection_options"]

        # 白名单操作
        if "whitelist_operations" in yaml_data:
            self.whitelist_operations = yaml_data["whitelist_operations"]

    def get_operation_tolerance(self, operation_type: str) -> int:
        """获取特定操作类型的时间容差

        Args:
            operation_type: 操作类型（如 diagnostic, lab_test, treatment 等）

        Returns:
            允许的容差天数
        """
        op_tolerance = self.time_windows.get("operation_tolerance", {})
        return op_tolerance.get(operation_type, self.time_windows.get("default_tolerance_days", 1))

    def get_default_tolerance(self) -> int:
        """获取默认时间容差

        Returns:
            默认容差天数
        """
        return self.time_windows.get("default_tolerance_days", 1)

    def get_cross_phase_tolerance(self) -> int:
        """获取跨阶段时间容差

        Returns:
            跨阶段容差天数
        """
        return self.time_windows.get("cross_phase_tolerance_days", 2)

    def is_whitelisted(self, operation_code: str) -> bool:
        """检查操作是否在白名单中

        Args:
            operation_code: 操作编码

        Returns:
            是否在白名单中
        """
        return operation_code in self.whitelist_operations

    def is_detection_enabled(self, detection_type: str) -> bool:
        """检查检测类型是否启用

        Args:
            detection_type: 检测类型（如 detect_missing, detect_extra 等）

        Returns:
            是否启用
        """
        return self.detection_options.get(detection_type, True)

    def get_variation_weight(self, variation_type: str) -> float:
        """获取变异类型权重

        Args:
            variation_type: 变异类型

        Returns:
            权重值
        """
        return self.variation_type_weights.get(variation_type, 0.5)

    def get_severity_threshold(self, severity_level: str) -> float:
        """获取严重程度阈值

        Args:
            severity_level: 严重级别（minor, moderate, severe, critical）

        Returns:
            阈值分数
        """
        time_score = self.severity_thresholds.get("time_deviation_score", {})
        return time_score.get(severity_level, 0.5)

    def get_delay_threshold(self, severity_level: str) -> int:
        """获取延迟天数阈值

        Args:
            severity_level: 严重级别

        Returns:
            天数阈值
        """
        delay_days = self.severity_thresholds.get("delay_days", {})
        return delay_days.get(severity_level, 1)

    def load_reasonable_variations_config(self, yaml_path: str | Path) -> "ReasonableVariationMatcher":
        """加载合理变异配置

        Args:
            yaml_path: 配置文件路径

        Returns:
            ReasonableVariationMatcher 实例
        """
        return ReasonableVariationMatcher.from_yaml(yaml_path)


class ReasonableVariationMatcher:
    """合理变异匹配器

    根据患者特征匹配合理变异规则。
    """

    def __init__(self):
        self.rules: list[dict] = []
        self.patient_characteristics: list[dict] = []
        self.match_priority: list[tuple[str, int]] = []

    @classmethod
    def from_yaml(cls, yaml_path: str | Path) -> "ReasonableVariationMatcher":
        """从 YAML 文件加载配置

        Args:
            yaml_path: 配置文件路径

        Returns:
            ReasonableVariationMatcher 实例
        """
        yaml_path = Path(yaml_path)

        if not yaml_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {yaml_path}")

        try:
            with open(yaml_path, "r", encoding="utf-8") as f:
                yaml_data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ConfigValidationError(f"YAML 格式错误: {e}")

        if yaml_data is None:
            raise ConfigValidationError("YAML 文件为空")

        matcher = cls()
        matcher._parse_yaml(yaml_data)
        return matcher

    def _parse_yaml(self, yaml_data: dict) -> None:
        """解析 YAML 数据

        Args:
            yaml_data: YAML 解析后的字典数据
        """
        # 解析规则
        rules_config = yaml_data.get("reasonable_variation_rules", {})

        # 合并症规则
        for rule in rules_config.get("comorbidity_rules", []):
            self.rules.append({
                "type": "comorbidity",
                "operation_code": rule.get("operation_code", ""),
                "condition_type": rule.get("condition_type", "comorbidity"),
                "condition_value": rule.get("condition_value", ""),
                "description": rule.get("description", ""),
                "severity_override": rule.get("severity_override", "reasonable"),
            })

        # 急诊规则
        for rule in rules_config.get("emergency_rules", []):
            self.rules.append({
                "type": "emergency",
                "operation_code": rule.get("operation_code", ""),
                "condition_type": rule.get("condition_type", "emergency"),
                "condition_value": rule.get("condition_value", ""),
                "description": rule.get("description", ""),
                "severity_override": rule.get("severity_override", "reasonable"),
            })

        # 患者主动要求规则
        for rule in rules_config.get("patient_request_rules", []):
            self.rules.append({
                "type": "patient_request",
                "operation_code": rule.get("operation_code", ""),
                "condition_type": rule.get("condition_type", "patient_consent"),
                "condition_value": rule.get("condition_value", ""),
                "description": rule.get("description", ""),
                "severity_override": rule.get("severity_override", "reasonable"),
            })

        # 年龄规则
        for rule in rules_config.get("age_rules", []):
            self.rules.append({
                "type": "age",
                "operation_code": rule.get("operation_code", ""),
                "condition_type": rule.get("condition_type", "age"),
                "condition_value": rule.get("condition_value", ""),
                "description": rule.get("description", ""),
                "severity_override": rule.get("severity_override", "reasonable"),
            })

        # 患者特征
        self.patient_characteristics = yaml_data.get("patient_characteristics", [])

        # 匹配优先级
        priority_config = yaml_data.get("match_priority", [])
        self.match_priority = [
            (p.get("rule_type", ""), p.get("priority", 999))
            for p in priority_config
        ]
        self.match_priority.sort(key=lambda x: x[1])

    def match_rule(
        self,
        operation_code: str,
        patient_features: dict[str, str | int | float]
    ) -> tuple[bool, str, str]:
        """检查操作是否匹配合理变异规则

        Args:
            operation_code: 操作编码
            patient_features: 患者特征字典

        Returns:
            (是否匹配, 匹配描述, 严重程度覆盖)
        """
        for rule_type, priority in self.match_priority:
            for rule in self.rules:
                if rule["type"] != rule_type:
                    continue
                if rule["operation_code"] != operation_code:
                    continue

                # 检查条件是否满足
                condition_type = rule.get("condition_type", "")
                condition_value = rule.get("condition_value", "")

                if self._check_condition(condition_type, condition_value, patient_features):
                    return True, rule.get("description", ""), rule.get("severity_override", "reasonable")

        return False, "", ""

    def _check_condition(
        self,
        condition_type: str,
        condition_value: str,
        patient_features: dict[str, str | int | float]
    ) -> bool:
        """检查条件是否满足

        Args:
            condition_type: 条件类型
            condition_value: 条件值
            patient_features: 患者特征

        Returns:
            是否满足条件
        """
        if condition_type == "comorbidity":
            # 检查患者是否有该合并症
            comorbidity = patient_features.get("comorbidity", [])
            if isinstance(comorbidity, str):
                comorbidity = [comorbidity]
            return condition_value in comorbidity

        elif condition_type == "emergency":
            return patient_features.get("emergency", False) == (condition_value == "true")

        elif condition_type == "patient_consent":
            return patient_features.get("patient_consent", False) == (condition_value == "true")

        elif condition_type == "age":
            # 解析年龄条件，如 "gte_80" 表示 >= 80
            patient_age = patient_features.get("age", 0)
            if condition_value.startswith("gte_"):
                threshold = int(condition_value[4:])
                return patient_age >= threshold
            elif condition_value.startswith("lt_"):
                threshold = int(condition_value[3:])
                return patient_age < threshold
            elif condition_value.startswith("lte_"):
                threshold = int(condition_value[4:])
                return patient_age <= threshold
            elif condition_value.startswith("gt_"):
                threshold = int(condition_value[3:])
                return patient_age > threshold

        return False


class ConfigHotReloader:
    """配置文件热重载器

    支持在不重启程序的情况下加载新配置。
    """

    def __init__(self, config_path: str | Path, loader_func, poll_interval: float = 5.0):
        """初始化热重载器

        Args:
            config_path: 配置文件路径
            loader_func: 配置加载函数
            poll_interval: 轮询间隔（秒）
        """
        self.config_path = Path(config_path)
        self.loader_func = loader_func
        self.poll_interval = poll_interval
        self._last_mtime: float = 0
        self._current_config: Any = None
        self._running = False

    def start(self) -> Any:
        """启动热重载并返回初始配置

        Returns:
            初始配置对象
        """
        self._update_mtime()
        self._current_config = self.reload()
        return self._current_config

    def _update_mtime(self) -> None:
        """更新最后修改时间"""
        if self.config_path.exists():
            self._last_mtime = self.config_path.stat().st_mtime

    def check_for_reload(self) -> bool:
        """检查是否需要重载

        Returns:
            是否需要重载
        """
        if not self.config_path.exists():
            return False

        current_mtime = self.config_path.stat().st_mtime
        return current_mtime > self._last_mtime

    def reload(self) -> Any:
        """执行热重载

        Returns:
            新配置对象
        """
        if not self.config_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {self.config_path}")

        try:
            new_config = self.loader_func(self.config_path)
            self._current_config = new_config
            self._update_mtime()
            return new_config
        except Exception as e:
            # 加载失败时保留旧配置
            return self._current_config

    def get_current_config(self) -> Any:
        """获取当前配置

        Returns:
            当前配置对象
        """
        return self._current_config

    def get_config_diff(self, old_config: Any, new_config: Any) -> dict[str, Any]:
        """比较两个配置的差异

        Args:
            old_config: 旧配置
            new_config: 新配置

        Returns:
            配置差异字典
        """
        diff = {}

        if not hasattr(old_config, '__dict__') or not hasattr(new_config, '__dict__'):
            return diff

        old_dict = vars(old_config)
        new_dict = vars(new_config)

        for key in set(old_dict.keys()) | set(new_dict.keys()):
            old_val = old_dict.get(key)
            new_val = new_dict.get(key)
            if old_val != new_val:
                diff[key] = {"old": old_val, "new": new_val}

        return diff


class PathTemplateRegistry:
    """路径模板注册表

    管理已注册的临床路径模板，支持加载、切换和自定义配置。
    """

    def __init__(self):
        self._templates: dict[str, ClinicalPath] = {}
        self._template_sources: dict[str, str] = {}  # 记录模板来源（文件路径）

    def register_template(self, path_id: str, path: ClinicalPath, source: str = "") -> None:
        """注册路径模板

        Args:
            path_id: 路径唯一标识
            path: ClinicalPath 对象
            source: 模板来源（文件路径）
        """
        self._templates[path_id] = path
        if source:
            self._template_sources[path_id] = source

    def load_template(self, template_path: str | Path) -> ClinicalPath:
        """加载路径模板

        Args:
            template_path: 模板文件路径（YAML格式）

        Returns:
            ClinicalPath 对象

        Raises:
            FileNotFoundError: 模板文件不存在
            ConfigValidationError: YAML格式错误或必填字段缺失
        """
        template_path = Path(template_path)

        if not template_path.exists():
            raise FileNotFoundError(f"路径模板文件不存在: {template_path}")

        try:
            with open(template_path, "r", encoding="utf-8") as f:
                yaml_data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ConfigValidationError(f"YAML 格式错误: {e}")

        if yaml_data is None:
            raise ConfigValidationError("YAML 文件为空")

        # 校验必填字段
        self._validate_template_fields(yaml_data)

        # 解析路径定义
        path = parse_path_definition(yaml_data)

        # 注册到注册表
        self.register_template(path.id, path, source=str(template_path.resolve()))

        return path

    def _validate_template_fields(self, yaml_data: dict) -> None:
        """校验模板必填字段

        Args:
            yaml_data: YAML 解析后的字典数据

        Raises:
            ConfigValidationError: 必填字段缺失
        """
        required_fields = ["id", "name", "disease_code", "disease_name", "phases"]
        missing_fields = []

        for field in required_fields:
            if field not in yaml_data or not yaml_data[field]:
                missing_fields.append(field)

        if missing_fields:
            raise ConfigValidationError(f"缺少必填字段: {', '.join(missing_fields)}")

        # 校验 phases 是否为非空列表
        if not isinstance(yaml_data.get("phases"), list) or len(yaml_data["phases"]) == 0:
            raise ConfigValidationError("phases 必须是包含至少一个阶段的非空列表")

        # 校验每个阶段的必填字段
        for i, phase in enumerate(yaml_data["phases"]):
            phase_required = ["name", "phase_type", "start_day", "end_day"]
            for field in phase_required:
                if field not in phase:
                    raise ConfigValidationError(
                        f"阶段 {i+1} 缺少必填字段: {field}"
                    )

    def get_template(self, path_id: str) -> Optional[ClinicalPath]:
        """获取已注册的路径模板

        Args:
            path_id: 路径唯一标识

        Returns:
            ClinicalPath 对象，若不存在则返回 None
        """
        return self._templates.get(path_id)

    def list_templates(self) -> list[str]:
        """列出所有已注册的路径ID

        Returns:
            路径ID列表
        """
        return list(self._templates.keys())

    def get_template_source(self, path_id: str) -> Optional[str]:
        """获取模板来源

        Args:
            path_id: 路径唯一标识

        Returns:
            模板文件路径，若不存在则返回 None
        """
        return self._template_sources.get(path_id)

    def remove_template(self, path_id: str) -> bool:
        """移除已注册的路径模板

        Args:
            path_id: 路径唯一标识

        Returns:
            是否成功移除
        """
        if path_id in self._templates:
            del self._templates[path_id]
            if path_id in self._template_sources:
                del self._template_sources[path_id]
            return True
        return False

    def clear(self) -> None:
        """清空注册表"""
        self._templates.clear()
        self._template_sources.clear()


def load_custom_path_definition(
    yaml_content: str | dict,
    validate: bool = True
) -> ClinicalPath:
    """加载自定义路径定义

    用户可直接传入 YAML 字符串或字典格式的路径定义。

    Args:
        yaml_content: YAML 字符串或已解析的字典
        validate: 是否进行必填字段校验

    Returns:
        ClinicalPath 对象

    Raises:
        ConfigValidationError: YAML格式错误或必填字段缺失
    """
    if isinstance(yaml_content, str):
        try:
            yaml_data = yaml.safe_load(yaml_content)
        except yaml.YAMLError as e:
            raise ConfigValidationError(f"YAML 格式错误: {e}")

        if yaml_data is None:
            raise ConfigValidationError("YAML 内容为空")
    elif isinstance(yaml_content, dict):
        yaml_data = yaml_content
    else:
        raise ConfigValidationError("yaml_content 必须是 YAML 字符串或字典")

    if validate:
        registry = PathTemplateRegistry()
        registry._validate_template_fields(yaml_data)

    return parse_path_definition(yaml_data)


def load_path_templates_from_directory(
    directory: str | Path,
    pattern: str = "*.yaml"
) -> dict[str, ClinicalPath]:
    """从目录批量加载路径模板

    Args:
        directory: 模板目录路径
        pattern: 文件匹配模式

    Returns:
        路径ID到 ClinicalPath 的映射

    Raises:
        FileNotFoundError: 目录不存在
    """
    directory = Path(directory)

    if not directory.exists():
        raise FileNotFoundError(f"模板目录不存在: {directory}")

    if not directory.is_dir():
        raise ConfigValidationError(f"路径不是目录: {directory}")

    registry = PathTemplateRegistry()
    loaded_paths = {}

    for template_file in directory.glob(pattern):
        try:
            path = registry.load_template(template_file)
            loaded_paths[path.id] = path
        except ConfigValidationError as e:
            # 跳过无效模板，继续加载其他文件
            print(f"警告: 跳过无效模板 {template_file.name}: {e}")
            continue

    return loaded_paths