# TAWA Orchestrator Usage Guide

## 📋 Quick Start

### Method 1: Use Excel File（Recommended）

```bash
# Directly use Excel File，System will automatically convert to CSV
python main.py --input data/inbox/Input/review_task_68df470dd33d54f2b7f5f2e6.xlsx
```

**Workflow：**
```
Excel File (review_task_xxx.xlsx)
  ↓ Automatic preprocessing
CSV File (OCR_for_Picking_New.csv)
  ↓ Loop1: Query Item、Calculate Operation
  ↓ Loop2: Aggregate quantities、Adjust DN
  ↓ Loop3: Create new TO、Confirmation TO
Final result (OCR_for_Picking_New.csv)
```

### Method 2: Use CSV File

```bash
# If you already have CSV File，Directly use
python main.py --input data/inbox/OCR_for_Picking_New.csv
```

### Method 3: Use default path from configuration file

```bash
# Use config/config.yml default path configured in
python main.py
```

---

## 📁 Input/Output Details

### Input File Format

#### Excel Format（Original Input）
**Path**: `data/inbox/Input/review_task_xxx.xlsx`

**Required Columns**:
- `Page Number`: Page Number
- `TO`: Transfer Order Number（with leading zeros）
- `OB`: Outbound Delivery Number
- `Ship To`: Ship To
- `Item`: Material Number
- `UOM`: Unit
- `Ordered`: Ordered Quantity
- `Picked`: Picked Quantity

**Example**:
```
Page Number | TO        | OB        | Ship To | Item    | UOM | Ordered | Picked
1           | 0002611973| 801312131 | 10      | 1318120 | LB  | 0.5     | 0.3
```

#### CSV Format（After Processing）
**Path**: `data/inbox/OCR_for_Picking_New.csv`

**Column Structure**（Auto-generated）:
- `Page Number`: Page Number
- `TO`: Transfer Order Number（remove leading zeros）
- `TO item`: TO line item sequence number（Auto-generated）
- `OB`: Outbound Delivery Number
- `Ship To`: Ship To
- `Item`: Material Line Item（Loop1 fill）
- `Article`: Material Number（from original Item mapping）
- `UOM`: Unit
- `Ordered`: Ordered Quantity
- `Picked`: Picked Quantity
- `Operation`: Operation Type（Loop1 Calculate）
- `Dif`: Difference Quantity（Loop2 Fill）
- `Transfer Order Number`: 新 TO Number（Loop3 fill）
- `Transfer order item`: 新 TO Line Item（Loop3 fill）

---

## 🔄 ProcessingWorkflow

### 预Processing阶段（仅 Excel 输入需要）

**自动Execute的转换**:
1. ✅ Remove TO leading 0 (000 → 空)
2. ✅ 生成 TO item sequence number（by TO groupingincrementing）
3. ✅ Original Item Column → Article Column
4. ✅ Create空 Item Column（供 Loop1 fill）
5. ✅ 添加空Column: Operation, Dif, Transfer Order Number, Transfer order item

### Loop1: 初始 TO Confirmation
- 通过 LT21 Query Item
- Calculate Operation Type:
  - `POST`: picked == ordered
  - `POSTWITHDIF`: picked > ordered
  - `TORECREATE`: picked < ordered
- Use LT11 Execute相应operations

### Loop2: DN QuantityAdjust
- Aggregation相同 OB + Item 的 Picked Quantity
- 合and Operation（有 TORECREATE 则标记为 TORECREATE）
- Use VL02N AdjustQuantity（仅 TORECREATE）

### Loop3: 批量 TO Create和Confirmation
- by OB 批量Processing
- LT03: Create new TO
- LT23: Export TO ColumnTable
- 回写 TO Number 和 TO item
- LT11: Confirmation每个 TO
- VL02N: PGI（暂未实现）

---

## 🎯 UseExample

### Example 1: Test Mode（Recommended首次Run）

```bash
# Use Excel File，Dry Run Mode
python main.py --input data/inbox/Input/review_task_68df470dd33d54f2b7f5f2e6.xlsx --dry-run
```

