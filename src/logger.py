"""统一日志管理模块

提供标准化的日志管理，支持日志级别配置和日志文件输出。
支持结构化日志、日志文件按日期分割、全链路追踪。
"""

import logging
import sys
import json
from pathlib import Path
from typing import Optional, Any
from datetime import datetime
from functools import wraps


# 全局日志级别配置
LOG_LEVEL = logging.INFO
_LOGGERS: dict[str, logging.Logger] = {}
_TRACE_MODE = False
_STRUCTURED_LOGGING = False


def set_log_level(level: int | str) -> None:
    """设置全局日志级别

    Args:
        level: 日志级别（整数或字符串如 "DEBUG", "INFO", "WARNING", "ERROR"）
    """
    global LOG_LEVEL
    if isinstance(level, str):
        level = getattr(logging, level.upper(), logging.INFO)
    LOG_LEVEL = level

    # 更新所有已创建的logger的级别
    for logger in _LOGGERS.values():
        logger.setLevel(level)


def get_log_level() -> int:
    """获取当前全局日志级别

    Returns:
        日志级别（整数）
    """
    return LOG_LEVEL


def set_trace_mode(enabled: bool) -> None:
    """设置全链路追踪模式

    Args:
        enabled: 是否启用追踪模式
    """
    global _TRACE_MODE
    _TRACE_MODE = enabled
    if enabled:
        set_log_level(logging.DEBUG)


def is_trace_enabled() -> bool:
    """检查是否启用全链路追踪

    Returns:
        是否启用追踪
    """
    return _TRACE_MODE


def set_structured_logging(enabled: bool) -> None:
    """设置结构化日志模式

    Args:
        enabled: 是否启用结构化日志
    """
    global _STRUCTURED_LOGGING
    _STRUCTURED_LOGGING = enabled


def is_structured_logging_enabled() -> bool:
    """检查是否启用结构化日志

    Returns:
        是否启用结构化日志
    """
    return _STRUCTURED_LOGGING


class StructuredFormatter(logging.Formatter):
    """结构化日志格式化器

    将日志输出为 JSON 格式，便于第三方日志系统解析。
    """

    def __init__(self, include_trace: bool = False):
        super().__init__()
        self.include_trace = include_trace

    def format(self, record: logging.LogRecord) -> str:
        """格式化日志记录

        Args:
            record: 日志记录

        Returns:
            格式化的日志字符串
        """
        log_data = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # 添加异常信息
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # 添加额外字段
        if hasattr(record, "extra_data"):
            log_data.update(record.extra_data)

        # 添加追踪信息
        if self.include_trace and _TRACE_MODE:
            log_data["trace"] = True

        return json.dumps(log_data, ensure_ascii=False)


class DateRotationFileHandler(logging.FileHandler):
    """按日期分割的日志文件处理器

    每天生成一个新的日志文件，文件名包含日期。
    """

    def __init__(self, filename: str, when: str = "midnight", interval: int = 1):
        """初始化日志处理器

        Args:
            filename: 日志文件路径
            when: 何时分割（midnight 表示每天分割）
            interval: 分割间隔
        """
        self.when = when
        self.interval = interval
        self.base_filename = filename
        self.current_date = datetime.now().date()

        # 确保目录存在
        Path(filename).parent.mkdir(parents=True, exist_ok=True)

        super().__init__(filename, encoding="utf-8")

    def should_rotate(self) -> bool:
        """检查是否需要分割日志文件

        Returns:
            是否需要分割
        """
        if self.when == "midnight":
            return datetime.now().date() != self.current_date
        return False

    def emit(self, record: logging.LogRecord) -> None:
        """输出日志记录

        Args:
            record: 日志记录
        """
        if self.should_rotate():
            self.do_rotate()
        super().emit(record)

    def do_rotate(self) -> None:
        """执行日志文件分割"""
        self.current_date = datetime.now().date()

        # 关闭当前处理器
        self.close()

        # 生成新的文件名（带日期）
        timestamp = self.current_date.strftime("%Y%m%d")
        base_path = Path(self.base_filename)
        new_filename = base_path.parent / f"{base_path.stem}_{timestamp}{base_path.suffix}"

        # 更新文件名并重新打开
        self.baseFilename = str(new_filename)
        self.stream = None
        self._open()


