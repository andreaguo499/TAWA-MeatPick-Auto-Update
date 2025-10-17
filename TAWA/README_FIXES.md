# TAWA Issue修复Description

本文档DetailsDescription针对用户反馈的5个Issue的修复情况。

---

## Issue1: Picked quantities 显示不正确 ⚠️

### Issue描述
> "picked quantities shown on the report doesn't line up with the ticket, a lot of them are catching the weight of the item above it"

### 根本Original因
这是**Data录入阶段**的Issue，Picked Column来源于"手工/OCR"输入：
- OCR 识别时可能错位
- 手工复制粘贴时可能错位
- RowNumber对应Error

### Solution

#### 1. 已CreateData质量Validate工具
位置: `src/utils/data_quality_validator.py`

Feature:
- ✅ 检测连续Row Picked Quantity完全相同（不同Material）
- ✅ 检测 Picked/Ordered 比率异常（例如 Ordered=1, Picked=69.3，比率>50倍）
- ✅ 检测负数
- ✅ 检测缺失Value

#### 2. Use方法
```bash
# 方法1: 直接Run
python -m src.utils.data_quality_validator

# 方法2: 在Code中调用
from src.utils.data_quality_validator import validate_csv_quality
result = validate_csv_quality("data/inbox/OCR_for_Picking_New.csv")
```

#### 3. 输出Example
```
❌ 严重Issue (1个):

1. [ABNORMAL_PICK_RATIO] 发现 6 Row的Picked/Ordered比率异常
   - Row 2: Article=1320070, Ordered=1, Picked=69.3, 比率=69.3x
     Issue: PickedQuantity远大于Ordered（可能抓取了Error的Value）
   - Row 4: Article=1316260, Ordered=3, Picked=66.15, 比率=22.1x
```

#### 4. 建议
- RunValidate工具检测IssueRow
- 人工复核标记的Row
- 修正 OCR_for_Picking_New.csv 中的ErrorData
- 考虑改进 OCR 识别Workflow

---

## Issue2: TO item Column的Fill逻辑 ✅

### Issue描述
> "我想知道 TO ITEMColumn是Based on什么逻辑填写的是否到SAP中Based onLT21来查找复制的具体to item"

### 答案: Use SAP LT12（不是 LT21）

#### 完整逻辑
1. **预Processing阶段**Run
2. 连接 SAP GUI
3. 对每个唯一的 TO Number Code:
   - 打开事务码 **LT12**（Display Transfer Order）
   - 输入 TO Number Code和WarehouseNumber（例如 SC1）
   - ReadMaterialTable格（动态Read，Row索引为 0, 3, 6, 9...）
   - 进入每Row详情，Read **TAPOS** Field（TO item）
4. Based on **Article**（Material Number）匹配 CSV 中的Row
5. Fill **TO item** Column

#### Code位置
`src/orchestrator_legacy/preprocess_csv.py::fill_to_items_from_sap()`

#### 触发Method
```bash
# 方法1: Run完整Workflow（自动Execute）
python run_tawa.py --mode full

# 方法2: 单独Run预Processing
python run_tawa.py --mode preprocess

# 方法3: 直接Run模块
python -m src.orchestrator_legacy.preprocess_csv
```

#### 为什么用 LT12 而不是 LT21？
- **LT12** = Display Transfer Order（显示现有TO）
- **LT21** = Create Transfer Order（Create newTO）

预Processing阶段是**Read现有TO的item信息**，所以用 LT12。

---

## Issue3: Transfer Order Number 和 Transfer order item Column ⏳

### Issue描述
> "Transfer Order Number和Transfer order itemColumn是否Based onsap中新建的Data进Row复制"

### 当前状态
From您的 CSV Data看，这两Column**已经有部分Data**：
```csv
Transfer Order Number,Transfer order item
2612000,6
2612000,2
2612000,8
...
```

### Description
1. **如果这些Data存在**: 可能是From某个WorkflowFill的（Loop3 或手工填写）
2. **by照设计**: 这两Column应该在 **Loop3** 阶段Fill，用于记录新Create的TO
3. **完整逻辑**（待Confirmation是否已实现）:
   - 对于 Operation = "TO RECREATE" 的Row
   - Use **LT21** Create new的 TO
   - 将新的 TO Number 和 TO item 写回 CSV

### 需要Confirmation
请Check当前系统：
1. 这些Data是如何产生的？
2. Loop3 是否已经实现了 TO Create逻辑？
3. 如果未实现，是否需要开发此Feature？

---

## Issue4: Operation Column逻辑 ✅ **已修复**

### Issue描述
> "OperationColumn最After应该提示Success了的DataStep 2用 LT11 对每一Row进Row to 的Confirmation，分三种情况写 operation 标志（to recreate、difference、post）"

### 正确的业务逻辑

