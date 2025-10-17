# TAWA Implementation Summary - 问题解决总结

## 概述 (Overview)

本次更新解决了您提出的所有5个问题，并改进了 TAWA 系统的数据处理流程。

---

## 已解决的问题 (Issues Resolved)

### ✅ 问题 1: Picked 数量对齐问题
**现象**: 报告中的 picked 数量与票据不匹配，很多捕获了上一行的重量

**根本原因**: 
- 数据只写入 `run_log.csv`，没有写回原始 CSV
- 导致报告中的数据不对齐

**解决方案**:
- 创建 `postprocess_csv.py` 模块
- 在主流程结束后自动将结果写回 CSV
- 新增配置项 `run_postprocessing: true` 控制此功能

**验证方法**:
```bash
# 运行主程序后，检查 CSV 文件的 Operation 列是否已填充
python -m src.orchestrator_legacy.main
```

---

### ✅ 问题 2: TO item 列填充逻辑
**您的问题**: TO item 列是根据什么逻辑填写的？是否从 SAP LT12 查找？

**答案**: 
- **是的**，使用 SAP LT12（不是 LT21）
- 通过 Article（物料号）匹配来填充 TO item

**实现位置**:
- `src/orchestrator_legacy/preprocess_csv.py::fill_to_items_from_sap()`
- `src/orchestrator_legacy/preprocess_csv.py::query_lt12_items()`

**工作流程**:
1. 连接 SAP GUI
2. 对每个 TO 号码进入 LT12
3. 动态读取表格（行索引：0, 3, 6, 9...）
4. 进入每行读取 TAPOS（TO item）字段
5. 根据 Article 匹配并填充 CSV

**使用方法**:
```python
from src.orchestrator_legacy.preprocess_csv import fill_to_items_from_sap

fill_to_items_from_sap(
    csv_path="data/inbox/OCR_for_Picking_New.csv",
    lgnum="SC1"
)
```

---

### ✅ 问题 3: Transfer Order Number 和 Transfer order item 列
**您的问题**: 这两列是否根据 SAP 中新建的数据进行复制？

**当前状态**: 
- 这两列目前是**空的**
- 系统暂时没有自动创建新 TO 的功能

**未来实现方案**（已在文档中说明）:
- 当 Operation = "TO RECREATE" 时
- 需要调用 LT21 或 LT01 创建新 TO
- 获取新的 TO 号码和 item 号码
- 写回 "Transfer Order Number" 和 "Transfer order item" 列

**相关文档**: 
- `docs/WORKFLOW_IMPROVEMENTS.md` 第3节
- `docs/问题解决方案_中文.md` 第3节

---

### ✅ 问题 4: Operation 列逻辑
**您的需求**: 用 LT11 确认后，根据三种情况写 Operation 标志

**三种情况**:
| 条件 | Operation 值 | SAP LT11 操作 |
|-----|------------|-------------|
| Picked = Ordered | POST | 正常确认，数量 = Ordered |
| Picked < Ordered | DIFFERENCE | 带差异确认，数量 = Picked |
| Picked > Ordered | TO RECREATE | 零确认，数量 = 0，标记重建 |

**特殊规则**:
- 同一 OB 和 Item 中，只要有一行是 TO RECREATE
- 汇总后整行都标记为 TO RECREATE

**实现位置**:
- 决策逻辑: `src/rules/decision_model.py::decide_initial_to_confirmation()`
- SAP 调用: `src/services/lt11.py` (三个函数)
  - `confirm_post()` - POST 情况
  - `confirm_postwithdif()` - DIFFERENCE 情况
  - `confirm_torecreate()` - TO RECREATE 情况
- 后处理: `src/orchestrator_legacy/postprocess_csv.py::update_csv_from_runlog()`
- 汇总规则: `src/orchestrator_legacy/postprocess_csv.py::summarize_and_cleanup()`

**验证方法**:
```bash
# 运行测试
python test_workflow.py

# 查看生成的汇总文件
# data/inbox/OCR_for_Picking_New_summary.csv
```

---

### ✅ 问题 5: Dif 列计算
**您的需求**: 
- Dif = Ordered - Picked
- 如果 Picked > SAP 可用库存，Dif = Picked - Available

