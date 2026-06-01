"""生成完整示例数据集

一次性生成完整的示例数据集（10个患者轨迹，含各种变异类型），
并生成配套的预期变异结果用于验证。
"""

import argparse
import csv
import json
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import yaml

# 添加 src 目录到路径以便导入
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from path_model import ClinicalPath, parse_path_definition
from variation_engine import VariationEngine


def generate_patient_id(index: int) -> str:
    """生成患者ID"""
    return f"S{index:03d}"


def generate_event_id(patient_id: str, operation_code: str, index: int) -> str:
    """生成事件ID"""
    return f"{patient_id}_{operation_code}_{index:02d}"


def generate_random_datetime(base_date: datetime, day: int, hour_range: tuple[int, int] = (8, 18)) -> datetime:
    """在指定日期生成随机时间"""
    target_date = base_date + timedelta(days=day)
    hour = random.randint(hour_range[0], hour_range[1])
    minute = random.randint(0, 59)
    second = random.randint(0, 59)
    return target_date.replace(hour=hour, minute=minute, second=second)


def generate_trajectory_for_patient(
    path: ClinicalPath,
    patient_id: str,
    base_date: datetime,
    variation_type: str,
    event_index_start: int = 0,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """为单个患者生成轨迹及预期变异结果

    Args:
        path: 临床路径定义
        patient_id: 患者ID
        base_date: 基础日期
        variation_type: 变异类型 (normal/delay/missing/extra)
        event_index_start: 事件索引起始值

    Returns:
        (轨迹行列表, 预期变异结果字典)
    """
    rows = []
    event_counter = event_index_start
    path_dict = path.to_dict()

    expected_variations = {
        "patient_id": patient_id,
        "path_id": path.id,
        "variation_type": variation_type,
        "expected_missing": [],
        "expected_delayed": [],
        "expected_extra": [],
        "expected_reordered": [],
    }

    # 确定哪些操作会被变异
    all_ops = []
    for phase in path.phases:
        for op in phase.operations:
            all_ops.append((phase, op))

    missing_ops = set()
    delayed_ops = {}
    extra_ops = []

    if variation_type == "delay":
        # 延迟Phase 2中的一个操作
        phase2_ops = []
        for phase, op in all_ops:
            if phase.name == "治疗阶段" or phase.name == "Phase 2":
                phase2_ops.append(op)
        if phase2_ops:
            op = random.choice(phase2_ops)
            delayed_ops[op.code] = random.randint(2, 4)
            expected_variations["expected_delayed"].append({
                "operation_code": op.code,
                "delay_days": delayed_ops[op.code],
            })

    elif variation_type == "missing":
        # 缺失出院评估
        for phase, op in all_ops:
            if op.code in ("DISCHARGE_ASSESS", "出院评估") or "出院" in op.name:
                missing_ops.add(op.code)
                expected_variations["expected_missing"].append({
                    "operation_code": op.code,
                    "reason": "合理变异-患者主动要求延迟出院",
                })
                break

    elif variation_type == "extra":
        # 添加一个额外操作
        if all_ops:
            _, extra_op = random.choice(all_ops)
            extra_ops.append(extra_op)
            expected_variations["expected_extra"].append({
                "operation_code": extra_op.code,
                "operation_name": extra_op.name,
            })

    # 生成轨迹行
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
            if op.code in missing_ops:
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

            # 如果是延迟操作
            if op.code in delayed_ops:
                actual_day = min(actual_day + delayed_ops[op.code], path.get_total_days())

            event_counter += 1
            event_id = generate_event_id(patient_id, op.code, event_counter)
            event_time = generate_random_datetime(base_date, actual_day)
            op_type = op_info.get("operation_type", "other")

            status = "completed"
            notes = ""
            if op.code in delayed_ops:
                status = "delayed"
                notes = f"变异：延迟{delayed_ops[op.code]}天执行"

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
    for extra_op in extra_ops:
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

    return rows, expected_variations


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
        prog="generate_all_samples",
        description="生成完整的示例数据集（10个患者，含各种变异类型）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "-t", "--template",
        dest="template",
        default="templates/ami_cp.yaml",
        help="临床路径模板 YAML 文件路径 (默认: templates/ami_cp.yaml)",
    )

    parser.add_argument(
        "-o", "--output",
        dest="output",
        default="data/samples",
        help="输出目录 (默认: data/samples)",
    )

    parser.add_argument(
        "-n", "--num-patients",
        dest="num_patients",
        type=int,
        default=10,
        help="生成的患者数量 (默认: 10)",
    )

    parser.add_argument(
        "-s", "--seed",
        dest="seed",
        type=int,
        default=42,
        help="随机种子 (默认: 42)",
    )

    parser.add_argument(
        "--regenerate",
        dest="regenerate",
        action="store_true",
        help="强制重新生成（覆盖已有文件）",
    )

    args = parser.parse_args(argv)

    # 设置随机种子
    random.seed(args.seed)
    print(f"随机种子: {args.seed}")

    # 加载路径模板
    template_path = Path(args.template)
    if not template_path.exists():
        print(f"错误: 模板文件不存在: {args.template}", file=sys.stderr)
        return 1

    print(f"加载路径模板: {args.template}")
    path = load_path_template(args.template)
    print(f"路径: {path.name} (ID: {path.id})")

    # 创建输出目录
    output_path = Path(args.output)
    output_path.mkdir(parents=True, exist_ok=True)

    # 定义变异类型分布
    # 10 个患者：3个正常、3个延迟、2个缺失、2个额外
    variation_types = ["normal"] * 3 + ["delay"] * 3 + ["missing"] * 2 + ["extra"] * 2
    if args.num_patients > 10:
        # 如果需要更多患者，补充正常类型
        variation_types.extend(["normal"] * (args.num_patients - 10))

    random.shuffle(variation_types)
    variation_types = variation_types[:args.num_patients]

    # 生成轨迹
    print(f"\n开始生成 {args.num_patients} 个患者轨迹...")

    all_results = []
    all_expected = []

    base_date = datetime(2024, 3, 1)

    for i in range(args.num_patients):
        patient_id = generate_patient_id(i + 1)
        var_type = variation_types[i % len(variation_types)]

        # 为每个患者生成稍微不同的入院日期
        patient_base_date = base_date + timedelta(days=i * 2)

        rows, expected = generate_trajectory_for_patient(
            path=path,
            patient_id=patient_id,
            base_date=patient_base_date,
            variation_type=var_type,
        )

        # 写入文件
        csv_file = output_path / f"sample_{patient_id}.csv"
        write_csv(csv_file, rows)

        print(f"  患者 {patient_id}: {var_type} ({len(rows)} 事件) -> {csv_file.name}")

        all_results.append({
            "patient_id": patient_id,
            "variation_type": var_type,
            "events_count": len(rows),
            "csv_file": csv_file.name,
        })

        all_expected.append(expected)

    # 生成预期结果文件
    expected_file = output_path / "expected_results.json"
    with open(expected_file, "w", encoding="utf-8") as f:
        json.dump({
            "generated_at": datetime.now().isoformat(),
            "total_patients": args.num_patients,
            "path_id": path.id,
            "path_name": path.name,
            "variation_distribution": {
                "normal": variation_types.count("normal"),
                "delay": variation_types.count("delay"),
                "missing": variation_types.count("missing"),
                "extra": variation_types.count("extra"),
            },
            "patients": all_expected,
        }, f, ensure_ascii=False, indent=2)

    print(f"\n完成! 共生成 {args.num_patients} 个患者轨迹")
    print(f"输出目录: {output_path.absolute()}")
    print(f"\n生成的文件:")
    print(f"  - 轨迹 CSV 文件: {args.num_patients} 个")
    print(f"  - 预期结果: {expected_file.name}")

    # 生成总结
    summary = {
        "total_patients": args.num_patients,
        "variation_types": {},
    }
    for var_type in ["normal", "delay", "missing", "extra"]:
        summary["variation_types"][var_type] = variation_types.count(var_type)

    print(f"\n变异类型分布:")
    for var_type, count in summary["variation_types"].items():
        print(f"  {var_type}: {count}")

    return 0


if __name__ == "__main__":
    sys.exit(main())