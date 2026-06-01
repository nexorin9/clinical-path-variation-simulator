# Clinical Pathway Variation Simulator

Compare patient actual execution trajectories with standard clinical pathways and output pathway variation explanations for quality control personnel review.

## Features

- **Path Definition Parser**: Parses YAML-formatted clinical pathway definition files
- **Patient Trajectory Parser**: Parses patient execution trajectory CSV files
- **Variation Detection Engine**: Performs time window validation, sequence validation, missing detection, and extra operation detection
- **Rich CLI Reporter**: Colorful CLI output with progress bars, tables, and summary statistics
- **Multi-format Export**: Supports CSV, HTML, and JSON format export
- **Trend Analysis**: Outputs high-frequency variation operations and department distribution statistics during batch processing
- **Configuration Management**: Supports custom variation detection rules, reasonable variation determination, and code mapping

## Installation

### Requirements

- Python 3.9 or higher
- pip package manager

### Installation Steps

1. **Clone the project or download the source code**

```bash
git clone <repository-url>
cd clinical-path-variation-simulator
```

2. **Create a virtual environment (recommended)**

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/macOS
source venv/bin/activate
```

3. **Install dependencies**

```bash
pip install -r requirements.txt
```

### Dependencies

| Package | Version | Description |
|---------|---------|-------------|
| pyyaml | ≥6.0 | Parses pathway definition YAML files |
| rich | ≥13.0 | CLI colorful output and table rendering |
| pytest | ≥7.0 | Unit testing framework (dev dependency) |

## Input File Formats

### Pathway Template YAML Format

The pathway template defines the stage division and operation sequence of a standard clinical pathway.

```yaml
name: Acute Myocardial Infarction Clinical Pathway
code: AMI_CP
description: Standard clinical pathway for STEMI
phases:
  - name: Emergency Assessment
    day_range: [0, 1]
    description: Post-admission emergency assessment phase
    operations:
      - code: ECG001
        name: ECG Examination
        expected_duration_hours: 2
        mandatory: true
      - code: LAB001
        name: Cardiac Enzyme Test
        expected_duration_hours: 3
        mandatory: true
      - code: CT001
        name: Chest X-ray
        expected_duration_hours: 1
        mandatory: false

  - name: Coronary Angiography
    day_range: [1, 3]
    description: Coronary angiography evaluation phase
    operations:
      - code: CAG001
        name: Coronary Angiography
        expected_duration_hours: 1
        mandatory: true
      - code: PCI001
        name: PCI (Percutaneous Coronary Intervention)
        expected_duration_hours: 2
        mandatory: false

  - name: Postoperative Monitoring
    day_range: [3, 7]
    description: Postoperative intensive care phase
    operations:
      - code: MON001
        name: Cardiac Monitoring
        expected_duration_hours: 24
        mandatory: true
      - code: MED001
        name: Antiplatelet Therapy
        expected_duration_hours: 0
        mandatory: true

  - name: Discharge Assessment
    day_range: [7, 10]
    description: Pre-discharge evaluation phase
    operations:
      - code: ECO001
        name: Discharge Assessment
        expected_duration_hours: 2
        mandatory: true
      - code: MED002
        name: Discharge Medication Guidance
        expected_duration_hours: 1
        mandatory: true
```

**YAML Field Description:**

| Field | Required | Description |
|-------|----------|-------------|
| name | Yes | Pathway name |
| code | Yes | Pathway code (unique identifier) |
| description | No | Pathway description |
| phases | Yes | Stage list |
| phases[].name | Yes | Stage name |
| phases[].day_range | Yes | Stage day range [start, end] |
| phases[].description | No | Stage description |
| phases[].operations | Yes | Operation list |
| phases[].operations[].code | Yes | Operation code |
| phases[].operations[].name | Yes | Operation name |
| phases[].operations[].expected_duration_hours | Yes | Expected duration in hours |
| phases[].operations[].mandatory | No | Whether mandatory (default true) |

### Patient Trajectory CSV Format

Patient trajectory records actual executed operations for comparison with the standard pathway.

```csv
patient_id,operation_code,operation_name,execution_time,executor,department,notes
P001,ECG001,ECG Examination,2024-01-15 09:00:00,Nurse Zhang San,Emergency Department,No abnormality
P001,LAB001,Cardiac Enzyme Test,2024-01-15 11:30:00,Nurse Li Si,Laboratory,No abnormality
P001,CAG001,Coronary Angiography,2024-01-16 14:00:00,Dr. Wang Wu,Cardiology,Showed 70% stenosis in LAD
P001,PCI001,PCI (Percutaneous Coronary Intervention),2024-01-16 16:30:00,Dr. Wang Wu,Cardiology,1 stent implanted
P001,MON001,Cardiac Monitoring,2024-01-16 17:00:00,Nurse Zhao Liu,ICU,Continuous 24 hours
P001,MED001,Antiplatelet Therapy,2024-01-17 08:00:00,Nurse Zhao Liu,ICU,Standard dose
P001,ECO001,Discharge Assessment,2024-01-23 10:00:00,Dr. Wang Wu,Cardiology,Meets discharge criteria
P001,MED002,Discharge Medication Guidance,2024-01-23 11:00:00,Nurse Zhang San,Cardiology,Counseling completed
```

**CSV Field Description:**

| Field | Required | Description |
|-------|----------|-------------|
| patient_id | Yes | Patient unique identifier |
| operation_code | Yes | Operation code (corresponds to code in pathway template) |
| operation_name | No | Operation name (for display) |
| execution_time | Yes | Execution time (YYYY-MM-DD HH:MM:SS format) |
| executor | No | Executor |
| department | No | Executing department |
| notes | No | Notes |

## Command Line Arguments

### Basic Arguments

| Argument | Short | Description | Default |
|----------|-------|-------------|---------|
| --template | -t | Pathway template YAML file path | Required |
| --trajectory | -i | Patient trajectory CSV file or directory | Required |
| --output-format | -f | Output format: cli/csv/html/json | cli |
| --output-dir | -o | Output directory | ./output |

### Batch Processing Arguments

| Argument | Short | Description |
|----------|-------|-------------|
| --batch | -b | Enable batch processing mode |
| --input-dir | -d | Input directory (batch mode) |
| --summary-only | -s | Show summary only, no individual patient details |
| --analyze-trends | -a | Enable trend analysis |

### Configuration Arguments

| Argument | Short | Description |
|----------|-------|-------------|
| --config | -c | Custom configuration file path |
| --lang | -l | Report language: zh/en |
| --log-level | -v | Log level: DEBUG/INFO/WARNING/ERROR |

### Performance Arguments

| Argument | Short | Description |
|----------|-------|-------------|
| --parallel | -p | Parallel processing thread count |
| --memory-limit | -m | Memory limit (MB) |

### Other Arguments

| Argument | Short | Description |
|----------|-------|-------------|
| --help | -h | Show help information |
| --version | -V | Show version information |
| --mkdir | | Auto-create output directory |
| --trace | | Enable full chain tracking log |

## Usage Examples

### Example 1: Normal Trajectory Analysis

Analyze a patient executing the clinical pathway normally:

```bash
python -m src.main \
  --template templates/ami_cp.yaml \
  --trajectory data/patient_trajectory_001.csv \
  --output-format cli
```

**Expected Output:**
- Patient P001 execution trajectory compared with standard pathway
- Display of each stage execution status
- No variations or a small number of reasonable variations

### Example 2: Variation Trajectory Analysis

Analyze a patient trajectory with variations:

```bash
python -m src.main \
  --template templates/ami_cp.yaml \
  --trajectory data/patient_trajectory_002.csv \
  --output-format cli \
  --verbose
```

**Example 2 Output Description:**
- Coronary angiography delay (exceeding day_range [1,3])
- Marked as DELAYED variation
- Shows number of delayed days

### Example 3: Batch Processing Mode

Batch analyze all trajectory files in a directory:

```bash
python -m src.main \
  --template templates/ami_cp.yaml \
  --trajectory data/samples/ \
  --batch \
  --output-format csv \
  --output-dir output/batch_results/
```

**Expected Output:**
- Batch processing progress bar
- Summary statistics (total patients, total variations, proportion by type)
- Individual patient detailed CSV files

### Example 4: Trend Analysis

Analyze batch data and output high-frequency variation statistics:

```bash
python -m src.main \
  --template templates/ami_cp.yaml \
  --trajectory data/samples/ \
  --batch \
  --analyze-trends \
  --output-format cli