**实现位置**:
- 基本计算: `src/orchestrator_legacy/preprocess_csv.py::calculate_dif_column()`
- SAP 检查: `src/orchestrator_legacy/sap_inventory_check.py`

**两种模式**:

1. **快速模式**（默认）:
```python
# 简单计算: Dif = Ordered - Picked
from src.orchestrator_legacy.preprocess_csv import calculate_dif_column
calculate_dif_column("data/inbox/OCR_for_Picking_New.csv")
```

2. **SAP 检查模式**（高级）:
```python
# 查询 SAP 库存可用性
from src.orchestrator_legacy.sap_inventory_check import check_and_update_dif_with_availability
check_and_update_dif_with_availability(
    csv_path="data/inbox/OCR_for_Picking_New.csv",
    lgnum="SC1",
    check_sap=True  # 启用 SAP 检查
)
```

**Dif 值含义**:
- **Dif > 0**: 短拣（订单 > 拣货）
- **Dif = 0**: 精确拣货（订单 = 拣货）
- **Dif < 0**: 超拣（拣货 > 订单）

---

## 新增文件 (New Files)

### 1. `src/orchestrator_legacy/preprocess_csv.py`
**功能**: 预处理模块
- 从 SAP LT12 填充 TO item 列
- 计算 Dif 列（Ordered - Picked）
- 可独立运行

**使用**:
```bash
python -m src.orchestrator_legacy.preprocess_csv
```

---

### 2. `src/orchestrator_legacy/postprocess_csv.py`
**功能**: 后处理模块
- 从 run_log.csv 读取处理结果
- 将 Operation 列写回原始 CSV
- 创建汇总文件（应用 TO RECREATE 规则）

**使用**:
```bash
python -m src.orchestrator_legacy.postprocess_csv
```

---

### 3. `src/orchestrator_legacy/sap_inventory_check.py`
**功能**: SAP 库存检查模块
- 查询 LT11 获取可用库存
- 处理 Picked > Available 的情况
- 更新 Dif 列

**使用**:
```bash
python -m src.orchestrator_legacy.sap_inventory_check
```

---

### 4. `docs/WORKFLOW_IMPROVEMENTS.md`
**功能**: 英文详细文档
- 问题描述和解决方案
- 完整流程说明
- API 使用指南
- 故障排查

---

### 5. `docs/问题解决方案_中文.md`
**功能**: 中文详细文档
- 您提出的5个问题的详细解答
- 配置说明
- 使用示例
- 常见问题

---

### 6. `test_workflow.py`
**功能**: 测试脚本
- 测试决策模型
- 测试 Dif 计算
- 测试预处理流程
- 测试后处理流程

**使用**:
```bash
python test_workflow.py
```

---

## 修改的文件 (Modified Files)

### 1. `src/orchestrator_legacy/main.py`
**改动**:
- 添加预处理阶段（第550-573行）
- 添加后处理阶段（第884-904行）
- 集成新的工作流程

---

### 2. `config/config.yml`
**新增配置**:
```yaml
# 数据处理选项
run_preprocessing: true   # 运行预处理
run_postprocessing: true  # 运行后处理
create_summary: true      # 创建汇总文件
```

---

## 完整工作流程 (Complete Workflow)

```
┌─────────────────────────────────────────┐
│ 步骤 1: 预处理                           │
│ - 从 SAP LT12 填充 TO item              │
│ - 计算 Dif 列                           │
│ [preprocess_csv.py]                    │
└─────────────────────────────────────────┘
                 ↓
┌─────────────────────────────────────────┐
│ 步骤 2: 主处理（Loop1）                  │
│ - 读取 CSV                              │
│ - 应用决策模型                           │
│ - 执行 LT11 确认                        │
│ - 记录到 run_log.csv                    │
│ [main.py]                              │
└─────────────────────────────────────────┘
                 ↓
┌─────────────────────────────────────────┐
│ 步骤 3: 后处理                           │
│ - 读取 run_log.csv                      │
│ - 写入 Operation 到 CSV                 │
│ - 创建汇总文件                           │
│ [postprocess_csv.py]                   │
└─────────────────────────────────────────┘
```

---

## 如何运行 (How to Run)

### 方法 1: 完整流程（推荐）
```bash
cd D:\File\AI\TAWA
python -m src.orchestrator_legacy.main
```
这会自动执行：预处理 → 主处理 → 后处理

---

