# Orchestrators Implementation

This document describes the implementation of the three orchestrator functions as requested:

- `loop1_confirm.py` - LT11 逐行确认（三个分支）
- `loop2_adjust_dn.py` - LT21→VL02N 改 DN 数量
- `loop3_create_confirm_to.py` - LT03→LT23→LT11 批确认

## Overview

All orchestrators follow the same pattern:
1. **读数据** → 从 dataframe 或 io_excel.py 读取
2. **调用 rules 决策** → 使用相应的决策函数
3. **调用 services** → 调用 SAP 服务函数
4. **写日志** → 写入 run_log.csv
5. **幂等处理** → 使用 state/checkpoints.json
6. **返回摘要** → 返回统计信息

## Implementation Details

### loop1_confirm.py

**功能**: LT11 逐行确认（三个分支）

**入参**:
- `dataframe`: Optional[pd.DataFrame] - 输入数据，如果为None则从io_excel.py读取
- `config`: Optional[dict] - 配置字典，如果为None则从config.yml读取

**处理流程**:
1. 逐行读取：to, item, order, picked, uom, site
2. 调用 `rules.decide_initial_to_confirmation(row)` 进行决策
3. 根据 action 调用 lt11 对应函数：
   - `CONFIRM_POST` → `lt11.confirm_post()`
   - `CONFIRM_POSTWITHDIF` → `lt11.confirm_with_diff()`
   - `CONFIRM_TORECREATE` → `lt11.confirm_zero()`
4. 将返回结果写入 run_log.csv
5. 使用 `{to_number}-{to_item}` 作为 line_id 进行幂等控制

**返回**: `Dict[str, Any]` 包含 `{total, success, failed, skipped, exceptions_by_code}`

### loop2_adjust_dn.py

**功能**: LT21→VL02N 改 DN 数量，含 Msg150 解析

**入参**:
- `dataframe`: Optional[pd.DataFrame] - 输入数据，如果为None则从run_log.csv读取to_recreate=true的行
- `config`: Optional[dict] - 配置字典，如果为None则从config.yml读取

**处理流程**:
1. 从日志或数据中过滤 `to_recreate=true` 的行
2. 调用 `lt21.get_dn_item_by_to()` 获取 ob, posnr
3. 调用 `vl02n.update_delivery(ob, posnr, new_qty)` （new_qty = picked）
4. 处理 Msg150：当 available < picked 时，写 Diff，并用 available 作为回写值
5. 日志输出 RecommendedAction
6. 使用 `{to_number}-{to_item}_loop2` 作为 checkpoint_key 进行幂等控制

**返回**: `Dict[str, Any]` 包含 `{total, success, failed, skipped, exceptions_by_code}`

### loop3_create_confirm_to.py

**功能**: LT03→LT23→LT11 批确认

**入参**:
- `dataframe`: Optional[pd.DataFrame] - 输入数据，如果为None则从run_log.csv读取to_recreate=true的行
- `config`: Optional[dict] - 配置字典，如果为None则从config.yml读取

**处理流程**:
1. 基于 DN 分组：对每个 ob 仅创建一次 TO
2. 调用 `lt03.create_to_by_dn()` 创建 TO
3. 调用 `lt23.list_open_to_by_dn()` 获取开放 TO 列表
4. 对返回的 (to, item) 列表调用 `lt11.confirm_post()` （NISTA=NSOLA 场景）
5. 执行完清理临时列（如果有）
6. 使用 `dn_{ob_number}_loop3` 作为 checkpoint_key 进行幂等控制

**返回**: `Dict[str, Any]` 包含 `{total, success, failed, skipped, exceptions_by_code}`

## Key Features

### 1. 幂等性支持
- 所有 orchestrators 都使用 `state/checkpoints.json` 进行幂等控制
- 已完成的 line_id（to-item 或 ob）会被记录，再次运行时会自动跳过
- 支持断点续传

### 2. 统一接口
- 所有函数都接受可选的 `dataframe` 和 `config` 参数
- 如果参数为 None，会自动从相应文件读取
- 返回统一的摘要字典格式

### 3. 错误处理
- 完整的异常捕获和日志记录
- 按错误代码统计异常数量
- 详细的错误信息写入 run_log.csv

### 4. 日志记录
- 所有操作都会写入 run_log.csv
- 包含时间戳、操作类型、结果代码、严重程度等信息
- 支持重试次数和持续时间记录

### 5. 配置支持
- 支持从 config.yml 读取配置
- 支持 dry_run 模式
- 可配置的路径和参数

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
