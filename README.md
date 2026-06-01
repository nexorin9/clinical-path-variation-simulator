# 临床路径变异模拟器

将患者实际执行轨迹与标准临床路径做对比，输出路径变异说明供质控员复核。

## 功能特性

- **路径定义解析器**：解析 YAML 格式的临床路径定义文件
- **患者轨迹解析器**：解析患者执行轨迹 CSV 文件
- **变异检测引擎**：检测时间窗口校验、顺序校验、缺失检测、额外操作检测
- **Rich CLI 报告生成器**：彩色 CLI 输出，包含进度条、表格、摘要统计
- **多格式导出**：支持 CSV、HTML、JSON 格式导出
- **趋势分析**：批量处理时输出高发变异操作、变异集中科室等统计
- **配置化管理**：支持自定义变异检测规则、合理变异判定、编码映射

## 安装

### 环境要求

- Python 3.9 或更高版本
- pip 包管理器

### 安装步骤

1. **克隆项目或下载源码**

```bash
git clone <repository-url>
cd clinical-path-variation-simulator
```

2. **创建虚拟环境（推荐）**

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/macOS
source venv/bin/activate
```

3. **安装依赖**

```bash
pip install -r requirements.txt
```

### 依赖说明

| 依赖包 | 版本 | 说明 |
|--------|------|------|
| pyyaml | ≥6.0 | 解析路径定义 YAML 文件 |
| rich | ≥13.0 | CLI 彩色输出和表格渲染 |
| pytest | ≥7.0 | 单元测试框架（开发依赖） |

## 输入文件格式

### 路径模板 YAML 格式

路径模板定义标准临床路径的阶段划分和操作顺序。

```yaml
name: 急性心肌梗死临床路径
code: AMI_CP
description: 急性心肌梗死（STEMI）临床路径标准
phases:
  - name: 急诊评估
    day_range: [0, 1]
    description: 入院后急诊评估阶段
    operations:
      - code: ECG001
        name: 心电图检查
        expected_duration_hours: 2
        mandatory: true
      - code: LAB001
        name: 心肌酶谱检测
        expected_duration_hours: 3
        mandatory: true
      - code: CT001
        name: 胸部X光
        expected_duration_hours: 1
        mandatory: false

  - name: 冠脉造影
    day_range: [1, 3]
    description: 冠脉造影评估阶段
    operations:
      - code: CAG001
        name: 冠状动脉造影
        expected_duration_hours: 1
        mandatory: true
      - code: PCI001
        name: PCI（经皮冠状动脉介入治疗）
        expected_duration_hours: 2
        mandatory: false

  - name: 术后监护
    day_range: [3, 7]
    description: 术后重症监护阶段
    operations:
      - code: MON001
        name: 心电监护
        expected_duration_hours: 24
        mandatory: true
      - code: MED001
        name: 抗血小板治疗
        expected_duration_hours: 0
        mandatory: true

  - name: 出院评估
    day_range: [7, 10]
    description: 出院前评估阶段
    operations:
      - code: ECO001
        name: 出院评估
        expected_duration_hours: 2
        mandatory: true
      - code: MED002
        name: 出院用药指导
        expected_duration_hours: 1
        mandatory: true