**输出**:
```
[OK] All TAWA modules imported successfully
Starting TAWA Orchestrator...
============================================================
TAWA Orchestrator Configuration
============================================================
Environment: ECQ
Dry Run Mode: True
Input File: data/inbox/Input/review_task_68df470dd33d54f2b7f5f2e6.xlsx
============================================================

============================================================
PREPROCESSING: Excel to CSV Conversion
============================================================
Reading Excel file: data/inbox/Input/review_task_68df470dd33d54f2b7f5f2e6.xlsx
[OK] Excel loaded: 10 rows
[OK] CSV generated: data/inbox/OCR_for_Picking_New.csv
[OK] Output structure: 10 rows, 14 columns

...
```

### Example 2: 生产模式

```bash
# Real SAP operations（需要 SAP GUI 已登录）
python main.py --input data/inbox/Input/review_task_68df470dd33d54f2b7f5f2e6.xlsx --env PRD
```

### Example 3: 仅Use CSV（Skipped预Processing）

```bash
# If you already haveProcessing好的 CSV File
python main.py --input data/inbox/OCR_for_Picking_New.csv
```

---

## ⚙️ CommandRowParameter

```bash
python main.py [OPTIONS]

Options:
  --env ECQ|PRD          环境选择 (Default: ECQ)
  --dry-run              Dry Run Mode，Don't execute real SAP operations
  --input PATH           输入FilePath（支持 Excel 或 CSV）

Example:
  python main.py                           # UseDefault Configuration
  python main.py --dry-run                 # Dry Run Mode
  python main.py --input data/test.xlsx   # 指定 Excel 输入
  python main.py --env PRD                 # 生产环境
```

---

## 📊 输出File

### 1. 主结果File
**Path**: `data/inbox/OCR_for_Picking_New.csv`
- Original地更新，包含所有Processing结果
- 包含 Loop1/2/3 的所有FillField

### 2. 临时File
**Path**: `temp/TONUMBER_<OB>.xlsx`
- Loop3 生成的 LT23 ExportFile
- 用于获取新Create的 TO Number

### 3. SAP operations
- LT11: TO Confirmation（Loop1 & Loop3）
- VL02N: DN QuantityAdjust（Loop2）
- LT03: 新 TO Create（Loop3）
- LT23: TO ColumnTableExport（Loop3）

---

## ⚠️ Note事项

1. **Excel File要求**:
   - 必须包含所有Required Columns
   - TO Column可以有leading 0（会自动Remove）
   - 数字Column会强制转为字符串（避免精度丢失）

2. **CSV File要求**:
   - 必须是标准Format（包含所有 14 Column）
   - 编码支持: UTF-8-SIG, Latin-1, CP1252

3. **SAP 连接**:
   - 非 dry-run 模式需要 SAP GUI 已登录
   - Ensure有足够的权限Execute LT11, LT21, LT23, LT03, VL02N

4. **File覆盖**:
   - CSV 输出会Original地更新
   - 建议BackupOriginal始File

---

## 🐛 故障排除

### Issue 1: "Excel file not found"
**解决**: CheckFilePath是否正确，EnsureFile存在

### Issue 2: "Missing required columns"
**解决**: Ensure Excel File包含所有Required Columns（见上文）

### Issue 3: "SAP session check failed"
**解决**: 
- Check SAP GUI 是否Run
- Ensure已登录 SAP 系统
- Use `--dry-run` 测试

### Issue 4: Unicode encoding error
**解决**: 已自动Processing，支持多种编码Format

---

## 🚀 最佳实践

1. **首次Use**: 先用 `--dry-run` 测试
2. **FileBackup**: Processing前BackupOriginal始 Excel
3. **逐步测试**: 可以只Run单个 Loop（需ModifyCode）
4. **LogView**: 关注终端输出的每一步状态

---

## 📞 支持

如有Issue，请Check：
1. 终端输出的Error信息
2. Input File Format是否正确
3. SAP 连接是否正常
4. 是否有必要的 Python 依赖

依赖ColumnTable:
```bash
pip install pandas openpyxl pyyaml pywin32
```