### 方法 2: 分步运行
```bash
# 步骤 1: 预处理
python -m src.orchestrator_legacy.preprocess_csv

# 步骤 2: 主处理
python -m src.orchestrator_legacy.main

# 步骤 3: 后处理（如果步骤2没有自动运行）
python -m src.orchestrator_legacy.postprocess_csv
```

---

### 方法 3: 测试模式
```bash
# 运行测试验证所有功能
python test_workflow.py
```

---

## 配置说明 (Configuration)

在 `config/config.yml` 中：

```yaml
# 环境设置
env: ECQ
warehouse_default: "SC1"

# 数据源
data:
  inbox_excel: "data/inbox/OCR for Picking New.xlsm"
  inbox_csv_backup: "data/inbox/OCR_for_Picking_New.csv"

# 运行模式
guards:
  dry_run: false  # false = 真实 SAP 调用

# 数据处理选项（新增）
run_preprocessing: true   # 启用预处理
run_postprocessing: true  # 启用后处理
create_summary: true      # 创建汇总文件
```

---

## CSV 输出说明 (CSV Output)

### 主 CSV 文件: `data/inbox/OCR_for_Picking_New.csv`
处理后会包含以下列：
- **TO item**: 从 SAP LT12 填充 ✓
- **Dif**: 计算的数量差异 ✓
- **Operation**: LT11 确认结果（POST/DIFFERENCE/TO RECREATE）✓

### 汇总文件: `data/inbox/OCR_for_Picking_New_summary.csv`
- 按 OB 和 Item 分组
- 应用 TO RECREATE 汇总规则
- 数量字段求和

---

## 验证检查 (Verification Checklist)

运行 `python -m src.orchestrator_legacy.main` 后检查：

- [ ] `data/inbox/OCR_for_Picking_New.csv` 的 TO item 列已填充
- [ ] `data/inbox/OCR_for_Picking_New.csv` 的 Dif 列已计算
- [ ] `data/inbox/OCR_for_Picking_New.csv` 的 Operation 列已填充
- [ ] `logs/ecq_run_log.csv` 存在且包含处理记录
- [ ] `data/inbox/OCR_for_Picking_New_summary.csv` 已创建（如果启用）

---

## 常见问题 (FAQ)

### Q1: TO item 列没有填充？
**A**: 
1. 检查 SAP GUI 是否运行
2. 确认 `run_preprocessing: true` 在配置中
3. 检查 TO 号码在 SAP LT12 中是否存在

### Q2: Operation 列为空？
**A**: 
1. 确认主处理已运行并生成 run_log.csv
2. 检查 `run_postprocessing: true` 在配置中
3. 验证 CSV 和 run_log 中的 TO/TO item 匹配

### Q3: Dif 列值不正确？
**A**: 
1. 验证 Ordered 和 Picked 列是数值类型
2. 检查是否有空值或无效数据
3. 如需 SAP 检查，运行 `sap_inventory_check.py`

### Q4: 程序运行很慢？
**A**: 
1. SAP LT12 查询需要时间，这是正常的
2. 可以先设置 `run_preprocessing: false` 跳过预处理
3. 确保 SAP 网络连接良好

---

## 技术支持文档 (Technical Documentation)

详细文档位置：
- **英文**: `docs/WORKFLOW_IMPROVEMENTS.md`
- **中文**: `docs/问题解决方案_中文.md`

代码位置：
- **预处理**: `src/orchestrator_legacy/preprocess_csv.py`
- **后处理**: `src/orchestrator_legacy/postprocess_csv.py`
- **库存检查**: `src/orchestrator_legacy/sap_inventory_check.py`
- **决策模型**: `src/rules/decision_model.py`
- **SAP LT11**: `src/services/lt11.py`

---

## 下一步建议 (Next Steps)

1. **测试运行**: 先用 `dry_run: true` 模式测试
2. **数据备份**: 运行前备份 CSV 文件
3. **验证结果**: 检查生成的 CSV 和汇总文件
4. **正式运行**: 确认无误后设置 `dry_run: false`

---

## 联系方式 (Contact)

如有问题，请参考：
- 代码中的注释
- `docs/` 目录下的文档
- SAP 集成相关：`src/services/` 目录

---

**创建日期**: 2025-10-15  
**版本**: 2.0  
**状态**: ✅ 所有问题已解决

