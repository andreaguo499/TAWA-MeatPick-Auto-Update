# Orchestrators Implementation

This document describes the implementation of the three orchestrator functions as requested:

- `loop1_confirm.py` - LT11 逐RowConfirmation（三个分支）
- `loop2_adjust_dn.py` - LT21→VL02N 改 DN Quantity
- `loop3_create_confirm_to.py` - LT03→LT23→LT11 批Confirmation

## Overview

All orchestrators follow the same pattern:
1. **读Data** → From dataframe 或 io_excel.py Read
2. **调用 rules 决策** → Use相应的决策函数
3. **调用 services** → 调用 SAP 服务函数
4. **写Log** → Write run_log.csv
5. **幂等Processing** → Use state/checkpoints.json
6. **返回摘要** → 返回Statistics信息

## Implementation Details

### loop1_confirm.py

**Feature**: LT11 逐RowConfirmation（三个分支）

**入参**:
- `dataframe`: Optional[pd.DataFrame] - 输入Data，如果为None则Fromio_excel.pyRead
- `config`: Optional[dict] - 配置字典，如果为None则Fromconfig.ymlRead

**ProcessingWorkflow**:
1. 逐RowRead：to, item, order, picked, uom, site
2. 调用 `rules.decide_initial_to_confirmation(row)` 进Row决策
3. Based on action 调用 lt11 对应函数：
   - `CONFIRM_POST` → `lt11.confirm_post()`
   - `CONFIRM_POSTWITHDIF` → `lt11.confirm_with_diff()`
   - `CONFIRM_TORECREATE` → `lt11.confirm_zero()`
4. 将返回结果Write run_log.csv
5. Use `{to_number}-{to_item}` 作为 line_id 进Row幂等控制

**返回**: `Dict[str, Any]` 包含 `{total, success, failed, skipped, exceptions_by_code}`

### loop2_adjust_dn.py

**Feature**: LT21→VL02N 改 DN Quantity，含 Msg150 解析

**入参**:
- `dataframe`: Optional[pd.DataFrame] - 输入Data，如果为None则Fromrun_log.csvReadto_recreate=true的Row
- `config`: Optional[dict] - 配置字典，如果为None则Fromconfig.ymlRead

**ProcessingWorkflow**:
1. FromLog或Data中Filter `to_recreate=true` 的Row
2. 调用 `lt21.get_dn_item_by_to()` 获取 ob, posnr
3. 调用 `vl02n.update_delivery(ob, posnr, new_qty)` （new_qty = picked）
4. Processing Msg150：当 available < picked 时，写 Diff，and用 available 作为回写Value
5. Log输出 RecommendedAction
6. Use `{to_number}-{to_item}_loop2` 作为 checkpoint_key 进Row幂等控制

**返回**: `Dict[str, Any]` 包含 `{total, success, failed, skipped, exceptions_by_code}`

### loop3_create_confirm_to.py

**Feature**: LT03→LT23→LT11 批Confirmation

**入参**:
- `dataframe`: Optional[pd.DataFrame] - 输入Data，如果为None则Fromrun_log.csvReadto_recreate=true的Row
- `config`: Optional[dict] - 配置字典，如果为None则Fromconfig.ymlRead

**ProcessingWorkflow**:
1. 基于 DN grouping：对每个 ob 仅Create一次 TO
2. 调用 `lt03.create_to_by_dn()` Create TO
3. 调用 `lt23.list_open_to_by_dn()` 获取开放 TO ColumnTable
4. 对返回的 (to, item) ColumnTable调用 `lt11.confirm_post()` （NISTA=NSOLA 场景）
5. Execute完Clean临时Column（如果有）
6. Use `dn_{ob_number}_loop3` 作为 checkpoint_key 进Row幂等控制

**返回**: `Dict[str, Any]` 包含 `{total, success, failed, skipped, exceptions_by_code}`

## Key Features

### 1. 幂等性支持
- 所有 orchestrators 都Use `state/checkpoints.json` 进Row幂等控制
- 已Completed的 line_id（to-item 或 ob）会被记录，再次Run时会自动Skipped
- 支持断点续传

### 2. 统一接口
- 所有函数都接受可选的 `dataframe` 和 `config` Parameter
- 如果Parameter为 None，会自动From相应FileRead
- 返回统一的摘要字典Format

### 3. ErrorProcessing
- 完整的异常捕获和Log记录
- byErrorCodeStatistics异常Quantity
- Details的Error信息Write run_log.csv

### 4. Log记录
- 所有operations都会Write run_log.csv
- 包含时间戳、Operation Type、结果Code、严重程度等信息
- 支持重试次数和持续时间记录

### 5. 配置支持
- 支持From config.yml Read配置
- 支持 dry_run 模式
- 可配置的Path和Parameter

## Usage Examples

### Basic Usage
```python
from orchestrators.loop1_confirm import run_loop1_confirm
from orchestrators.loop2_adjust_dn import run_loop2_adjust_dn
from orchestrators.loop3_create_confirm_to import run_loop3_create_confirm_to

# Run with default config and data
summary1 = run_loop1_confirm()
summary2 = run_loop2_adjust_dn()
summary3 = run_loop3_create_confirm_to()

print(f"Loop1: {summary1['success']}/{summary1['total']} successful")
```

### With Custom Data
```python
import pandas as pd

# Create custom dataframe
df = pd.DataFrame({
    'to_number': ['2611950', '2611951'],
    'to_item': ['10', '20'],
    'order_qty': [100.0, 50.0],
    'picked_qty': [100.0, 30.0],
    # ... other columns
})

# Run with custom data
summary = run_loop1_confirm(dataframe=df)
```

### With Custom Config
```python
config = {
    'warehouse_default': 'SC2',
    'guards': {'dry_run': True},
    'logging': {'run_log': 'custom_log.csv'}
}

summary = run_loop1_confirm(config=config)
```

## Testing

A test script `test_orchestrators.py` is provided to demonstrate usage:

```bash
python orchestrators/test_orchestrators.py
```

This will run all three orchestrators with sample data and show the results.

## Dependencies

- `pandas` - Data manipulation
- `pathlib` - File path handling
- `json` - Checkpoint management
- `datetime` - Timestamp formatting
- `utils.io` - Configuration and data loading
- `rules.decision_model` - Decision logic
- `services.*` - SAP service functions
- `utils.types` - Type definitions

## Notes

1. **No FindById**: As requested, no FindById operations are performed in the orchestrators
2. **Service Integration**: All orchestrators properly integrate with existing service functions
3. **Error Recovery**: Comprehensive error handling and recovery mechanisms
4. **Performance**: Efficient processing with proper checkpointing for large datasets
5. **Maintainability**: Clean, well-documented code following existing patterns
