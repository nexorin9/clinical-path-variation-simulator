# CLI 速查卡

## 基础用法

```bash
# 基本变异检测
python -m src.main -t templates/ami_cp.yaml --trajectory data/patient.csv

# 批量处理目录
python -m src.main -t templates/ami_cp.yaml --trajectory data/samples/

# 输出到文件
python -m src.main -t templates/ami_cp.yaml --trajectory data/ -o csv --output-dir output/
```

## 输出格式

| 参数 | 说明 |
|------|------|
| `-o cli` | 命令行输出（默认） |
| `-o csv` | CSV 格式导出 |
| `-o json` | JSON 格式导出 |
| `-o html` | HTML 报告 |
| `-o all` | 全部格式 |

## 常用选项

| 选项 | 说明 |
|------|------|
| `-v, --verbose` | 显示详细输出 |
| `-q, --quiet` | 静默模式（仅最终统计） |
| `-l, --lang zh/en` | 输出语言 |
| `--analyze-trends` | 生成趋势分析报告 |
| `-p, --parallel` | 启用并行处理 |
| `-j, --jobs N` | 并行工作线程数 |

## 时间窗口容差

```bash
# 设置时间窗口容差（天）
python -m src.main -t templates/ami_cp.yaml --trajectory data/ -w 2

# 设置合理变异编码白名单
python -m src.main -t templates/ami_cp.yaml --trajectory data/ -r CODE1,CODE2
```

## 完整示例

```bash
# 批量处理 + 多格式导出 + 趋势分析 + 并行
python -m src.main \
  -t templates/ami_cp.yaml \
  --trajectory data/samples/ \
  -o all \
  --output-dir output/ \
  --analyze-trends \
  -p \
  -j 4 \
  -v
```

## 配置热重载

```bash
# 启用配置文件热重载（监控配置文件变化）
python -m src.main -t templates/ami_cp.yaml --trajectory data/ --reload-config
```

## 调试选项

```bash
# 全链路追踪（详细调试日志）
python -m src.main -t templates/ami_cp.yaml --trajectory data/ --trace

# 自定义日志级别
python -m src.main -t templates/ami_cp.yaml --trajectory data/ --log-level DEBUG
```