```

**Trend Analysis Output:**
- Top 5 high-frequency variation operations
- Department distribution of variations
- Variation type distribution pie chart
- Monthly variation trends

### Example 5: HTML Visual Report

Generate single patient pathway timeline HTML visualization:

```bash
python -m src.main \
  --template templates/ami_cp.yaml \
  --trajectory data/patient_trajectory_003.csv \
  --output-format html \
  --output-dir output/html_reports/
```

**HTML Report Contains:**
- Standard pathway vs actual trajectory timeline
- Variation point annotation (red highlight)
- Operation detail hover tooltips

## Configuration

Configuration files are located in the `config/` directory:

### variation_rules.yaml - Variation Detection Rules

```yaml
# Time window tolerance (days)
window_tolerance_days: 0.5

# List of operations allowed for reasonable variations
reasonable_variations:
  - code: LAB001
    reason: Can be skipped for emergency rescue priority
  - code: CT001
    reason: Deferred when imaging equipment is occupied

# Variation severity thresholds
severity_thresholds:
  delayed_hours_critical: 72
  delayed_hours_warning: 24
  delayed_hours_notice: 6
```

### reasonable_variations.yaml - Reasonable Variation Determination

```yaml
rules:
  - condition:
      comorbidity: ["Diabetes", "Hypertension"]
    skip_operations: ["CT001"]
    reason: Simplified examination for patients with comorbidities

  - condition:
      age_range: [75, 100]
    adjust_window:
      ECG001: 4  # ECG time window extended to 4 hours
      LAB001: 6
    reason: Extended examination time for elderly patients
```

### code_mapping.yaml - Operation Code Mapping

Solves the code inconsistency problem between HIS operation codes and pathway template codes:

```yaml
mappings:
  - source_code: HIS_ECG001
    target_code: ECG001
    source_name: ECG (12-lead)
    target_name: ECG Examination

  - source_code: LIS_LAB001
    target_code: LAB001
    source_name: Cardiac Enzyme Panel
    target_name: Cardiac Enzyme Test
```

## FAQ

### Q1: What are the requirements for trajectory file time format?

Supported time formats:
- `YYYY-MM-DD HH:MM:SS` (recommended)
- `YYYY-MM-DD HH:MM`
- `YYYY-MM-DD`

### Q2: How to handle code inconsistency?

Configure code mapping relationships in `config/code_mapping.yaml`, and the program will convert automatically.

### Q3: How are reasonable variations determined?

Configure determination rules in `config/reasonable_variations.yaml`, including patient characteristic condition matching.

### Q4: Does batch processing support subdirectory recursion?

Yes. Use the `--input-dir` parameter to specify the directory, and the program will recursively scan all subdirectories.

### Q5: What if the output file is already in use?

Use the `--mkdir` parameter, and the program will automatically create a new filename with timestamp when output conflicts occur.

### Q6: How to view complete logs?

Use the `--log-level DEBUG` parameter to view complete processing logs, which are saved in the `logs/` directory.

### Q7: HTML report cannot display Chinese characters?

Ensure the system has Chinese-supporting fonts installed. Windows systems need to confirm the system font directory contains Chinese fonts.

### Q8: Are there performance limitations for parallel processing?

Recommended parallelism should not exceed 2x the number of CPU cores; too high parallelism may increase memory usage.

## Project Structure

```
clinical-path-variation-simulator/
├── src/
│   ├── main.py              # Main entry point
│   ├── path_model.py        # Pathway definition model
│   ├── trajectory_model.py  # Patient trajectory model
│   ├── variation_engine.py  # Variation detection engine
│   ├── report_model.py      # Report data model
│   ├── cli_reporter.py      # CLI report renderer
│   ├── csv_exporter.py      # CSV export
│   ├── html_reporter.py     # HTML report generation
│   ├── json_exporter.py     # JSON export
│   ├── trend_analyzer.py    # Trend analysis
│   ├── config_manager.py    # Configuration management
│   ├── code_mapper.py       # Code mapping
│   ├── defaults.py          # Default configuration
│   ├── i18n.py              # Internationalization
│   └── logger.py            # Logging module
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

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