```

**YAML 字段说明：**

| 字段 | 必填 | 说明 |
|------|------|------|
| name | 是 | 路径名称 |
| code | 是 | 路径编码（唯一标识） |
| description | 否 | 路径描述 |
| phases | 是 | 阶段列表 |
| phases[].name | 是 | 阶段名称 |
| phases[].day_range | 是 | 阶段天数范围 [开始, 结束] |
| phases[].description | 否 | 阶段描述 |
| phases[].operations | 是 | 操作列表 |
| phases[].operations[].code | 是 | 操作编码 |
| phases[].operations[].name | 是 | 操作名称 |
| phases[].operations[].expected_duration_hours | 是 | 预期持续时长（小时） |
| phases[].operations[].mandatory | 否 | 是否必做（默认 true） |

### 患者轨迹 CSV 格式

患者轨迹记录实际执行的操作，用于与标准路径对比。

```csv
patient_id,operation_code,operation_name,execution_time,executor,department,notes
P001,ECG001,心电图检查,2024-01-15 09:00:00,护士张三,急诊科,无异常
P001,LAB001,心肌酶谱检测,2024-01-15 11:30:00,护士李四,检验科,无异常
P001,CAG001,冠状动脉造影,2024-01-16 14:00:00,医生王五,心内科,示左前降支狭窄70%
P001,PCI001,PCI（经皮冠状动脉介入治疗）,2024-01-16 16:30:00,医生王五,心内科,置入支架1枚
P001,MON001,心电监护,2024-01-16 17:00:00,护士赵六,ICU,持续24小时
P001,MED001,抗血小板治疗,2024-01-17 08:00:00,护士赵六,ICU,常规剂量
P001,ECO001,出院评估,2024-01-23 10:00:00,医生王五,心内科,符合出院标准
P001,MED002,出院用药指导,2024-01-23 11:00:00,护士张三,心内科,已告知
```

**CSV 字段说明：**

| 字段 | 必填 | 说明 |
|------|------|------|
| patient_id | 是 | 患者唯一标识 |
| operation_code | 是 | 操作编码（对应路径模板中的 code） |
| operation_name | 否 | 操作名称（用于显示） |
| execution_time | 是 | 执行时间（YYYY-MM-DD HH:MM:SS 格式） |
| executor | 否 | 执行人 |
| department | 否 | 执行科室 |
| notes | 否 | 备注说明 |

## 命令行参数详解

### 基础参数

| 参数 | 缩写 | 说明 | 默认值 |
|------|------|------|--------|
| --template | -t | 路径模板 YAML 文件路径 | 必填 |
| --trajectory | -i | 患者轨迹 CSV 文件或目录 | 必填 |
| --output-format | -f | 输出格式：cli/csv/html/json | cli |
| --output-dir | -o | 输出目录 | ./output |

### 批量处理参数

| 参数 | 缩写 | 说明 |
|------|------|------|
| --batch | -b | 启用批量处理模式 |
| --input-dir | -d | 输入目录（批量模式） |
| --summary-only | -s | 仅显示汇总，不显示单患者详情 |
| --analyze-trends | -a | 启用趋势分析 |

### 配置参数

| 参数 | 缩写 | 说明 |
|------|------|------|
| --config | -c | 自定义配置文件路径 |
| --lang | -l | 报告语言：zh/en |
| --log-level | -v | 日志级别：DEBUG/INFO/WARNING/ERROR |

### 性能参数

| 参数 | 缩写 | 说明 |
|------|------|------|
| --parallel | -p | 并行处理线程数 |
| --memory-limit | -m | 内存限制（MB） |

### 其他参数

| 参数 | 缩写 | 说明 |
|------|------|------|
| --help | -h | 显示帮助信息 |
| --version | -V | 显示版本信息 |
| --mkdir | | 自动创建输出目录 |
| --trace | | 启用全链路追踪日志 |

## 使用示例

### 示例 1：正常轨迹分析

分析患者正常执行临床路径的情况：

```bash
python -m src.main \
  --template templates/ami_cp.yaml \
  --trajectory data/patient_trajectory_001.csv \
  --output-format cli
```

**预期输出：**
- 患者 P001 执行轨迹与标准路径对比
- 显示各阶段执行情况
- 无变异或少量合理变异

### 示例 2：带变异轨迹分析

分析包含变异的患者轨迹：

```bash
python -m src.main \
  --template templates/ami_cp.yaml \
  --trajectory data/patient_trajectory_002.csv \
  --output-format cli \
  --verbose
```

**示例 2 输出说明：**
- 冠脉造影延迟（超出 day_range [1,3]）
- 标记为 DELAYED 变异
- 显示延迟天数

### 示例 3：批量处理模式

批量分析目录下的所有轨迹文件：

```bash
python -m src.main \
  --template templates/ami_cp.yaml \
  --trajectory data/samples/ \
  --batch \
  --output-format csv \
  --output-dir output/batch_results/
```

**预期输出：**
- 批量处理进度条
- 汇总统计（总患者数、变异总数、各类型占比）
- 单患者详细 CSV 文件

### 示例 4：趋势分析

对批量数据进行分析，输出高发变异统计：

```bash
python -m src.main \
  --template templates/ami_cp.yaml \
  --trajectory data/samples/ \
  --batch \
  --analyze-trends \
  --output-format cli
```

**趋势分析输出：**
- 高发变异操作 TOP 5
- 变异集中科室分布
- 变异类型分布饼图
- 月度变异趋势

### 示例 5：HTML 可视化报告

生成单患者路径时间线 HTML 可视化：

```bash
python -m src.main \
  --template templates/ami_cp.yaml \
  --trajectory data/patient_trajectory_003.csv \
  --output-format html \
  --output-dir output/html_reports/