def get_logger(
    name: str,
    log_file: Optional[str] = None,
    level: Optional[int] = None,
) -> logging.Logger:
    """获取日志记录器

    Args:
        name: 日志记录器名称（通常使用模块名）
        log_file: 日志文件路径（可选，若指定则同时输出到文件）
        level: 日志级别（可选，默认使用全局 LOG_LEVEL）

    Returns:
        配置好的 Logger 对象
    """
    # 如果指定了log_file且logger已存在，先移除它的handlers重新配置
    if name in _LOGGERS and log_file:
        old_logger = _LOGGERS[name]
        for handler in old_logger.handlers[:]:
            old_logger.removeHandler(handler)
        # 重新设置级别
        old_logger.setLevel(level if level is not None else LOG_LEVEL)

        # 添加新的文件处理器
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        if _STRUCTURED_LOGGING:
            formatter = StructuredFormatter(include_trace=_TRACE_MODE)
        else:
            formatter = logging.Formatter(
                fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )

        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        old_logger.addHandler(file_handler)
        return old_logger

    if name in _LOGGERS:
        return _LOGGERS[name]

    logger = logging.getLogger(name)
    logger.setLevel(level if level is not None else LOG_LEVEL)
    logger.propagate = False

    # 避免重复添加handler
    if logger.handlers:
        _LOGGERS[name] = logger
        return logger

    # 设置日志格式
    if _STRUCTURED_LOGGING:
        formatter = StructuredFormatter(include_trace=_TRACE_MODE)
    else:
        formatter = logging.Formatter(
            fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # 文件处理器（如果指定了日志文件）
    if log_file:
        log_path = Path(log_file)
        # 确保日志目录存在
        log_path.parent.mkdir(parents=True, exist_ok=True)

        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    _LOGGERS[name] = logger
    return logger


def log_entry_exit(func):
    """日志入口出口装饰器

    用于标记函数调用的开始和结束，配合 --trace 参数使用。
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        logger = get_logger(func.__module__)
        if _TRACE_MODE:
            logger.debug(f"ENTER: {func.__name__} with args={args}, kwargs={kwargs}")
        try:
            result = func(*args, **kwargs)
            if _TRACE_MODE:
                logger.debug(f"EXIT: {func.__name__} with result={result}")
            return result
        except Exception as e:
            if _TRACE_MODE:
                logger.debug(f"EXCEPTION: {func.__name__}: {e}")
            raise
    return wrapper


def setup_file_logging(
    log_dir: str = "logs",
    log_prefix: str = "clinical_path",
) -> str:
    """设置文件日志

    Args:
        log_dir: 日志目录路径
        log_prefix: 日志文件前缀

    Returns:
        当前日志文件路径
    """
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = log_path / f"{log_prefix}_{timestamp}.log"

    return str(log_file)


def setup_dated_logging(
    log_dir: str = "logs",
    log_prefix: str = "clinical_path",
) -> str:
    """设置按日期分割的文件日志

    Args:
        log_dir: 日志目录路径
        log_prefix: 日志文件前缀

    Returns:
        当前日志文件路径
    """
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d")
    log_file = log_path / f"{log_prefix}_{timestamp}.log"

    return str(log_file)


def get_logger_with_file(name: str, log_dir: str = "logs") -> tuple[logging.Logger, str]:
    """获取带文件输出的日志记录器

    Args:
        name: 日志记录器名称
        log_dir: 日志目录

    Returns:
        (logger, log_file_path) 元组
    """
    log_file = setup_file_logging(log_dir)
    logger = get_logger(name, log_file=log_file)
    return logger, log_file


def log_with_context(logger: logging.Logger, level: int, message: str, **context) -> None:
    """带上下文的日志记录

    Args:
        logger: 日志记录器
        level: 日志级别
        message: 日志消息
        **context: 额外上下文数据
    """
    extra = {"extra_data": context}
    logger.log(level, message, extra=extra)


if __name__ == "__main__":
    # 简单测试
    logger = get_logger("test_module")
    logger.debug("Debug message")
    logger.info("Info message")
    logger.warning("Warning message")
    logger.error("Error message")
    print("Logger module test passed")