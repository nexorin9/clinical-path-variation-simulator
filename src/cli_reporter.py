"""Rich CLI 报告渲染器

使用 Rich 库将变异报告渲染为彩色 CLI 输出，
包含进度条、表格、摘要统计。
"""

import sys
from typing import Optional

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.text import Text
    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
    from rich.live import Live
except ImportError:
    raise ImportError("rich 库未安装，请运行: pip install rich")

from report_model import VariationReport, Variation, VariationType, VariationSeverity
from variation_engine import SeverityRatingLevel
import i18n
from i18n import Language


# 全局输出控制
VERBOSE = True
QUIET = False


def set_verbose(value: bool) -> None:
    """设置 verbose 模式"""
    global VERBOSE
    VERBOSE = value


def set_quiet(value: bool) -> None:
    """设置 quiet 模式"""
    global QUIET
    QUIET = value


def is_quiet() -> bool:
    """检查是否为 quiet 模式"""
    return QUIET


def is_verbose() -> bool:
    """检查是否为 verbose 模式"""
    return VERBOSE and not QUIET


def get_console() -> Console:
    """获取 Rich Console 对象"""
    return Console()


def _severity_color(severity: VariationSeverity) -> str:
    """根据严重程度返回颜色"""
    if severity == VariationSeverity.REASONABLE:
        return "green"
    elif severity == VariationSeverity.EXECUTION_MISS:
        return "yellow"
    else:
        return "red"


def _rating_color(rating: SeverityRatingLevel) -> str:
    """根据评级返回颜色"""
    if rating == SeverityRatingLevel.MINOR:
        return "blue"
    elif rating == SeverityRatingLevel.MODERATE:
        return "yellow"
    elif rating == SeverityRatingLevel.SEVERE:
        return "orange"
    else:
        return "red"


def _rating_label(rating: SeverityRatingLevel) -> str:
    """获取评级标签（多语言）"""
    labels = {
        SeverityRatingLevel.MINOR: "轻微",
        SeverityRatingLevel.MODERATE: "中等",
        SeverityRatingLevel.SEVERE: "严重",
        SeverityRatingLevel.CRITICAL: "危急",
    }
    return labels.get(rating, "未知")


def _severity_label(severity: VariationSeverity) -> str:
    """获取严重程度标签（多语言）"""
    return i18n.t_severity(severity.value)


def _variation_type_label(var_type: VariationType) -> str:
    """获取变异类型标签（多语言）"""
    return i18n.t_variation_type(var_type.value)


def render_patient_summary(report: VariationReport) -> Optional[str]:
    """渲染单患者变异摘要

    Args:
        report: 变异检测报告

    Returns:
        格式化的面板字符串，若 quiet 模式则返回 None
    """
    if is_quiet():
        return None

    console = get_console()

    # 计算统计信息
    total_variations = len(report.variations)
    completion_rate = (
        f"{report.completed_operations}/{report.total_required_operations}"
        if report.total_required_operations > 0 else "N/A"
    )

    # 构建摘要文本
    lang = i18n.get_current_language()
    summary_lines = [
        f"[bold]{i18n.t('patient_id', lang)}:[/bold] {report.patient_id}",
        f"[bold]{i18n.t('path_name', lang)}:[/bold] {report.path_name}",
        f"[bold]{i18n.t('completion_rate', lang)}:[/bold] {completion_rate}",
        f"[bold]{i18n.t('total_variations', lang)}:[/bold] {total_variations}",
    ]

    if total_variations > 0:
        summary_lines.append("")
        summary_lines.append(f"[bold]{i18n.t('variation_classification', lang)}:[/bold]")

        if report.reasonable_variations > 0:
            reasonable_label = i18n.t_severity("reasonable", lang)
            summary_lines.append(f"  [green]{reasonable_label}:[/green] {report.reasonable_variations}")
        if report.execution_misses > 0:
            execution_miss_label = i18n.t_severity("execution_miss", lang)
            summary_lines.append(f"  [yellow]{execution_miss_label}:[/yellow] {report.execution_misses}")
        if report.quality_issues > 0:
            quality_issue_label = i18n.t_severity("quality_issue", lang)
            summary_lines.append(f"  [red]{quality_issue_label}:[/red] {report.quality_issues}")

    summary_text = Text("\n".join(summary_lines))

    panel = Panel(
        summary_text,
        title=f"[bold]{i18n.t('patient_summary', lang)}[/bold] - {report.patient_id}",
        border_style="blue",
        expand=False,
    )

    with console.capture() as capture:
        console.print(panel)

    return capture.get()


def render_variation_table(reports: list[VariationReport]) -> Optional[str]:
    """渲染变异列表表格

    Args:
        reports: 变异报告列表

    Returns:
        格式化的表格字符串，若 quiet 模式则返回 None
    """
    if is_quiet():
        return None

    console = get_console()
    lang = i18n.get_current_language()

    table = Table(title=f"[bold]{i18n.t('variation_details', lang)}[/bold]", show_lines=True)

    table.add_column(i18n.t('patient_id', lang), style="cyan", no_wrap=True)
    table.add_column(i18n.t('variation_type', lang), style="magenta")
    table.add_column(i18n.t('operation_code', lang), style="yellow")
    table.add_column(i18n.t('operation_name', lang), style="white")
    table.add_column(i18n.t('expected_day', lang), justify="right", style="blue")
    table.add_column(i18n.t('actual_day', lang), justify="right", style="blue")
    table.add_column(i18n.t('delay_days', lang), justify="right", style="red")
    table.add_column(i18n.t('phase', lang), style="green")
    table.add_column(i18n.t('severity', lang), style="white")

    for report in reports:
        for var in report.variations:
            severity_color = _severity_color(var.severity)
            table.add_row(
                report.patient_id,
                _variation_type_label(var.variation_type),
                var.operation_code,
                var.operation_name,
                str(var.expected_day) if var.expected_day is not None else "-",
                str(var.actual_day) if var.actual_day is not None else "-",
                str(var.delay_days) if var.delay_days is not None else "-",
                var.phase_name,
                f"[{severity_color}]{_severity_label(var.severity)}[/{severity_color}]",
            )

    with console.capture() as capture:
        console.print(table)

    return capture.get()


