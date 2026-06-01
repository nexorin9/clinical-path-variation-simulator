"""HTML 可视化报告生成器

生成单患者路径时间线 HTML 可视化页面，包含标准路径 vs 实际轨迹对照。
支持交互式时间线（悬停显示操作详情）。
"""

import os
from datetime import datetime
from typing import Any

from report_model import Variation, VariationReport, VariationSeverity, VariationType


# 严重程度颜色映射
SEVERITY_COLORS = {
    VariationSeverity.REASONABLE: "#4CAF50",       # 绿色 - 合理变异
    VariationSeverity.EXECUTION_MISS: "#FF9800",    # 橙色 - 执行遗漏
    VariationSeverity.QUALITY_ISSUE: "#F44336",     # 红色 - 疑似质控问题
}

# 变异类型颜色映射
VARIATION_TYPE_COLORS = {
    VariationType.MISSING: "#F44336",       # 红色 - 缺失
    VariationType.DELAYED: "#FF9800",      # 橙色 - 延迟
    VariationType.EXTRA: "#2196F3",        # 蓝色 - 额外
    VariationType.REORDERED: "#9C27B0",    # 紫色 - 顺序错误
    VariationType.TIME_WINDOW: "#FF9800",   # 橙色 - 时间窗口违规
}

# 操作类型图标
OPERATION_TYPE_ICONS = {
    "examination": "🔍",
    "lab_test": "🧪",
    "treatment": "💉",
    "nursing": "🩺",
    "medication": "💊",
    "surgery": "🏥",
    "assessment": "📋",
    "education": "📖",
    "discharge": "🚪",
}


def _get_severity_label(severity: VariationSeverity) -> str:
    """获取严重程度中文标签"""
    labels = {
        VariationSeverity.REASONABLE: "合理变异",
        VariationSeverity.EXECUTION_MISS: "执行遗漏",
        VariationSeverity.QUALITY_ISSUE: "疑似质控问题",
    }
    return labels.get(severity, "未知")


def _get_variation_type_label(var_type: VariationType) -> str:
    """获取变异类型中文标签"""
    labels = {
        VariationType.MISSING: "缺失",
        VariationType.DELAYED: "延迟",
        VariationType.EXTRA: "额外",
        VariationType.REORDERED: "顺序错误",
        VariationType.TIME_WINDOW: "时间窗口",
    }
    return labels.get(var_type, "未知")


