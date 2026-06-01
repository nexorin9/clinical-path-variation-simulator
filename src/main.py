"""临床路径变异模拟器 - 主入口

命令行工具，用于将患者实际执行轨迹与标准临床路径做对比，
输出路径变异说明供质控员复核。
"""

import argparse
import os
import sys
import time
from pathlib import Path

import yaml

from logger import get_logger, set_log_level, setup_file_logging
from path_model import parse_path_definition, ClinicalPath
from trajectory_model import parse_trajectory_csv, PatientTrajectory
from variation_engine import detect_variations, VariationEngine
from report_model import VariationReport
from cli_reporter import (
    set_verbose,
    set_quiet,
    is_quiet,
    is_verbose,
    print_report,
    create_progress_bar,
    render_batch_progress,
    render_patient_elapsed_time,
)
from csv_exporter import export_patient_variations, export_batch_summary, export_batch_variations
from html_reporter import save_html_report
from json_exporter import export_batch_summary_json, export_batch_variations_json
from trend_analyzer import export_trends_to_json, export_trends_to_csv, analyze_trends

__version__ = "0.1.0"
__author__ = "Clinical Path Variation Simulator Team"

# 获取主模块日志记录器
logger = get_logger("main")


def load_path_template(template_path: str) -> ClinicalPath:
    """加载临床路径模板

    Args:
        template_path: 模板文件路径

    Returns:
        ClinicalPath 对象

    Raises:
        FileNotFoundError: 模板文件不存在
        ValueError: 模板格式错误
    """
    path = Path(template_path)
    if not path.exists():
        raise FileNotFoundError(f"路径模板文件不存在: {template_path}")

    with open(path, "r", encoding="utf-8") as f:
        yaml_data = yaml.safe_load(f)

    logger.debug(f"成功加载路径模板: {template_path}")
    return parse_path_definition(yaml_data)


def load_trajectories(trajectory_path: str) -> list[PatientTrajectory]:
    """加载患者轨迹数据

    Args:
        trajectory_path: 轨迹文件路径或目录路径

    Returns:
        PatientTrajectory 列表

    Raises:
        FileNotFoundError: 文件不存在
        ValueError: 格式错误
    """
    path = Path(trajectory_path)

    if path.is_file():
        # 单个 CSV 文件
        with open(path, "r", encoding="utf-8-sig") as f:
            csv_content = f.read()
        logger.debug(f"从文件加载轨迹: {trajectory_path}")
        return parse_trajectory_csv(csv_content)
    elif path.is_dir():
        # 目录：扫描所有 CSV 文件
        trajectories = []
        csv_files = sorted(path.glob("*.csv"))

        if not csv_files:
            raise FileNotFoundError(f"目录中未找到 CSV 文件: {trajectory_path}")

        for csv_file in csv_files:
            try:
                with open(csv_file, "r", encoding="utf-8-sig") as f:
                    csv_content = f.read()
                trajectories.extend(parse_trajectory_csv(csv_content))
            except Exception as e:
                logger.warning(f"加载文件 {csv_file} 失败: {e}")
                print(f"警告: 加载文件 {csv_file} 失败: {e}", file=sys.stderr)

        logger.debug(f"从目录加载 {len(trajectories)} 个患者轨迹: {trajectory_path}")
        return trajectories
    else:
        raise FileNotFoundError(f"路径不存在: {trajectory_path}")


def process_single_patient(
    path: ClinicalPath,
    trajectory: PatientTrajectory,
    window_tolerance_days: int = 1,
    reasonable_codes: set[str] | None = None,
) -> VariationReport:
    """处理单个患者

    Args:
        path: 临床路径定义
        trajectory: 患者轨迹
        window_tolerance_days: 时间窗口容差
        reasonable_codes: 合理变异操作编码集合

    Returns:
        变异检测报告
    """
    logger.debug(f"处理患者: {trajectory.patient_id}")
    engine = VariationEngine(
        path=path,
        trajectory=trajectory,
        window_tolerance_days=window_tolerance_days,
        reasonable_codes=reasonable_codes,
    )
    report = engine.detect_all_variations()
    logger.debug(f"患者 {trajectory.patient_id} 检测到 {len(report.variations)} 个变异")
    return report


