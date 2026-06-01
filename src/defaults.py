"""配置默认值管理模块

定义所有配置默认值，并实现配置优先级：CLI参数 > 配置文件 > 默认值。

Usage:
    from defaults import DEFAULT_CONFIG, get_default, merge_config

    # 获取单个默认值
    tolerance = get_default("window_tolerance_days")

    # 合并配置（CLI > config > defaults）
    final_config = merge_config(cli_config, config_file, DEFAULT_CONFIG)
"""

from typing import Any, Optional


# =============================================================================
# 默认配置值定义
# =============================================================================

# 时间窗口相关默认值
DEFAULT_WINDOW_TOLERANCE_DAYS = 1
DEFAULT_CROSS_PHASE_TOLERANCE_DAYS = 2

# 操作类型特定容差（天）
DEFAULT_OPERATION_TOLERANCE = {
    "diagnostic": 2,      # 诊断检查类操作
    "lab_test": 1,        # 检验类操作
    "treatment": 0,       # 治疗类操作
    "surgery": 0,         # 手术类操作
    "discharge_assessment": 1,  # 出院评估类操作
}

# 严重程度阈值
DEFAULT_SEVERITY_THRESHOLDS = {
    "time_deviation_score": {
        "minor": 0.3,
        "moderate": 0.6,
        "severe": 0.8,
        "critical": 1.0,
    },
    "delay_days": {
        "minor": 1,
        "moderate": 3,
        "severe": 7,
        "critical": 7,
    },
    "missing_operation_penalty": {
        "critical_operation": 1.0,
        "important_operation": 0.7,
        "normal_operation": 0.4,
    },
}

# 变异类型权重
DEFAULT_VARIATION_TYPE_WEIGHTS = {
    "missing": 1.0,     # 缺失操作（最严重）
    "extra": 0.7,       # 额外操作
    "delayed": 0.5,     # 延迟操作
    "reordered": 0.3,   # 顺序调整
}

# 检测开关默认值
DEFAULT_DETECTION_OPTIONS = {
    "detect_missing": True,
    "detect_extra": True,
    "detect_delayed": True,
    "detect_reordered": True,
    "check_time_windows": True,
    "auto_severity_rating": True,
}

# 白名单操作（不参与变异检测）
DEFAULT_WHITELIST_OPERATIONS = [
    "ROUTINE_VITAL_SIGNS",      # 日常生命体征测量
    "NURSING_ASSESSMENT",       # 护理评估
    "MEAL_DELIVERY",            # 餐食配送
    "ROUTINE_MEDICATION",       # 常规用药（在医嘱范围内的）
    "EDUCATION",                # 健康教育
]

# 合理变异配置
DEFAULT_REASONABLE_VARIATIONS = {
    "comorbidity_related": [],    # 合并症相关操作
    "emergency_override": [],     # 急诊情况下的操作
    "patient_request": [],        # 患者主动要求
    "authorized_variation": [],    # 科室主任/主治医师授权的变更
}

# 输出格式默认值
DEFAULT_OUTPUT_FORMAT = "cli"
DEFAULT_OUTPUT_DIR = "./output"
DEFAULT_AUTO_MKDIR = True

# 日志默认值
DEFAULT_LOG_LEVEL = "INFO"
DEFAULT_LOG_DIR = "./logs"

# 详细程度默认值
DEFAULT_VERBOSE = False
DEFAULT_QUIET = False

# 批量处理默认值
DEFAULT_PARALLEL = False
DEFAULT_PARALLEL_WORKERS = 4
DEFAULT_MEMORY_LIMIT_MB = 1024  # 1GB

# 语言默认值
DEFAULT_LANGUAGE = "zh"


# =============================================================================
# 默认配置字典（完整配置）
# =============================================================================

DEFAULT_CONFIG = {
    # 时间窗口配置
    "window_tolerance_days": DEFAULT_WINDOW_TOLERANCE_DAYS,
    "cross_phase_tolerance_days": DEFAULT_CROSS_PHASE_TOLERANCE_DAYS,
    "operation_tolerance": DEFAULT_OPERATION_TOLERANCE.copy(),

    # 严重程度阈值
    "severity_thresholds": DEFAULT_SEVERITY_THRESHOLDS.copy(),

    # 变异类型权重
    "variation_type_weights": DEFAULT_VARIATION_TYPE_WEIGHTS.copy(),

    # 检测开关
    "detection_options": DEFAULT_DETECTION_OPTIONS.copy(),

    # 白名单
    "whitelist_operations": DEFAULT_WHITELIST_OPERATIONS.copy(),

    # 合理变异
    "reasonable_variations": DEFAULT_REASONABLE_VARIATIONS.copy(),

    # 输出配置
    "output_format": DEFAULT_OUTPUT_FORMAT,
    "output_dir": DEFAULT_OUTPUT_DIR,
    "auto_mkdir": DEFAULT_AUTO_MKDIR,

    # 日志配置
    "log_level": DEFAULT_LOG_LEVEL,
    "log_dir": DEFAULT_LOG_DIR,

    # 详细程度
    "verbose": DEFAULT_VERBOSE,
    "quiet": DEFAULT_QUIET,

    # 批量处理
    "parallel": DEFAULT_PARALLEL,
    "parallel_workers": DEFAULT_PARALLEL_WORKERS,
    "memory_limit_mb": DEFAULT_MEMORY_LIMIT_MB,

    # 语言
    "language": DEFAULT_LANGUAGE,
}