def _generate_css() -> str:
    """生成内联 CSS 样式"""
    return """
    * {
        margin: 0;
        padding: 0;
        box-sizing: border-box;
    }

    body {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
        background-color: #f5f7fa;
        color: #333;
        line-height: 1.6;
        padding: 20px;
    }

    .container {
        max-width: 1200px;
        margin: 0 auto;
        background: white;
        border-radius: 12px;
        box-shadow: 0 2px 12px rgba(0,0,0,0.1);
        overflow: hidden;
    }

    .header {
        background: linear-gradient(135deg, #1976D2 0%, #42A5F5 100%);
        color: white;
        padding: 30px;
    }

    .header h1 {
        font-size: 24px;
        margin-bottom: 10px;
    }

    .header .patient-info {
        display: flex;
        gap: 30px;
        font-size: 14px;
        opacity: 0.9;
    }

    .summary-cards {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        gap: 20px;
        padding: 25px;
        background: #fafbfc;
        border-bottom: 1px solid #e8e8e8;
    }

    .card {
        background: white;
        border-radius: 8px;
        padding: 20px;
        box-shadow: 0 1px 4px rgba(0,0,0,0.08);
    }

    .card-label {
        font-size: 12px;
        color: #666;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-bottom: 8px;
    }

    .card-value {
        font-size: 28px;
        font-weight: 600;
        color: #333;
    }

    .card-value.warning { color: #FF9800; }
    .card-value.danger { color: #F44336; }
    .card-value.success { color: #4CAF50; }

    .content {
        padding: 25px;
    }

    .section-title {
        font-size: 18px;
        color: #333;
        margin-bottom: 20px;
        padding-bottom: 10px;
        border-bottom: 2px solid #1976D2;
    }

    .timeline-container {
        position: relative;
        padding: 20px 0;
    }

    .timeline-header {
        display: flex;
        background: #f8f9fa;
        border-radius: 8px;
        padding: 15px 20px;
        margin-bottom: 20px;
        font-size: 13px;
        color: #666;
    }

    .timeline-header .legend {
        display: flex;
        gap: 20px;
        flex-wrap: wrap;
    }

    .legend-item {
        display: flex;
        align-items: center;
        gap: 6px;
    }

    .legend-dot {
        width: 12px;
        height: 12px;
        border-radius: 50%;
    }

    .legend-dot.completed { background: #4CAF50; }
    .legend-dot.missing { background: #F44336; }
    .legend-dot.delayed { background: #FF9800; }
    .legend-dot.extra { background: #2196F3; }

    .phase-block {
        margin-bottom: 30px;
        background: #fafbfc;
        border-radius: 10px;
        padding: 20px;
    }

    .phase-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 15px;
        padding-bottom: 10px;
        border-bottom: 1px solid #e0e0e0;
    }

    .phase-name {
        font-size: 16px;
        font-weight: 600;
        color: #1976D2;
    }

    .phase-days {
        font-size: 13px;
        color: #888;
    }

    .operations-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
        gap: 12px;
    }

    .operation-card {
        background: white;
        border-radius: 8px;
        padding: 15px;
        border-left: 4px solid #4CAF50;
        box-shadow: 0 1px 3px rgba(0,0,0,0.06);
        transition: transform 0.2s, box-shadow 0.2s;
        cursor: pointer;
    }

    .operation-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
    }

    .operation-card.missing {
        border-left-color: #F44336;
        background: #fff5f5;
    }

    .operation-card.delayed {
        border-left-color: #FF9800;
        background: #fffaf0;
    }

    .operation-card.extra {
        border-left-color: #2196F3;
        background: #f0f7ff;
    }

    .operation-card.reordered {
        border-left-color: #9C27B0;
        background: #faf5ff;
    }

    .operation-header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        margin-bottom: 8px;
    }

    .operation-code {
        font-size: 11px;
        color: #888;
        font-family: monospace;
    }

    .operation-status {
        font-size: 11px;
        padding: 2px 8px;
        border-radius: 10px;
        font-weight: 500;
    }

    .operation-status.completed {
        background: #E8F5E9;
        color: #2E7D32;
    }

    .operation-status.missing {
        background: #FFEBEE;
        color: #C62828;
    }

    .operation-status.delayed {
        background: #FFF3E0;
        color: #E65100;
    }

    .operation-status.extra {
        background: #E3F2FD;
        color: #1565C0;
    }

    .operation-name {
        font-size: 14px;
        font-weight: 500;
        color: #333;
        margin-bottom: 6px;
    }

    .operation-meta {
        display: flex;
        gap: 15px;
        font-size: 12px;
        color: #666;
    }

    .operation-meta span {
        display: flex;
        align-items: center;
        gap: 4px;
    }

    .tooltip {
        display: none;
        position: absolute;
        background: #333;
        color: white;
        padding: 12px 16px;
        border-radius: 8px;
        font-size: 13px;
        max-width: 300px;
        z-index: 100;
        box-shadow: 0 4px 12px rgba(0,0,0,0.2);
    }

    .tooltip.visible {
        display: block;
    }

    .tooltip::before {
        content: '';
        position: absolute;
        top: -8px;
        left: 20px;
        border-left: 8px solid transparent;
        border-right: 8px solid transparent;
        border-bottom: 8px solid #333;
    }

    .variations-section {
        margin-top: 30px;
    }

    .variations-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 14px;
    }

    .variations-table th,
    .variations-table td {
        padding: 12px 15px;
        text-align: left;
        border-bottom: 1px solid #e8e8e8;
    }

    .variations-table th {
        background: #f8f9fa;
        font-weight: 600;
        color: #333;
    }

    .variations-table tr:hover {
        background: #fafbfc;
    }

    .severity-badge {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 12px;
        font-size: 12px;
        font-weight: 500;
    }

    .severity-badge.reasonable {
        background: #E8F5E9;
        color: #2E7D32;
    }

    .severity-badge.execution-miss {
        background: #FFF3E0;
        color: #E65100;
    }

    .severity-badge.quality-issue {
        background: #FFEBEE;
        color: #C62828;
    }

    .footer {
        text-align: center;
        padding: 20px;
        color: #888;
        font-size: 12px;
        background: #fafbfc;
        border-top: 1px solid #e8e8e8;
    }
    """


def _generate_patient_summary_js() -> str:
    """生成患者汇总信息 JavaScript"""
    return """
    document.addEventListener('DOMContentLoaded', function() {
        // 为所有操作卡片添加工具提示
        const cards = document.querySelectorAll('.operation-card');
        cards.forEach(card => {
            card.addEventListener('mouseenter', function(e) {
                const tooltip = this.querySelector('.tooltip');
                if (tooltip) {
                    tooltip.classList.add('visible');
                    // 调整位置避免超出视口
                    const rect = this.getBoundingClientRect();
                    if (rect.right + 300 > window.innerWidth) {
                        tooltip.style.left = 'auto';
                        tooltip.style.right = '0';
                    }
                }
            });
            card.addEventListener('mouseleave', function() {
                const tooltip = this.querySelector('.tooltip');
                if (tooltip) {
                    tooltip.classList.remove('visible');
                }
            });
        });
    });
    """