```

**HTML 报告包含：**
- 标准路径 vs 实际轨迹时间线
- 变异点标注（红色高亮）
- 操作详情悬停提示

## 配置

配置文件位于 `config/` 目录下：

### variation_rules.yaml - 变异检测规则

```yaml
# 时间窗口容差（天）
window_tolerance_days: 0.5

# 合理变异允许的操作列表
reasonable_variations:
  - code: LAB001
    reason: 急诊优先抢救可跳过
  - code: CT001
    reason: 影像设备占用时顺延

# 变异严重程度阈值
severity_thresholds:
  delayed_hours_critical: 72
  delayed_hours_warning: 24
  delayed_hours_notice: 6
```

### reasonable_variations.yaml - 合理变异判定

```yaml
rules:
  - condition:
      comorbidity: ["糖尿病", "高血压"]
    skip_operations: ["CT001"]
    reason: 合并症患者简化检查

  - condition:
      age_range: [75, 100]
    adjust_window:
      ECG001: 4  # 心电图时间窗口延长到4小时
      LAB001: 6
    reason: 高龄患者检查时间延长
```

### code_mapping.yaml - 操作编码映射

解决 HIS 操作编码与路径模板编码不一致问题：

```yaml
mappings:
  - source_code: HIS_ECG001
    target_code: ECG001
    source_name: 心电图(12导联)
    target_name: 心电图检查

  - source_code: LIS_LAB001
    target_code: LAB001
    source_name: 心肌酶五项
    target_name: 心肌酶谱检测
```

## 常见问题 FAQ

### Q1: 轨迹文件时间格式有什么要求？

支持以下时间格式：
- `YYYY-MM-DD HH:MM:SS`（推荐）
- `YYYY-MM-DD HH:MM`
- `YYYY-MM-DD`

### Q2: 如何处理编码不一致问题？

在 `config/code_mapping.yaml` 中配置编码映射关系，程序会自动转换。

### Q3: 合理变异如何判定？

在 `config/reasonable_variations.yaml` 中配置判定规则，包含患者特征条件匹配。

### Q4: 批量处理支持子目录递归吗？

支持。使用 `--input-dir` 参数指定目录，程序会递归扫描所有子目录。

### Q5: 输出文件被占用怎么办？

使用 `--mkdir` 参数，程序会在输出冲突时自动创建带时间戳的新文件名。

### Q6: 如何查看完整日志？

使用 `--log-level DEBUG` 参数查看完整处理日志，日志文件保存在 `logs/` 目录。

### Q7: HTML 报告无法显示中文？

确保系统安装了支持中文的字体，Windows 系统需确认系统字体目录有中文字体。

### Q8: 并行处理是否有性能限制？

建议并行度不超过 CPU 核心数的 2 倍，过高的并行度可能导致内存占用增加。

## 项目结构

```
clinical-path-variation-simulator/
├── src/
│   ├── main.py              # 主入口
│   ├── path_model.py        # 路径定义模型
│   ├── trajectory_model.py # 患者轨迹模型
│   ├── variation_engine.py  # 变异检测引擎
│   ├── report_model.py      # 报告数据模型
│   ├── cli_reporter.py      # CLI 报告渲染器
│   ├── csv_exporter.py      # CSV 导出
│   ├── html_reporter.py     # HTML 报告生成
│   ├── json_exporter.py     # JSON 导出
│   ├── trend_analyzer.py    # 趋势分析
│   ├── config_manager.py    # 配置管理
│   ├── code_mapper.py       # 编码映射
│   ├── defaults.py          # 默认配置
│   ├── i18n.py              # 多语言支持
│   └── logger.py            # 日志模块
├── config/
│   ├── variation_rules.yaml
│   ├── reasonable_variations.yaml
│   └── code_mapping.yaml
├── data/
│   ├── patient_trajectory_001.csv
│   ├── patient_trajectory_002.csv
│   └── patient_trajectory_003.csv
├── templates/
│   ├── ami_cp.yaml
│   ├── cholecystitis_cp.yaml
│   └── cap_cp.yaml
├── tests/
│   ├── test_path_model.py
│   ├── test_trajectory_model.py
│   ├── test_variation_engine.py
│   ├── test_csv_exporter.py
│   ├── test_cli_reporter.py
│   └── conftest.py
├── scripts/
│   ├── validate_template.py
│   └── generate_trajectory.py
├── docs/
│   └── cheatsheet.md
├── requirements.txt
├── pytest.ini
└── README.md
```

## License

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |