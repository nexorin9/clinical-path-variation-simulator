"""轨迹模拟器工具

基于路径模板生成模拟患者轨迹数据，用于测试和演示。
支持配置变异概率，可生成带变异的轨迹。
"""

import argparse
import csv
import io
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import yaml

# 添加 src 目录到路径以便导入
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from path_model import ClinicalPath, Phase, Operation, parse_path_definition


def parse_date(value: str) -> datetime:
    """解析日期字符串"""
    for fmt in ["%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d"]:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return datetime.now()


def generate_patient_id(index: int) -> str:
    """生成患者ID"""
    return f"G{index:04d}"


def generate_event_id(patient_id: str, operation_code: str, index: int) -> str:
    """生成事件ID"""
    return f"{patient_id}{operation_code}{index:02d}"


def generate_random_datetime(base_date: datetime, day: int, hour_range: tuple[int, int] = (8, 18)) -> datetime:
    """在指定日期生成随机时间"""
    target_date = base_date + timedelta(days=day)
    hour = random.randint(hour_range[0], hour_range[1])
    minute = random.randint(0, 59)
    second = random.randint(0, 59)
    return target_date.replace(hour=hour, minute=minute, second=second)


def generate_normal_trajectory(
    path: ClinicalPath,
    patient_id: str,
    base_date: datetime,
    event_index_start: int = 0,
) -> list[dict[str, Any]]:
    """生成正常轨迹（无变异）

    Args:
        path: 临床路径定义
        patient_id: 患者ID
        base_date: 基础日期（入院日期）
        event_index_start: 事件索引起始值

    Returns:
        CSV 行字典列表
    """
    rows = []
    event_counter = event_index_start
    path_dict = path.to_dict()

    for phase in path.phases:
        phase_info = None
        for p in path_dict.get("phases", []):
            if p["name"] == phase.name:
                phase_info = p
                break

        if phase_info is None:
            continue

        for op in phase.operations:
            # 查找对应的操作定义
            op_info = None
            for o in phase_info.get("operations", []):
                if o.get("code") == op.code:
                    op_info = o
                    break

            if op_info is None:
                continue

            # 决定实际执行日（在 min_day 和 max_day 之间随机选择）
            min_day = op_info.get("min_day", 0)
            max_day = op_info.get("max_day", min_day)
            actual_day = random.randint(min_day, max_day)

            event_counter += 1
            event_id = generate_event_id(patient_id, op.code, event_counter)
            event_time = generate_random_datetime(base_date, actual_day)

            # 查找操作的 operation_type
            op_type = op_info.get("operation_type", "other")

            row = {
                "patient_id": patient_id,
                "patient_name": "",
                "age": 0,
                "gender": "",
                "admission_date": base_date.strftime("%Y-%m-%d %H:%M:%S"),
                "discharge_date": "",
                "path_id": path.id,
                "path_name": path.name,
                "event_id": event_id,
                "operation_code": op.code,
                "operation_name": op.name,
                "event_type": op_type,
                "planned_day": op_info.get("min_day", 0),
                "actual_day": actual_day,
                "event_time": event_time.strftime("%Y-%m-%d %H:%M:%S"),
                "status": "completed",
                "department": op_info.get("department", ""),
                "performer": "",
                "notes": "",
            }
            rows.append(row)

    return rows


def generate_variation_trajectory(
    path: ClinicalPath,
    patient_id: str,
    base_date: datetime,
    variation_config: dict[str, Any],
    event_index_start: int = 0,
) -> list[dict[str, Any]]:
    """生成带变异的轨迹

    Args:
        path: 临床路径定义
        patient_id: 患者ID
        base_date: 基础日期（入院日期）
        variation_config: 变异配置
            - missing_prob: 缺失操作的概率
            - delay_prob: 延迟执行的概率
            - delay_days: 延迟的天数范围
            - extra_prob: 额外操作的概率
            - skip_required_prob: 跳过必做操作的概率

    Returns:
        CSV 行字典列表
    """
    rows = []
    event_counter = event_index_start
    path_dict = path.to_dict()

    missing_operations = set()
    delay_operations = set()
    extra_operations = []

    # 根据概率决定哪些操作会有变异
    for phase in path.phases:
        for op in phase.operations:
            r = random.random()
            if not op.required:
                # 非必做操作可能被跳过
                if r < variation_config.get("skip_required_prob", 0.3):
                    missing_operations.add(op.code)
            else:
                # 必做操作可能被延迟
                if r < variation_config.get("delay_prob", 0.2):
                    delay_operations.add(op.code)
                # 必做操作也可能被跳过（合理变异）
                elif r < variation_config.get("delay_prob", 0.2) + variation_config.get("skip_required_prob", 0.05):
                    missing_operations.add(op.code)

    # 添加额外操作的概率
    if random.random() < variation_config.get("extra_prob", 0.1):
        # 从所有操作中随机选一个作为额外操作
        all_ops = []
        for phase in path.phases:
            all_ops.extend(phase.operations)
        if all_ops:
            extra_op = random.choice(all_ops)
            extra_operations.append(extra_op)

    for phase in path.phases:
        phase_info = None
        for p in path_dict.get("phases", []):
            if p["name"] == phase.name:
                phase_info = p
                break

        if phase_info is None:
            continue

        for op in phase.operations:
            op_info = None
            for o in phase_info.get("operations", []):
                if o.get("code") == op.code:
                    op_info = o
                    break

            if op_info is None:
                continue

            min_day = op_info.get("min_day", 0)
            max_day = op_info.get("max_day", min_day)

            # 检查是否是缺失操作
            if op.code in missing_operations:
                # 记录为跳过状态
                event_counter += 1
                event_id = generate_event_id(patient_id, op.code, event_counter)
                op_type = op_info.get("operation_type", "other")

                row = {
                    "patient_id": patient_id,
                    "patient_name": "",
                    "age": 0,
                    "gender": "",
                    "admission_date": base_date.strftime("%Y-%m-%d %H:%M:%S"),
                    "discharge_date": "",
                    "path_id": path.id,
                    "path_name": path.name,
                    "event_id": event_id,
                    "operation_code": op.code,
                    "operation_name": op.name,
                    "event_type": op_type,
                    "planned_day": min_day,
                    "actual_day": "",
                    "event_time": "",
                    "status": "skipped",
                    "department": op_info.get("department", ""),
                    "performer": "",
                    "notes": "变异：未执行",
                }
                rows.append(row)
                continue

            # 决定实际执行日
            actual_day = random.randint(min_day, max_day)

            # 如果是延迟操作，调整实际执行日
            if op.code in delay_operations:
                delay_days = random.randint(
                    variation_config.get("delay_days", [1, 3])[0],
                    variation_config.get("delay_days", [1, 3])[1],
                )
                actual_day = min(actual_day + delay_days, path.get_total_days())

            event_counter += 1
            event_id = generate_event_id(patient_id, op.code, event_counter)
            event_time = generate_random_datetime(base_date, actual_day)
            op_type = op_info.get("operation_type", "other")

            status = "completed"
            notes = ""
            if op.code in delay_operations:
                status = "delayed"
                notes = f"变异：延迟{delay_days}天执行"

            row = {
                "patient_id": patient_id,
                "patient_name": "",
                "age": 0,
                "gender": "",
                "admission_date": base_date.strftime("%Y-%m-%d %H:%M:%S"),
                "discharge_date": "",
                "path_id": path.id,
                "path_name": path.name,
                "event_id": event_id,
                "operation_code": op.code,
                "operation_name": op.name,
                "event_type": op_type,
                "planned_day": min_day,
                "actual_day": actual_day,
                "event_time": event_time.strftime("%Y-%m-%d %H:%M:%S"),
                "status": status,
                "department": op_info.get("department", ""),
                "performer": "",
                "notes": notes,
            }
            rows.append(row)

    # 添加额外操作
    for extra_op in extra_operations:
        event_counter += 1
        event_id = generate_event_id(patient_id, extra_op.code, event_counter)
        event_time = generate_random_datetime(base_date, random.randint(0, path.get_total_days()))
        op_type = extra_op.operation_type.value if hasattr(extra_op.operation_type, 'value') else "other"

        row = {
            "patient_id": patient_id,
            "patient_name": "",
            "age": 0,
            "gender": "",
            "admission_date": base_date.strftime("%Y-%m-%d %H:%M:%S"),
            "discharge_date": "",
            "path_id": path.id,
            "path_name": path.name,
            "event_id": event_id,
            "operation_code": extra_op.code,
            "operation_name": extra_op.name,
            "event_type": op_type,
            "planned_day": 0,
            "actual_day": int((event_time - base_date).days),
            "event_time": event_time.strftime("%Y-%m-%d %H:%M:%S"),
            "status": "completed",
            "department": extra_op.department,
            "performer": "",
            "notes": "额外操作",
        }
        rows.append(row)

    return rows


def write_csv(output_path: Path, rows: list[dict[str, Any]]) -> None:
    """写入 CSV 文件"""
    if not rows:
        return

    fieldnames = [
        "patient_id", "patient_name", "age", "gender",
        "admission_date", "discharge_date", "path_id", "path_name",
        "event_id", "operation_code", "operation_name", "event_type",
        "planned_day", "actual_day", "event_time", "status",
        "department", "performer", "notes",
    ]

    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"生成轨迹文件: {output_path}")