| Picked vs Ordered | LT11 operations | Operation 标记 |
|------------------|-----------|---------------|
| Picked = Ordered | 正常Confirmation | **POST** |
| Picked < Ordered | 带DifferenceConfirmation | **DIFFERENCE** |
| Picked > Ordered | 用0Confirmation | **TO RECREATE** |
| Picked = 0 | 用0Confirmation | **TO RECREATE** |

### 已修复的Code

#### 1. decision_model.py
```python
# 修复前（Error）:
elif picked > order:
    return Decision(action="CONFIRM_POSTWITHDIF", ...)  # ❌ Error

# 修复After（正确）:
elif picked > order:
    return Decision(action="CONFIRM_TORECREATE", actual_qty=0, ...)  # ✅ 正确
```

#### 2. postprocess_csv.py
添加了Details的业务逻辑注释，mapping关系正确。

### TO RECREATE 汇总规则
> "只要同一 OB 和 item 中有一Row标记为 to recreate，汇总After的Row就标记为 to recreate，然AfterDelete多余Row"

✅ **已实现** - 在 `postprocess_csv.py::summarize_and_cleanup()` 函数中：
```python
def aggregate_operation(group):
    """如果任何一Row是 TO RECREATE，整个组就是 TO RECREATE"""
    if 'TO RECREATE' in group['Operation'].values:
        return 'TO RECREATE'
    elif 'DIFFERENCE' in group['Operation'].values:
        return 'DIFFERENCE'
    elif 'POST' in group['Operation'].values:
        return 'POST'
    else:
        return ''
```

---

## Issue5: Dif ColumnCalculate ✅ **已实现**

### Issue描述
> "DifColumn应该给出Quantity差距。用 Ordered Column减 Picked ColumnCalculate"

### Calculate公式
```
Dif = Ordered - Picked
```

### 含义
- **Dif > 0**: Short Pick（Picking少于订单）
- **Dif = 0**: 正常
- **Dif < 0**: Over Pick（Picking多于订单）

### 实现位置
`src/orchestrator_legacy/preprocess_csv.py::calculate_dif_column()`

### 触发Method
```bash
# 预Processing会自动Calculate Dif Column
python run_tawa.py --mode preprocess
```

### 关于Inventory不足的提示
> "在 SAP 中，若输入的 picked quantity 大于可用Inventory量，以可用Inventory量去 pick，将 picked quantity 减去可用Inventory量的差Value写在DifColumn"

这个逻辑是在 **SAP LT11 Confirmation时**由 SAP 系统Processing的：
- 如果输入Quantity > 可用Inventory，SAP 会限制为可用Inventory
- 系统会提示实际可用Quantity
- 差Value会被记录

在 TAWA Code中的Processing位置: `src/services/vl02n.py::set_lfimg_and_handle_msg150()`

---

## 修复的File清单

| File | ModifyContent | 状态 |
|------|---------|------|
| `src/rules/decision_model.py` | 修复 picked > ordered 逻辑 | ✅ Completed |
| `src/orchestrator_legacy/preprocess_csv.py` | Dif ColumnCalculate（已存在，无需Modify） | ✅ 已正确 |
| `src/orchestrator_legacy/postprocess_csv.py` | Operation mapping逻辑（已存在，添加注释） | ✅ Completed |
| `src/utils/data_quality_validator.py` | 新建Data质量Check工具 | ✅ 新建 |
| `docs/BUSINESS_LOGIC_GUIDE.md` | 业务逻辑完整Description | ✅ 新建 |
| `README_FIXES.md` | 本文档 | ✅ 新建 |

---

## Next Stepoperations建议

### 1. Validate修复效果
```bash
# Backup当前Data
copy data\inbox\OCR_for_Picking_New.csv data\inbox\OCR_for_Picking_New_backup.csv

# RunData质量Check
python -m src.utils.data_quality_validator

# Run完整Workflow测试
python run_tawa.py --mode full --dry-run --env ECQ
```

### 2. CheckIssueRow
Based onData质量Validate工具的输出，人工Checkand修正标记为异常的Row。

### 3. 重新Processing
修正DataAfter，Rerun完整Workflow：
```bash
python run_tawa.py --mode full --env ECQ
```

### 4. Confirmation Transfer Order Column
Check Loop3 的实现状态，Confirmation Transfer Order Number 和 Transfer order item Column的Fill逻辑。

---

## Contact和支持

如有Issue，请View：
- 📖 [业务逻辑完整Description](docs/BUSINESS_LOGIC_GUIDE.md)
- 📋 [工作Workflow改进](docs/WORKFLOW_IMPROVEMENTS.md)
- 🔍 [Data质量Validate工具](src/utils/data_quality_validator.py)

---

**修复日期**: 2024-10-15  
**修复版本**: v2.1