# =============================================================================
# 配置访问函数
# =============================================================================

def get_default(key: str) -> Any:
    """获取单个配置默认值

    Args:
        key: 配置键名

    Returns:
        配置值，若键不存在则返回 None

    Example:
        >>> get_default("window_tolerance_days")
        1
        >>> get_default("nonexistent_key") is None
        True
    """
    return DEFAULT_CONFIG.get(key)


def get_nested_default(key_path: str, default: Any = None) -> Any:
    """获取嵌套配置默认值

    Args:
        key_path: 配置键路径，用 '/' 分隔（如 "severity_thresholds/delay_days/minor"）
        default: 默认值（当键不存在时返回）

    Returns:
        配置值

    Example:
        >>> get_nested_default("severity_thresholds/delay_days/minor")
        1
        >>> get_nested_default("nonexistent/path", default=0)
        0
    """
    keys = key_path.split("/")
    value = DEFAULT_CONFIG

    for key in keys:
        if isinstance(value, dict):
            value = value.get(key)
            if value is None:
                return default
        else:
            return default

    return value if value is not None else default


def set_default(key: str, value: Any) -> None:
    """设置单个配置默认值（仅影响运行时 DEFAULT_CONFIG）

    注意：此函数修改的是运行时的默认配置，不影响已导入的模块。

    Args:
        key: 配置键名
        value: 配置值

    Example:
        >>> set_default("window_tolerance_days", 2)
        >>> get_default("window_tolerance_days")
        2
    """
    DEFAULT_CONFIG[key] = value


def reset_defaults() -> None:
    """重置所有配置为默认值"""
    global DEFAULT_CONFIG
    DEFAULT_CONFIG = {
        "window_tolerance_days": DEFAULT_WINDOW_TOLERANCE_DAYS,
        "cross_phase_tolerance_days": DEFAULT_CROSS_PHASE_TOLERANCE_DAYS,
        "operation_tolerance": DEFAULT_OPERATION_TOLERANCE.copy(),
        "severity_thresholds": DEFAULT_SEVERITY_THRESHOLDS.copy(),
        "variation_type_weights": DEFAULT_VARIATION_TYPE_WEIGHTS.copy(),
        "detection_options": DEFAULT_DETECTION_OPTIONS.copy(),
        "whitelist_operations": DEFAULT_WHITELIST_OPERATIONS.copy(),
        "reasonable_variations": DEFAULT_REASONABLE_VARIATIONS.copy(),
        "output_format": DEFAULT_OUTPUT_FORMAT,
        "output_dir": DEFAULT_OUTPUT_DIR,
        "auto_mkdir": DEFAULT_AUTO_MKDIR,
        "log_level": DEFAULT_LOG_LEVEL,
        "log_dir": DEFAULT_LOG_DIR,
        "verbose": DEFAULT_VERBOSE,
        "quiet": DEFAULT_QUIET,
        "parallel": DEFAULT_PARALLEL,
        "parallel_workers": DEFAULT_PARALLEL_WORKERS,
        "memory_limit_mb": DEFAULT_MEMORY_LIMIT_MB,
        "language": DEFAULT_LANGUAGE,
    }


# =============================================================================
# 配置合并函数
# =============================================================================

def merge_config(
    cli_config: Optional[dict[str, Any]] = None,
    config_file: Optional[dict[str, Any]] = None,
    defaults: Optional[dict[str, Any]] = None
) -> dict[str, Any]:
    """合并配置，实现优先级：CLI > 配置文件 > 默认值

    配置合并采用浅合并，嵌套字典会被整体替换而非递归合并。

    Args:
        cli_config: CLI 传入的配置字典
        config_file: 从配置文件加载的配置字典
        defaults: 默认配置字典（若为 None，则使用 DEFAULT_CONFIG）

    Returns:
        合并后的配置字典

    Example:
        >>> defaults = {"window_tolerance_days": 1, "output_format": "cli"}
        >>> config_file = {"output_format": "csv", "output_dir": "./out"}
        >>> cli = {"window_tolerance_days": 3}
        >>> result = merge_config(cli, config_file, defaults)
        >>> result["window_tolerance_days"]
        3
        >>> result["output_format"]
        'csv'
        >>> result["output_dir"]
        './out'
    """
    if defaults is None:
        defaults = DEFAULT_CONFIG.copy()
    else:
        defaults = defaults.copy()

    if config_file is None:
        config_file = {}

    if cli_config is None:
        cli_config = {}

    # 从默认配置开始
    result = defaults.copy()

    # 配置文件覆盖默认
    for key, value in config_file.items():
        if value is not None:
            result[key] = value

    # CLI 配置覆盖文件
    for key, value in cli_config.items():
        if value is not None:
            result[key] = value

    return result