def render_overall_stats(reports: list[VariationReport]) -> Optional[str]:
    """渲染整体统计摘要

    Args:
        reports: 变异报告列表

    Returns:
        格式化的统计摘要字符串，若 quiet 模式则返回 None
    """
    if is_quiet():
        return None

    console = get_console()
    lang = i18n.get_current_language()

    # 汇总统计
    total_patients = len(reports)
    total_variations = sum(len(r.variations) for r in reports)
    total_missing = sum(r.missing_operations for r in reports)
    total_delayed = sum(r.delayed_operations for r in reports)
    total_extra = sum(r.extra_operations for r in reports)
    total_reasonable = sum(r.reasonable_variations for r in reports)
    total_execution_miss = sum(r.execution_misses for r in reports)
    total_quality_issue = sum(r.quality_issues for r in reports)
    total_completed = sum(r.completed_operations for r in reports)
    total_required = sum(r.total_required_operations for r in reports)

    overall_completion = (
        f"{total_completed}/{total_required}" if total_required > 0 else "N/A"
    )

    stats_lines = [
        f"[bold]=== {i18n.t('overall_stats', lang)} ===[/bold]",
        f"[bold]{i18n.t('total_patients', lang)}:[/bold] {total_patients}",
        f"[bold]{i18n.t('completion_rate', lang)}:[/bold] {overall_completion}",
        f"[bold]{i18n.t('total_variations', lang)}:[/bold] {total_variations}",
        "",
        f"[bold]{i18n.t('variation_type', lang)}:[/bold]",
        f"  [cyan]{i18n.t('missing_operations', lang)}:[/cyan] {total_missing}",
        f"  [cyan]{i18n.t('delayed_operations', lang)}:[/cyan] {total_delayed}",
        f"  [cyan]{i18n.t('extra_operations', lang)}:[/cyan] {total_extra}",
        "",
        f"[bold]{i18n.t('severity_distribution', lang)}:[/bold]",
        f"  [green]{i18n.t_severity('reasonable', lang)}:[/green] {total_reasonable}",
        f"  [yellow]{i18n.t_severity('execution_miss', lang)}:[/yellow] {total_execution_miss}",
        f"  [red]{i18n.t_severity('quality_issue', lang)}:[/red] {total_quality_issue}",
    ]

    stats_text = Text("\n".join(stats_lines))

    panel = Panel(
        stats_text,
        title=f"[bold]{i18n.t('overall', lang)}[/bold]",
        border_style="green",
        expand=False,
    )

    with console.capture() as capture:
        console.print(panel)

    return capture.get()


def create_progress_bar() -> Progress:
    """创建 Rich 进度条

    Returns:
        配置好的 Progress 对象
    """
    return Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TextColumn("[cyan]{task.completed}/{task.total}"),
        console=get_console(),
    )


def render_batch_progress(
    current: int,
    total: int,
    description: str = "处理中",
) -> Optional[str]:
    """渲染批量处理进度

    Args:
        current: 当前进度
        total: 总数
        description: 描述文本

    Returns:
        格式化的进度字符串，若 quiet 模式则返回 None
    """
    if is_quiet():
        return None

    console = get_console()
    percentage = (current / total * 100) if total > 0 else 0

    progress_text = Text(
        f"[bold]{description}[/bold] {current}/{total} ({percentage:.1f}%)",
        style="cyan",
    )

    with console.capture() as capture:
        console.print(progress_text)

    return capture.get()


def render_patient_elapsed_time(
    patient_id: str,
    elapsed_seconds: float,
    variation_count: int,
) -> Optional[str]:
    """渲染单患者处理耗时

    Args:
        patient_id: 患者ID
        elapsed_seconds: 耗时（秒）
        variation_count: 变异数量

    Returns:
        格式化的耗时字符串，若 quiet 模式则返回 None
    """
    if is_quiet():
        return None

    console = get_console()

    # 根据变异数量选择颜色
    if variation_count == 0:
        color = "green"
    elif variation_count <= 3:
        color = "yellow"
    else:
        color = "red"

    elapsed_text = Text(
        f"[dim]患者 {patient_id} 处理完成，耗时 {elapsed_seconds:.2f}秒，变异 {variation_count} 个[/dim]",
        style=color,
    )

    with console.capture() as capture:
        console.print(elapsed_text)

    return capture.get()


def print_report(reports: list[VariationReport], verbose: bool = True, summary_only: bool = False) -> None:
    """打印完整报告（供 main.py 调用）

    Args:
        reports: 变异报告列表
        verbose: 是否显示详细信息
        summary_only: 仅显示汇总，不显示单患者详情
    """
    if not reports:
        console = get_console()
        lang = i18n.get_current_language()
        console.print(f"[yellow]{i18n.t('no_report_data', lang)}[/yellow]")
        return

    if not is_quiet():
        # 整体统计
        render_overall_stats(reports)

        # 单患者摘要（仅在非 summary_only 模式下显示）
        if verbose and is_verbose() and not summary_only:
            for report in reports:
                render_patient_summary(report)

        # 变异详情表格（仅在非 summary_only 模式下显示）
        if verbose and is_verbose() and not summary_only:
            render_variation_table(reports)


if __name__ == "__main__":
    # 简单测试
    print("CLI Reporter module loaded successfully")