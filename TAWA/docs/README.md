# TAWA - 模块化 SAP 集成系统

## 项目Structure

```
TAWA/
├─ src/                         # 核心源Code
│  ├─ orchestrators/            # 编排器
│  │  ├─ main.py                # 主程序：只做编排与 CLI
│  │  ├─ loop1_confirm.py       # Phase 2: LT11 逐RowConfirmation（三个分支）
│  │  ├─ loop2_adjust_dn.py     # Phase 3: LT21→VL02N 改 DN Quantity
│  │  └─ loop3_create_confirm_to.py# Phase 4: LT03→LT23→LT11 批Confirmation
│  ├─ services/                 # SAP服务层
│  │  ├─ sap_session.py         # SAP 连接/状态栏/等待/弹窗工具
│  │  ├─ lt11.py                # confirm_post / confirm_with_diff / confirm_zero
│  │  ├─ lt21.py                # get_dn_item_by_to
│  │  ├─ vl02n.py               # update_delivery
│  │  ├─ lt03.py                # create_to_by_dn
│  │  ├─ lt23.py                # list_open_to_by_dn
│  │  └─ sap_fake.py            # Dry-run 模拟
│  ├─ utils/                    # 工具类
│  │  ├─ io_excel.py            # 读写 ReviewData；Save/追加Log
│  │  ├─ types.py               # TypedDict/Enum：Row、Decision、Result、ErrorCode
│  │  ├─ rules.py               # 规则：picked vs order 的三分支决策
│  │  └─ helpers.py             # 状态栏解析、重试、时间Format化
│  └─ rules/                    # 业务规则
│     └─ decision_model.py      # 决策模型
├─ config/                      # Configuration File
│  ├─ config.yml                # 环境、Warehouse、dry_run、Path配置
│  └─ column_map.yml            # Excel Column名mapping
├─ data/                        # DataFile
│  ├─ inbox/                    # 输入Data
│  └─ processed/                # After Processing的Data
├─ tests/                       # 测试File
├─ scripts/                     # ExecuteScript
│  ├─ run_dry_run.bat           # Dry-run ExecuteScript
│  └─ run_real.bat              # RealExecuteScript
├─ reports/                     # Report生成
│  ├─ build_exception_report.py # From run_log.csv 生成异常报Table
│  └─ build_plan.py             # 计划预演 HTML
├─ logs/                        # LogFile
├─ state/                       # 状态File
├─ docs/                        # 文档
├─ notebooks/                   # Jupyter笔记本
└─ backups/                     # BackupFile
```

## Quick Start

### ⚠️ Important提示

**旧入口已废弃**: `src/orchestrator_legacy/main.py` 和 `scripts/sap_standalone_wrapper.py` 已废弃，RecommendedUse新的模块化入口：

```bash
python -m src.orchestrators.main [Parameter]
```

### 1. 安装依赖

```bash
pip install pandas pyyaml openpyxl pywin32
```

### 2. Dry-run 测试

```bash
# UseDefault Configuration进Row dry-run 测试
python -m src.orchestrators.main --dry-run

# 指定输入File和Run模式
python -m src.orchestrators.main --dry-run --input data/inbox/test_sample.csv --run loop1

# View帮助
python -m src.orchestrators.main --help
```

### 3. RealExecute

```bash
# Ensure SAP GUI 已Startand登录
# RunRealExecuteScript
scripts\run_real.bat

# 或Directly useCommandRow
python -m src.orchestrators.main --run all
python -m src.orchestrators.main --dry-run false --env PRD
```

## CLI Parameter

- `--env ECQ|PRD`: 环境选择（ECQ/PRD）
- `--dry-run true|false`: Dry-run 模式开关
- `--input <excel_path>`: 指定输入 Excel FilePath
- `--run loop1|loop2|loop3|all`: 指定Run的循环（Default all）

## 配置Description

### config.yml
```yaml
env: ECQ                    # 环境：ECQ/PRD
warehouse_default: "SC1"    # Default Warehouse
guards:
  dry_run: false            # Dry-run 开关
excel:
  input_path: "data/inbox/OCR for Picking New.xlsm"
```

### column_map.yml
```yaml
columns:
  to_number: "TO"           # 传输订单Number
  to_item: "TO item"        # TO 项目Number
  ob_number: "OB"           # OB Number
  order_qty: "Ordered"      # Order Quantity
  picked_qty: "Picked"      # Picked Quantity
  uom: "UOM"               # Unit
  site: "Ship To"          # 站点
  material: "Item"          # Material
```

## Feature模块

### Loop1: LT11 逐RowConfirmation
- **CONFIRM_POST**: ordered = picked，正常Confirmation
- **CONFIRM_POSTWITHDIF**: ordered > picked，DifferenceConfirmation
- **CONFIRM_TORECREATE**: ordered < picked，0Confirmationand标记重新Create

### Loop2: LT21→VL02N 改 DN Quantity
- Processing标记为 `to_recreate=true` 的项目
- 通过 LT21 获取 DN Number和项目Number
- Use VL02N 更新 DN Quantity

### Loop3: LT03→LT23→LT11 批Confirmation
- Processing标记为 `to_recreate=true` 的项目
- 通过 LT03 Create new的 TO
- Use LT23 Column出开放 TO
- Use LT11 批量Confirmation

## Dry-run 机制

当 `dry_run=true` 时：
- Services 返回模拟Data
- WriteReal的LogFile
- 不连接Real SAP 系统
- 支持Error场景模拟（权限Error、UI控件未找到等）

## Log和报Table

### RunLog (run_log.csv)
包含Column：timestamp, to, item, material, order, picked, action, to_recreate, code, severity, statusbar, retry_count, duration_ms

### 异常报Table
```bash
python reports/build_exception_report.py logs/run_log.csv
```

### 计划预演
```bash
python reports/build_plan.py data/inbox/test_sample.csv
```

## 测试

```bash
# Run所有测试
python tests/run_tests.py

# Run烟雾测试
python tests/test_smoke.py

# Run单元测试
python tests/test_units.py
```

## 环境隔离

系统支持环境隔离：
- ECQ: `ecq_run_log.csv`, `ecq_checkpoints.json`
- PRD: `prd_run_log.csv`, `prd_checkpoints.json`

## ErrorProcessing

- 自动重试机制（UI_CONTROL_NOT_FOUND, TIMEOUT_OR_NETWORK）
- 权限ErrorAuto-generated工单模板
- Check点机制防止重复Processing
- Details的ErrorLog和状态Report

## Note事项

1. Ensure SAP GUI 已Startand登录
2. Ensure有相应的 SAP 权限（LT11, LT21, LT23, LT03, VL02N）
3. 输入File必须是 Excel Format，包含 "ReviewData" sheet
4. Dry-run 模式用于测试，不会影响Real SAP Data
5. Check点File用于断点续传，避免重复Processing