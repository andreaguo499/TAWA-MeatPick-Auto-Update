# TAWA - 模块化 SAP 集成系统

## 项目结构

```
TAWA/
├─ src/                         # 核心源代码
│  ├─ orchestrators/            # 编排器
│  │  ├─ main.py                # 主程序：只做编排与 CLI
│  │  ├─ loop1_confirm.py       # Phase 2: LT11 逐行确认（三个分支）
│  │  ├─ loop2_adjust_dn.py     # Phase 3: LT21→VL02N 改 DN 数量
│  │  └─ loop3_create_confirm_to.py# Phase 4: LT03→LT23→LT11 批确认
│  ├─ services/                 # SAP服务层
│  │  ├─ sap_session.py         # SAP 连接/状态栏/等待/弹窗工具
│  │  ├─ lt11.py                # confirm_post / confirm_with_diff / confirm_zero
│  │  ├─ lt21.py                # get_dn_item_by_to
│  │  ├─ vl02n.py               # update_delivery
│  │  ├─ lt03.py                # create_to_by_dn
│  │  ├─ lt23.py                # list_open_to_by_dn
│  │  └─ sap_fake.py            # Dry-run 模拟
│  ├─ utils/                    # 工具类
│  │  ├─ io_excel.py            # 读写 ReviewData；保存/追加日志
│  │  ├─ types.py               # TypedDict/Enum：Row、Decision、Result、ErrorCode
│  │  ├─ rules.py               # 规则：picked vs order 的三分支决策
│  │  └─ helpers.py             # 状态栏解析、重试、时间格式化
│  └─ rules/                    # 业务规则
│     └─ decision_model.py      # 决策模型
├─ config/                      # 配置文件
│  ├─ config.yml                # 环境、仓库、dry_run、路径配置
│  └─ column_map.yml            # Excel 列名映射
├─ data/                        # 数据文件
│  ├─ inbox/                    # 输入数据
│  └─ processed/                # 处理后的数据
├─ tests/                       # 测试文件
├─ scripts/                     # 执行脚本
│  ├─ run_dry_run.bat           # Dry-run 执行脚本
│  └─ run_real.bat              # 真实执行脚本
├─ reports/                     # 报告生成
│  ├─ build_exception_report.py # 从 run_log.csv 生成异常报表
│  └─ build_plan.py             # 计划预演 HTML
├─ logs/                        # 日志文件
├─ state/                       # 状态文件
├─ docs/                        # 文档
├─ notebooks/                   # Jupyter笔记本
└─ backups/                     # 备份文件
```

## 快速开始

### ⚠️ 重要提示

**旧入口已废弃**: `src/orchestrator_legacy/main.py` 和 `scripts/sap_standalone_wrapper.py` 已废弃，推荐使用新的模块化入口：

```bash
python -m src.orchestrators.main [参数]
```

### 1. 安装依赖

```bash
pip install pandas pyyaml openpyxl pywin32
```

### 2. Dry-run 测试

```bash
# 使用默认配置进行 dry-run 测试
python -m src.orchestrators.main --dry-run

# 指定输入文件和运行模式
python -m src.orchestrators.main --dry-run --input data/inbox/test_sample.csv --run loop1

# 查看帮助
python -m src.orchestrators.main --help
```

### 3. 真实执行

```bash
# 确保 SAP GUI 已启动并登录
# 运行真实执行脚本
scripts\run_real.bat

# 或直接使用命令行
python -m src.orchestrators.main --run all
python -m src.orchestrators.main --dry-run false --env PRD
```

## CLI 参数

- `--env ECQ|PRD`: 环境选择（ECQ/PRD）
- `--dry-run true|false`: Dry-run 模式开关
- `--input <excel_path>`: 指定输入 Excel 文件路径
- `--run loop1|loop2|loop3|all`: 指定运行的循环（默认 all）

## 配置说明

### config.yml
```yaml
env: ECQ                    # 环境：ECQ/PRD
warehouse_default: "SC1"    # 默认仓库
guards:
  dry_run: false            # Dry-run 开关
excel:
  input_path: "data/inbox/OCR for Picking New.xlsm"
```

### column_map.yml
```yaml
columns:
  to_number: "TO"           # 传输订单号
  to_item: "TO item"        # TO 项目号
  ob_number: "OB"           # OB 号
  order_qty: "Ordered"      # 订单数量
  picked_qty: "Picked"      # 拣货数量
  uom: "UOM"               # 单位
  site: "Ship To"          # 站点
  material: "Item"          # 物料
```

## 功能模块

### Loop1: LT11 逐行确认
- **CONFIRM_POST**: ordered = picked，正常确认
- **CONFIRM_POSTWITHDIF**: ordered > picked，差异确认
- **CONFIRM_TORECREATE**: ordered < picked，0确认并标记重新创建

### Loop2: LT21→VL02N 改 DN 数量
- 处理标记为 `to_recreate=true` 的项目
- 通过 LT21 获取 DN 号和项目号
- 使用 VL02N 更新 DN 数量

### Loop3: LT03→LT23→LT11 批确认
- 处理标记为 `to_recreate=true` 的项目
- 通过 LT03 创建新的 TO
- 使用 LT23 列出开放 TO
- 使用 LT11 批量确认

## Dry-run 机制

当 `dry_run=true` 时：
- Services 返回模拟数据
- 写入真实的日志文件
- 不连接真实 SAP 系统
- 支持错误场景模拟（权限错误、UI控件未找到等）

## 日志和报表

### 运行日志 (run_log.csv)
包含列：timestamp, to, item, material, order, picked, action, to_recreate, code, severity, statusbar, retry_count, duration_ms

### 异常报表
```bash
python reports/build_exception_report.py logs/run_log.csv
```

### 计划预演
```bash
python reports/build_plan.py data/inbox/test_sample.csv
```

## 测试

```bash
# 运行所有测试
python tests/run_tests.py

# 运行烟雾测试
python tests/test_smoke.py

# 运行单元测试
python tests/test_units.py
```

## 环境隔离

系统支持环境隔离：
- ECQ: `ecq_run_log.csv`, `ecq_checkpoints.json`
- PRD: `prd_run_log.csv`, `prd_checkpoints.json`

## 错误处理

- 自动重试机制（UI_CONTROL_NOT_FOUND, TIMEOUT_OR_NETWORK）
- 权限错误自动生成工单模板
- 检查点机制防止重复处理
- 详细的错误日志和状态报告

## 注意事项

1. 确保 SAP GUI 已启动并登录
2. 确保有相应的 SAP 权限（LT11, LT21, LT23, LT03, VL02N）
3. 输入文件必须是 Excel 格式，包含 "ReviewData" sheet
4. Dry-run 模式用于测试，不会影响真实 SAP 数据
5. 检查点文件用于断点续传，避免重复处理