def _build_operation_card(
    op: dict[str, Any],
    planned_day: int,
    actual_day: int | None,
    status: str,
    variation: Variation | None,
    path_def: dict[str, Any] | None = None
) -> str:
    """构建单个操作卡片 HTML

    Args:
        op: 操作信息字典
        planned_day: 计划执行日
        actual_day: 实际执行日（如果有）
        status: 状态 completed/missing/delayed/extra
        variation: 变异信息（如果有）
        path_def: 路径定义信息（可选）
    """
    code = op.get("code", "")
    name = op.get("name", "")
    op_type = op.get("operation_type", "")
    icon = OPERATION_TYPE_ICONS.get(op_type, "📋")
    department = op.get("department", "")

    # 确定卡片类名
    card_class = f"operation-card {status}"

    # 状态标签
    status_labels = {
        "completed": "已完成",
        "missing": "缺失",
        "delayed": "延迟",
        "extra": "额外",
    }
    status_label = status_labels.get(status, status)

    # 渲染tooltip内容
    tooltip_content = ""
    if variation:
        tooltip_content = f"""
        <div class="tooltip">
            <strong>变异详情</strong><br>
            类型: {_get_variation_type_label(variation.variation_type)}<br>
            严重程度: {_get_severity_label(variation.severity)}<br>
            {f"延迟天数: {variation.delay_days}" if variation.delay_days else ""}
            {f"<br>描述: {variation.description}" if variation.description else ""}
        </div>
        """

    # 计算显示的时间信息
    if actual_day is not None:
        day_info = f"实际: 第{actual_day}天"
        if planned_day != actual_day:
            day_info += f" (计划: 第{planned_day}天)"
    else:
        day_info = f"计划: 第{planned_day}天"

    return f"""
    <div class="{card_class}">
        <div class="operation-header">
            <span class="operation-code">{code}</span>
            <span class="operation-status {status}">{status_label}</span>
        </div>
        <div class="operation-name">{icon} {name}</div>
        <div class="operation-meta">
            <span>📅 {day_info}</span>
            {f'<span>🏥 {department}</span>' if department else ''}
        </div>
        {tooltip_content}
    </div>
    """