def load_path_template(template_path: str) -> ClinicalPath:
    """加载路径模板"""
    path = Path(template_path)
    if not path.exists():
        raise FileNotFoundError(f"路径模板文件不存在: {template_path}")

    with open(path, "r", encoding="utf-8") as f:
        yaml_data = yaml.safe_load(f)

    return parse_path_definition(yaml_data)


def main(argv: list[str] | None = None) -> int:
    """主函数"""
    parser = argparse.ArgumentParser(
        prog="generate_trajectory",
        description="基于路径模板生成模拟患者轨迹数据",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python scripts/generate_trajectory.py --template templates/ami_cp.yaml --output data/generated/
  python scripts/generate_trajectory.py -t templates/ami_cp.yaml -n 5 --variation-prob 0.3
  python scripts/generate_trajectory.py -t templates/ami_cp.yaml -n 10 --output data/samples/ --seed 42
        """,
    )

    parser.add_argument(
        "-t", "--template",
        dest="template",
        required=True,
        help="临床路径模板 YAML 文件路径",
    )

    parser.add_argument(
        "-n", "--num-patients",
        dest="num_patients",
        type=int,
        default=3,
        help="生成的患者数量 (默认: 3)",
    )

    parser.add_argument(
        "-o", "--output",
        dest="output",
        default="./data/generated",
        help="输出目录 (默认: ./data/generated)",
    )

    parser.add_argument(
        "-vp", "--variation-prob",
        dest="variation_prob",
        type=float,
        default=0.3,
        help="变异概率 (默认: 0.3，即 30%% 的患者会有变异)",
    )

    parser.add_argument(
        "-mp", "--missing-prob",
        dest="missing_prob",
        type=float,
        default=0.1,
        help="缺失操作概率 (默认: 0.1)",
    )

    parser.add_argument(
        "-dp", "--delay-prob",
        dest="delay_prob",
        type=float,
        default=0.15,
        help="延迟执行概率 (默认: 0.15)",
    )

    parser.add_argument(
        "-dd", "--delay-days",
        dest="delay_days",
        type=int,
        nargs=2,
        default=[1, 3],
        metavar=("MIN", "MAX"),
        help="延迟天数范围 (默认: 1 3)",
    )

    parser.add_argument(
        "-ep", "--extra-prob",
        dest="extra_prob",
        type=float,
        default=0.1,
        help="额外操作概率 (默认: 0.1)",
    )

    parser.add_argument(
        "-s", "--seed",
        dest="seed",
        type=int,
        help="随机种子 (用于复现)",
    )

    parser.add_argument(
        "-ad", "--admission-date",
        dest="admission_date",
        default="2024-03-01",
        help="基础入院日期 (默认: 2024-03-01)",
    )

    args = parser.parse_args(argv)

    # 设置随机种子
    if args.seed is not None:
        random.seed(args.seed)
        print(f"随机种子: {args.seed}")

    # 加载路径模板
    print(f"加载路径模板: {args.template}")
    path = load_path_template(args.template)
    print(f"路径: {path.name} (ID: {path.id})")

    # 创建输出目录
    output_path = Path(args.output)
    output_path.mkdir(parents=True, exist_ok=True)

    # 解析基础日期
    base_date = parse_date(args.admission_date)

    # 生成变异配置
    variation_config = {
        "missing_prob": args.missing_prob,
        "delay_prob": args.delay_prob,
        "delay_days": args.delay_days,
        "extra_prob": args.extra_prob,
        "skip_required_prob": 0.05,  # 5% 概率跳过必做操作
    }

    # 生成轨迹
    print(f"开始生成 {args.num_patients} 个患者轨迹...")
    print(f"变异配置: 缺失概率={args.missing_prob}, 延迟概率={args.delay_prob}, 额外操作概率={args.extra_prob}")

    total_events = 0
    for i in range(args.num_patients):
        patient_id = generate_patient_id(i + 1)
        has_variation = random.random() < args.variation_prob

        # 为每个患者生成稍微不同的入院日期
        patient_base_date = base_date + timedelta(days=i * 3)

        if has_variation:
            rows = generate_variation_trajectory(
                path=path,
                patient_id=patient_id,
                base_date=patient_base_date,
                variation_config=variation_config,
            )
            print(f"  患者 {patient_id}: 生成带变异轨迹 ({len(rows)} 事件)")
        else:
            rows = generate_normal_trajectory(
                path=path,
                patient_id=patient_id,
                base_date=patient_base_date,
            )
            print(f"  患者 {patient_id}: 生成正常轨迹 ({len(rows)} 事件)")

        total_events += len(rows)

        # 写入文件
        csv_file = output_path / f"generated_trajectory_{patient_id}.csv"
        write_csv(csv_file, rows)

    print(f"\n完成! 共生成 {args.num_patients} 个患者轨迹，{total_events} 个事件")
    print(f"输出目录: {output_path.absolute()}")

    return 0


if __name__ == "__main__":
    sys.exit(main())