def process_batch(
    path: ClinicalPath,
    trajectories: list[PatientTrajectory],
    window_tolerance_days: int = 1,
    reasonable_codes: set[str] | None = None,
    show_progress: bool = True,
    parallel: bool = False,
    max_workers: int = 4,
) -> list[VariationReport]:
    """批量处理患者轨迹

    Args:
        path: 临床路径定义
        trajectories: 患者轨迹列表
        window_tolerance_days: 时间窗口容差
        reasonable_codes: 合理变异操作编码集合
        show_progress: 是否显示进度
        parallel: 是否使用并行处理
        max_workers: 最大并行数

    Returns:
        变异检测报告列表
    """
    logger.info(f"开始批量处理 {len(trajectories)} 个患者")

    if parallel:
        from concurrent.futures import ThreadPoolExecutor, as_completed

        reports = []
        total = len(trajectories)

        if show_progress and not is_quiet():
            progress = create_progress_bar()
            task = progress.add_task("[cyan]处理患者...", total=total)

            with progress:
                with ThreadPoolExecutor(max_workers=max_workers) as executor:
                    future_to_trajectory = {
                        executor.submit(
                            process_single_patient,
                            path, trajectory, window_tolerance_days, reasonable_codes
                        ): trajectory
                        for trajectory in trajectories
                    }

                    for future in as_completed(future_to_trajectory):
                        trajectory = future_to_trajectory[future]
                        start_time = time.time()
                        try:
                            report = future.result()
                            elapsed = time.time() - start_time
                            reports.append(report)
                            progress.update(task, advance=1)
                            render_patient_elapsed_time(
                                trajectory.patient_id, elapsed, len(report.variations)
                            )
                        except Exception as e:
                            logger.error(f"处理患者 {trajectory.patient_id} 失败: {e}")
                            progress.update(task, advance=1)
        else:
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                future_to_trajectory = {
                    executor.submit(
                        process_single_patient,
                        path, trajectory, window_tolerance_days, reasonable_codes
                    ): trajectory
                    for trajectory in trajectories
                }

                for future in as_completed(future_to_trajectory):
                    trajectory = future_to_trajectory[future]
                    start_time = time.time()
                    try:
                        report = future.result()
                        elapsed = time.time() - start_time
                        reports.append(report)
                        if not is_quiet():
                            render_patient_elapsed_time(
                                trajectory.patient_id, elapsed, len(report.variations)
                            )
                    except Exception as e:
                        logger.error(f"处理患者 {trajectory.patient_id} 失败: {e}")

        logger.info(f"批量处理完成，共处理 {len(reports)} 个患者")
        return reports

    # 串行处理模式
    reports = []
    total = len(trajectories)

    if show_progress and not is_quiet():
        progress = create_progress_bar()
        task = progress.add_task("[cyan]处理患者...", total=total)

        with progress:
            for trajectory in trajectories:
                start_time = time.time()
                report = process_single_patient(
                    path, trajectory, window_tolerance_days, reasonable_codes
                )
                elapsed = time.time() - start_time
                reports.append(report)
                progress.update(task, advance=1)
                # 显示单患者处理耗时
                render_patient_elapsed_time(
                    trajectory.patient_id, elapsed, len(report.variations)
                )
    else:
        for trajectory in trajectories:
            start_time = time.time()
            report = process_single_patient(
                path, trajectory, window_tolerance_days, reasonable_codes
            )
            elapsed = time.time() - start_time
            reports.append(report)
            if not is_quiet():
                render_patient_elapsed_time(
                    trajectory.patient_id, elapsed, len(report.variations)
                )

    logger.info(f"批量处理完成，共处理 {len(reports)} 个患者")
    return reports


def export_reports(
    reports: list[VariationReport],
    output_format: str,
    output_dir: str,
    path_def_dict: dict | None = None,
    all_trajectories: list[PatientTrajectory] | None = None,
) -> list[str]:
    """导出报告

    Args:
        reports: 变异检测报告列表
        output_format: 输出格式 (cli/csv/html/all)
        output_dir: 输出目录
        path_def_dict: 路径定义字典（用于 HTML 生成）
        all_trajectories: 所有患者轨迹（用于 HTML 生成）

    Returns:
        生成的输出文件路径列表
    """
    output_files = []
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    if output_format in ("csv", "all"):
        # 批量汇总 CSV
        summary_file = output_path / "batch_summary.csv"
        export_batch_summary(reports, summary_file)
        output_files.append(str(summary_file))

        # 批量变异详情 CSV
        variations_file = output_path / "batch_variations.csv"
        export_batch_variations(reports, variations_file)
        output_files.append(str(variations_file))

    if output_format in ("json", "all"):
        # 批量汇总 JSON
        summary_json_file = output_path / "batch_summary.json"
        export_batch_summary_json(reports, summary_json_file)
        output_files.append(str(summary_json_file))

        # 批量变异详情 JSON
        variations_json_file = output_path / "batch_variations.json"
        export_batch_variations_json(reports, variations_json_file)
        output_files.append(str(variations_json_file))

    if output_format in ("html", "all"):
        if path_def_dict is None:
            print("警告: HTML 导出需要路径定义，，跳过 HTML 生成", file=sys.stderr)
        else:
            # 为每个患者生成单独的 HTML 报告
            for i, report in enumerate(reports):
                trajectory_events = []
                if all_trajectories and i < len(all_trajectories):
                    traj = all_trajectories[i]
                    trajectory_events = [e.to_dict() for e in traj.events]

                html_file = output_path / f"report_{report.patient_id}.html"
                save_html_report(report, path_def_dict, trajectory_events, str(html_file))
                output_files.append(str(html_file))

    return output_files


def validate_input_files(template_path: str | None, trajectory_path: str | None) -> None:
    """验证输入文件路径

    Args:
        template_path: 路径模板路径
        trajectory_path: 轨迹文件/目录路径

    Raises:
        ValueError: 验证失败
    """
    if not template_path:
        raise ValueError("必须指定路径模板文件 (--template)")

    if not trajectory_path:
        raise ValueError("必须指定轨迹文件或目录 (--trajectory)")

    template_file = Path(template_path)
    if not template_file.exists():
        raise ValueError(f"路径模板文件不存在: {template_path}")

    trajectory_file = Path(trajectory_path)
    if not trajectory_file.exists():
        raise ValueError(f"轨迹文件/目录不存在: {trajectory_path}")


def create_argument_parser() -> argparse.ArgumentParser:
    """创建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        prog="clinical-path-variation-simulator",
        description="临床路径变异模拟器 - 将患者实际执行轨迹与标准临床路径做对比，输出路径变异说明供质控员复核",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  %(prog)s --template templates/ami_cp.yaml --trajectory data/patient_trajectory_001.csv
  %(prog)s -t templates/ami_cp.yaml -tr data/ --output-format csv --output-dir output/
  %(prog)s -t templates/ami_cp.yaml -tr data/samples/ --output-format all --verbose
  %(prog)s -t templates/ami_cp.yaml --batch --input-dir data/ --summary-only
        """,
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    # 日志配置
    parser.add_argument(
        "--log-level",
        dest="log_level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="日志级别 (默认: INFO)",
    )

    parser.add_argument(
        "--log-file",
        dest="log_file",
        help="日志文件路径 (可选，默认输出到 logs/ 目录)",
    )

    # 主要参数
    parser.add_argument(
        "-t", "--template",
        dest="template",
        required=True,
        help="临床路径模板 YAML 文件路径",
    )

    parser.add_argument(
        "-tr", "--trajectory",
        dest="trajectory",
        required=True,
        help="患者轨迹 CSV 文件路径或包含 CSV 文件的目录路径",
    )

    # 批量模式参数
    parser.add_argument(
        "-b", "--batch",
        dest="batch",
        action="store_true",
        help="启用批量处理模式（等价于传入目录）",
    )

    parser.add_argument(
        "-i", "--input-dir",
        dest="input_dir",
        help="输入目录路径（批量模式，等价于 --trajectory 传入目录）",
    )

    parser.add_argument(
        "-s", "--summary-only",
        dest="summary_only",
        action="store_true",
        help="仅显示汇总统计，不显示单患者详情",
    )

    # 输出格式控制
    parser.add_argument(
        "-o", "--output-format",
        dest="output_format",
        choices=["cli", "csv", "html", "json", "all"],
        default="cli",
        help="输出格式: cli(默认,命令行输出), csv, html, json, all(全部格式)",
    )

    parser.add_argument(
        "-od", "--output-dir",
        dest="output_dir",
        default="./output",
        help="输出目录 (默认: ./output)",
    )

    parser.add_argument(
        "--mkdir",
        action="store_true",
        default=True,
        help="自动创建输出目录 (默认开启)",
    )

    # 详细程度控制
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="显示详细输出 (包括单患者摘要和变异详情表格)",
    )

    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="静默模式 (仅显示最终统计)",
    )

    # 变异检测配置
    parser.add_argument(
        "-w", "--window-tolerance",
        dest="window_tolerance",
        type=int,
        default=1,
        help="时间窗口容差天数 (默认: 1)",
    )

    parser.add_argument(
        "-r", "--reasonable-codes",
        dest="reasonable_codes",
        help="合理变异操作编码列表 (逗号分隔)",
    )

    # 语言配置
    parser.add_argument(
        "-l", "--lang",
        dest="lang",
        choices=["zh", "en"],
        default="zh",
        help="输出语言: zh(中文,默认), en(English)",
    )

    # 趋势分析配置
    parser.add_argument(
        "--analyze-trends",
        dest="analyze_trends",
        action="store_true",
        help="批量处理后自动进行变异趋势分析",
    )

    # 全链路追踪配置
    parser.add_argument(
        "--trace",
        dest="trace",
        action="store_true",
        help="开启全链路追踪，记录详细调试信息",
    )

    # 配置热重载配置
    parser.add_argument(
        "--reload-config",
        dest="reload_config",
        action="store_true",
        help="启用配置文件热重载（监控配置文件变化自动重新加载）",
    )

    # 并行处理配置
    parser.add_argument(
        "-p", "--parallel",
        dest="parallel",
        action="store_true",
        help="启用并行处理加速批量处理",
    )

    parser.add_argument(
        "-j", "--jobs",
        dest="jobs",
        type=int,
        default=4,
        help="并行处理的最大工作线程数 (默认: 4)",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    """主函数

    Args:
        argv: 命令行参数列表 (默认为 sys.argv)

    Returns:
        退出码 (0 成功, 1 失败)
    """
    parser = create_argument_parser()
    args = parser.parse_args(argv)

    # 设置日志级别
    import logging
    log_level = getattr(logging, args.log_level.upper(), logging.INFO)
    set_log_level(log_level)

    # 设置日志文件
    log_file = args.log_file
    if log_file:
        # 如果指定了日志文件，使用指定的文件
        from logger import get_logger
        main_logger = get_logger("main", log_file=log_file)
    else:
        # 否则创建带时间戳的日志文件在 logs/ 目录
        log_file = setup_file_logging()
        from logger import get_logger
        main_logger = get_logger("main", log_file=log_file)

    main_logger.info(f"临床路径变异模拟器 v{__version__} 启动")
    main_logger.info(f"日志级别: {args.log_level}")

    # 设置输出模式
    if args.verbose:
        set_verbose(True)
    if args.quiet:
        set_quiet(True)

    # 设置语言
    from i18n import set_language, Language
    set_language(args.lang)

    # 设置全链路追踪
    if args.trace:
        from logger import set_trace_mode
        set_trace_mode(True)
        main_logger.info("全链路追踪已启用")

    # 处理批量模式参数
    trajectory_path = args.trajectory
    if args.input_dir:
        trajectory_path = args.input_dir

    summary_only = args.summary_only

    # 解析合理变异编码
    reasonable_codes = None
    if args.reasonable_codes:
        reasonable_codes = set(
            code.strip() for code in args.reasonable_codes.split(",") if code.strip()
        )

    try:
        # 验证输入文件
        validate_input_files(args.template, trajectory_path)

        if not is_quiet():
            print(f"加载路径模板: {args.template}")
            path = load_path_template(args.template)

            print(f"加载患者轨迹: {trajectory_path}")
            trajectories = load_trajectories(trajectory_path)
            print(f"共加载 {len(trajectories)} 个患者轨迹")

            # 获取路径定义的字典形式 (用于 HTML 导出)
            path_def_dict = path.to_dict()

            print()

            # 处理患者
            print(f"开始变异检测...")
            reports = process_batch(
                path=path,
                trajectories=trajectories,
                window_tolerance_days=args.window_tolerance,
                reasonable_codes=reasonable_codes,
                show_progress=True,
                parallel=args.parallel,
                max_workers=args.jobs,
            )

            print()

            # 输出/导出结果
            if args.output_format == "cli":
                print_report(reports, verbose=args.verbose and not summary_only, summary_only=summary_only)
            else:
                # 非 CLI 模式也显示简要统计
                if not is_quiet():
                    print_report(reports, verbose=False, summary_only=summary_only)

                print(f"\n导出 {args.output_format} 格式报告到: {args.output_dir}")
                output_files = export_reports(
                    reports,
                    args.output_format,
                    args.output_dir,
                    path_def_dict,
                    trajectories,
                )

                for f in output_files:
                    print(f"  - {f}")

            # 趋势分析
            if args.analyze_trends:
                print("\n开始变异趋势分析...")
                trend_summary = analyze_trends(reports)

                # 打印趋势汇总
                print(f"\n=== 变异趋势汇总 ===")
                print(f"患者总数: {trend_summary['total_patients']}")
                print(f"变异总数: {trend_summary['total_variations']}")
                print(f"\n变异类型分布:")
                for var_type, count in trend_summary['variation_type_distribution'].items():
                    print(f"  {var_type}: {count}")
                print(f"\n严重程度分布:")
                for sev, count in trend_summary['severity_distribution'].items():
                    print(f"  {sev}: {count}")

                # 导出趋势分析结果
                trend_output_dir = Path(args.output_dir)
                trend_json_file = trend_output_dir / "trend_analysis.json"
                export_trends_to_json(reports, trend_json_file)
                print(f"\n趋势分析结果已导出到: {trend_json_file}")

            print("\n处理完成!")

        else:
            # 静默模式：只做处理，不输出中间信息
            path = load_path_template(args.template)
            trajectories = load_trajectories(trajectory_path)
            path_def_dict = path.to_dict()

            reports = process_batch(
                path=path,
                trajectories=trajectories,
                window_tolerance_days=args.window_tolerance,
                reasonable_codes=reasonable_codes,
                show_progress=False,
                parallel=args.parallel,
                max_workers=args.jobs,
            )

            # 静默模式下仍导出文件
            if args.output_format != "cli":
                export_reports(
                    reports,
                    args.output_format,
                    args.output_dir,
                    path_def_dict,
                    trajectories,
                )

            # 趋势分析（静默模式下也执行）
            if args.analyze_trends:
                trend_output_dir = Path(args.output_dir)
                trend_json_file = trend_output_dir / "trend_analysis.json"
                export_trends_to_json(reports, trend_json_file)

        return 0

    except FileNotFoundError as e:
        logger.error(f"文件未找到: {e}")
        print(f"错误: {e}", file=sys.stderr)
        return 1
    except ValueError as e:
        logger.error(f"值错误: {e}")
        print(f"错误: {e}", file=sys.stderr)
        return 1
    except yaml.YAMLError as e:
        logger.error(f"YAML 格式错误: {e}")
        print(f"错误: YAML 格式错误: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        logger.error(f"未预期错误: {e}", exc_info=True)
        print(f"错误: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())