def generate_patient_timeline_html(
    report: VariationReport,
    path_def: dict[str, Any],
    trajectory_events: list[dict[str, Any]]
) -> str:
    """生成单患者路径时间线 HTML 页面

    Args:
        report: 变异检测报告
        path_def: 路径定义字典（包含 phases 和 operations）
        trajectory_events: 患者轨迹事件列表

    Returns:
        HTML 字符串
    """
    # 构建操作状态映射 (code -> actual_day)
    actual_days_map: dict[str, int] = {}
    for event in trajectory_events:
        code = event.get("operation_code", "").strip()
        day = event.get("actual_day")
        if code and day is not None:
            actual_days_map[code] = day

    # 构建已完成操作的集合
    completed_ops = {code.strip() for code in actual_days_map.keys()}

    # 收集变异信息 (code -> Variation)
    variation_map: dict[str, Variation] = {}
    for v in report.variations:
        if v.operation_code:
            variation_map[v.operation_code.strip()] = v

    # 生成阶段卡片
    phases_html = []
    for phase in path_def.get("phases", []):
        phase_name = phase.get("name", "")
        phase_type = phase.get("phase_type", "")
        start_day = phase.get("start_day", 0)
        end_day = phase.get("end_day", 0)

        operations_html = []
        for op in phase.get("operations", []):
            code = op.get("code", "")
            planned_day_start = op.get("min_day", 0)
            planned_day_end = op.get("max_day", planned_day_start)

            # 确定状态
            actual_day = actual_days_map.get(code)
            variation = variation_map.get(code)

            if actual_day is not None:
                if variation and variation.variation_type == VariationType.DELAYED:
                    status = "delayed"
                else:
                    status = "completed"
            elif variation and variation.variation_type == VariationType.MISSING:
                status = "missing"
            elif variation and variation.variation_type == VariationType.EXTRA:
                status = "extra"
            else:
                status = "missing"

            # 计划日期显示（取范围）
            if planned_day_start == planned_day_end:
                planned = planned_day_start
            else:
                planned = f"{planned_day_start}-{planned_day_end}"

            operations_html.append(
                _build_operation_card(op, planned, actual_day, status, variation)
            )

        if operations_html:
            phases_html.append(f"""
            <div class="phase-block">
                <div class="phase-header">
                    <span class="phase-name">🏁 {phase_name}</span>
                    <span class="phase-days">第{start_day}-{end_day}天</span>
                </div>
                <div class="operations-grid">
                    {"".join(operations_html)}
                </div>
            </div>
            """)

    # 生成变异详情表格
    variations_table_rows = []
    for v in report.variations:
        severity_key = v.severity.value.replace("_", "-")
        variations_table_rows.append(f"""
        <tr>
            <td>{v.operation_code}</td>
            <td>{v.operation_name}</td>
            <td>{_get_variation_type_label(v.variation_type)}</td>
            <td>
                <span class="severity-badge {severity_key}">
                    {_get_severity_label(v.severity)}
                </span>
            </td>
            <td>{v.description or "-"}</td>
        </tr>
        """)

    variations_section = ""
    if variations_table_rows:
        variations_section = f"""
        <div class="variations-section">
            <h3 class="section-title">⚠️ 变异详情</h3>
            <table class="variations-table">
                <thead>
                    <tr>
                        <th>操作编码</th>
                        <th>操作名称</th>
                        <th>变异类型</th>
                        <th>严重程度</th>
                        <th>说明</th>
                    </tr>
                </thead>
                <tbody>
                    {"".join(variations_table_rows)}
                </tbody>
            </table>
        </div>
        """

    # 统计卡片
    total_ops = report.total_required_operations
    completed = report.completed_operations
    missing = report.missing_operations
    delayed = report.delayed_operations
    extra = report.extra_operations
    completion_rate = (completed / total_ops * 100) if total_ops > 0 else 0

    # 生成 HTML
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>临床路径变异报告 - {report.patient_id}</title>
    <style>
    {_generate_css()}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🏥 临床路径变异分析报告</h1>
            <div class="patient-info">
                <span>👤 患者ID: {report.patient_id}</span>
                <span>📋 路径: {report.path_name}</span>
                <span>📊 生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M")}</span>
            </div>
        </div>

        <div class="summary-cards">
            <div class="card">
                <div class="card-label">完成率</div>
                <div class="card-value {'success' if completion_rate >= 80 else 'warning' if completion_rate >= 60 else 'danger'}">
                    {completion_rate:.1f}%
                </div>
            </div>
            <div class="card">
                <div class="card-label">已完成操作</div>
                <div class="card-value success">{completed}</div>
            </div>
            <div class="card">
                <div class="card-label">缺失操作</div>
                <div class="card-value {'danger' if missing > 0 else ''}">{missing}</div>
            </div>
            <div class="card">
                <div class="card-label">延迟操作</div>
                <div class="card-value {'warning' if delayed > 0 else ''}">{delayed}</div>
            </div>
            <div class="card">
                <div class="card-label">额外操作</div>
                <div class="card-value">{extra}</div>
            </div>
            <div class="card">
                <div class="card-label">总变异数</div>
                <div class="card-value {'danger' if len(report.variations) > 0 else ''}">{len(report.variations)}</div>
            </div>
        </div>

        <div class="content">
            <h3 class="section-title">📅 执行时间线</h3>

            <div class="timeline-header">
                <div class="legend">
                    <div class="legend-item">
                        <span class="legend-dot completed"></span>
                        <span>已完成</span>
                    </div>
                    <div class="legend-item">
                        <span class="legend-dot missing"></span>
                        <span>缺失</span>
                    </div>
                    <div class="legend-item">
                        <span class="legend-dot delayed"></span>
                        <span>延迟</span>
                    </div>
                    <div class="legend-item">
                        <span class="legend-dot extra"></span>
                        <span>额外</span>
                    </div>
                </div>
            </div>

            <div class="timeline-container">
                {"".join(phases_html)}
            </div>

            {variations_section}
        </div>

        <div class="footer">
            临床路径变异模拟器 | Clinical Path Variation Simulator<br>
            本报告仅供参考，实际临床决策请遵循专业医疗判断
        </div>
    </div>

    <script>
    {_generate_patient_summary_js()}
    </script>
</body>
</html>"""

    return html


def save_html_report(
    report: VariationReport,
    path_def: dict[str, Any],
    trajectory_events: list[dict[str, Any]],
    output_path: str
) -> None:
    """保存 HTML 报告到文件

    Args:
        report: 变异检测报告
        path_def: 路径定义字典
        trajectory_events: 患者轨迹事件列表
        output_path: 输出文件路径
    """
    html_content = generate_patient_timeline_html(report, path_def, trajectory_events)

    # 确保输出目录存在
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_content)