def merge_nested_config(
    base: dict[str, Any],
    override: dict[str, Any]
) -> dict[str, Any]:
    """递归合并嵌套配置字典

    与 merge_config 不同，此函数会递归合并嵌套的字典。

    Args:
        base: 基础配置字典
        override: 要覆盖的配置字典

    Returns:
        合并后的配置字典

    Example:
        >>> base = {"a": 1, "b": {"c": 2, "d": 3}}
        >>> override = {"b": {"c": 10}, "e": 4}
        >>> result = merge_nested_config(base, override)
        >>> result == {"a": 1, "b": {"c": 10, "d": 3}, "e": 4}
        True
    """
    result = base.copy()

    for key, value in override.items():
        if isinstance(value, dict) and key in result and isinstance(result[key], dict):
            result[key] = merge_nested_config(result[key], value)
        else:
            result[key] = value

    return result


# =============================================================================
# 配置验证函数
# =============================================================================

def validate_config(config: dict[str, Any]) -> tuple[bool, list[str]]:
    """验证配置值的合法性

    Args:
        config: 配置字典

    Returns:
        (是否有效, 错误信息列表)

    Example:
        >>> valid, errors = validate_config({"window_tolerance_days": -1})
        >>> valid
        False
        >>> "window_tolerance_days 必须 >= 0" in errors[0]
        True
    """
    errors = []

    # 时间窗口容差必须 >= 0
    if "window_tolerance_days" in config:
        value = config["window_tolerance_days"]
        if not isinstance(value, int) or value < 0:
            errors.append("window_tolerance_days 必须为非负整数")

    # 跨阶段容差必须 >= 0
    if "cross_phase_tolerance_days" in config:
        value = config["cross_phase_tolerance_days"]
        if not isinstance(value, int) or value < 0:
            errors.append("cross_phase_tolerance_days 必须为非负整数")

    # 输出格式必须是有效选项
    valid_output_formats = {"cli", "csv", "html", "all"}
    if "output_format" in config:
        if config["output_format"] not in valid_output_formats:
            errors.append(f"output_format 必须是 {valid_output_formats} 之一")

    # 日志级别必须是有效选项
    valid_log_levels = {"DEBUG", "INFO", "WARNING", "ERROR"}
    if "log_level" in config:
        if config["log_level"] not in valid_log_levels:
            errors.append(f"log_level 必须是 {valid_log_levels} 之一")

    # 语言必须是有效选项
    valid_languages = {"zh", "en"}
    if "language" in config:
        if config["language"] not in valid_languages:
            errors.append(f"language 必须是 {valid_languages} 之一")

    # 并行工作数必须 >= 1
    if "parallel_workers" in config:
        value = config["parallel_workers"]
        if not isinstance(value, int) or value < 1:
            errors.append("parallel_workers 必须为 >= 1 的整数")

    # 内存限制必须 >= 1
    if "memory_limit_mb" in config:
        value = config["memory_limit_mb"]
        if not isinstance(value, (int, float)) or value < 1:
            errors.append("memory_limit_mb 必须为 >= 1 的数值")

    return len(errors) == 0, errors


# =============================================================================
# 配置描述文档
# =============================================================================

CONFIG_DESCRIPTIONS = {
    # 时间窗口配置
    "window_tolerance_days": "默认时间窗口容差（天）",
    "cross_phase_tolerance_days": "跨阶段时间容差（天）",
    "operation_tolerance": "各操作类型的特定容差（天）",

    # 严重程度阈值
    "severity_thresholds": "变异严重程度评分阈值配置",
    "time_deviation_score": "时间偏差评分阈值（minor/moderate/severe/critical）",
    "delay_days": "延迟天数阈值（minor/moderate/severe/critical）",
    "missing_operation_penalty": "缺失操作惩罚权重",

    # 变异类型权重
    "variation_type_weights": "不同变异类型的严重程度权重",

    # 检测开关
    "detection_options": "各类变异检测的开关配置",

    # 白名单
    "whitelist_operations": "不参与变异检测的白名单操作列表",

    # 合理变异
    "reasonable_variations": "合理变异的判定规则配置",

    # 输出配置
    "output_format": "输出格式：cli/csv/html/all",
    "output_dir": "输出目录路径",
    "auto_mkdir": "是否自动创建输出目录",

    # 日志配置
    "log_level": "日志级别：DEBUG/INFO/WARNING/ERROR",
    "log_dir": "日志文件目录",

    # 详细程度
    "verbose": "详细输出模式",
    "quiet": "静默模式",

    # 批量处理
    "parallel": "是否启用并行处理",
    "parallel_workers": "并行工作进程数",
    "memory_limit_mb": "内存限制（MB）",

    # 语言
    "language": "界面语言：zh/en",
}


def get_config_description(key: str) -> Optional[str]:
    """获取配置项的描述文档

    Args:
        key: 配置键名

    Returns:
        配置描述，若不存在则返回 None
    """
    return CONFIG_DESCRIPTIONS.get(key)