# Copy TO Numbers to CSV - Quick Start

## Feature概述

将From SAP LT23 Export的 TO ColumnTableFrom Excel File复制到主 CSV File的 M 和 N Column。

## 快速Use

### 方法 1：UseDefaultPath

```python
from src.services.lt23_excel_handler import standalone_copy_tonumbers_to_csv

# DefaultPath：
# - Excel: D:\File\AI\TAWA\temp\TONUMBER0339.XLSX
# - CSV:   D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New_updated.csv

success = standalone_copy_tonumbers_to_csv()
```

### 方法 2：Use自定义Path

```python
from src.services.lt23_excel_handler import copy_tonumbers_to_csv

success = copy_tonumbers_to_csv(
    temp_file_path=r"D:\File\AI\TAWA\temp\TONUMBER0339.XLSX",
    main_csv_path=r"D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New_updated.csv"
)
```

### 方法 3：CommandRow测试

```bash
# Run测试
python test_copy_tonumbers.py

# RunExample
python examples/copy_tonumbers_example.py
```

## 工作Workflow

1. **From SAP Export TO ColumnTable**
   - Use LT23 Export TO ColumnTable到 Excel
   - FileSave到：`D:\File\AI\TAWA\temp\TONUMBER{OB}.XLSX`

2. **Run复制函数**
   ```python
   from src.services.lt23_excel_handler import standalone_copy_tonumbers_to_csv
   standalone_copy_tonumbers_to_csv()
   ```

3. **Check结果**
   - TO Number Code复制到 CSV 的 M Column
   - TO Item 复制到 CSV 的 N Column

## 输出Example

```
[CSV COPY] Starting copy operation...
[CSV COPY] Source: D:\File\AI\TAWA\temp\TONUMBER0339.XLSX
[CSV COPY] Target: D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New_updated.csv
[CSV COPY] Read 3 TO records from Excel (SAP format with header)
[CSV COPY] After removing empty rows: 3 records
[CSV COPY] Read existing CSV with 31 rows
[CSV COPY] Successfully copied 3 TO records to CSV
[CSV COPY] TO numbers copied to M column, TO items copied to N column
✓ TO numbers successfully copied to CSV
```

## CSV 结果

| Page Number | TO | TO item | OB | ... | M | N |
|------------|-------|---------|-----------|-----|---------|---|
| 1 | 2611950 | 1 | 801313041 | ... | 2611985 | 1 |
| 1 | 2611950 | 2 | 801313041 | ... | 2611986 | 1 |
| 1 | 2611950 | 3 | 801313041 | ... | 2611986 | 2 |

## 支持的 Excel Format

### SAP LT23 ExportFormat（自动识别）

```
Transfer Order Number | Transfer order item | Article | ...
2611985              | 1                   | 1318120 | ...
2611986              | 1                   | 1330055 | ...
```

### 简单Format

```
2611985 | 1
2611986 | 1
2611986 | 2
```

## ErrorProcessing

- **File被占用**：自动CreateBackupFile（带时间戳）
- **File不存在**：返回 False and打印Error信息
- **ReadFailed**：打印Details异常and返回 False

## 相关文档

- Details文档：[docs/COPY_TONUMBERS_TO_CSV.md](docs/COPY_TONUMBERS_TO_CSV.md)
- ExampleCode：[examples/copy_tonumbers_example.py](examples/copy_tonumbers_example.py)
- 测试Script：[test_copy_tonumbers.py](test_copy_tonumbers.py)

## 对应的Original始Feature

此Feature替代了Original VBA/VBS Code中的以下operations：

```vba
' 打开 TONUMBERXXYY.XLSX
' 复制 A:B Column
' 粘贴到主File M:N Column
' 关闭 TONUMBERXXYY.XLSX
```

**主要改进**：
- ✅ 支持 CSV Format
- ✅ 自动识别 SAP Format
- ✅ 更好的ErrorProcessing
- ✅ File占用时自动Backup
- ✅ Details的Log输出




