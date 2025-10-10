# Copy TO Numbers to CSV - Usage Guide

## 功能说明

此功能用于将从 SAP LT23 导出的 TO（Transfer Order）列表从 Excel 文件复制到主 CSV 文件的 M 和 N 列。

## 使用场景

在 SAP 之外处理导出的 TO 列表，整理数据为批量确认做准备：

1. 从 LT23 导出 TO 列表到 Excel (例如：`TONUMBER0339.XLSX`)
2. 将 TO 号码和 TO Item 复制到主 CSV 文件的 M 列和 N 列
3. 为后续的批量确认操作准备数据

## 功能实现

### 文件位置
`src/services/lt23_excel_handler.py`

### 主要函数

#### 1. `copy_tonumbers_to_csv(temp_file_path, main_csv_path)`

将 TO 号码从临时 Excel 文件复制到主 CSV 文件。

**参数：**
- `temp_file_path`: 临时 Excel 文件路径（例如：`D:\File\AI\TAWA\temp\TONUMBER0339.XLSX`）
- `main_csv_path`: 主 CSV 文件路径（例如：`D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New_updated.csv`）

**返回：**
- `bool`: 成功返回 True，失败返回 False

**功能：**
1. 读取 Excel 文件中的 TO 号码（支持 SAP 导出格式，带表头）
2. 提取 "Transfer Order Number" 和 "Transfer order item" 列
3. 清空主 CSV 文件的 M 和 N 列
4. 将 TO 号码复制到 M 列，TO Item 复制到 N 列
5. 保存更新后的 CSV 文件

#### 2. `standalone_copy_tonumbers_to_csv(temp_file_path, main_csv_path)`

独立运行的包装函数，带默认参数。

**默认参数：**
- `temp_file_path`: `D:\File\AI\TAWA\temp\TONUMBER0339.XLSX`
- `main_csv_path`: `D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New_updated.csv`

## 使用方法

### 方法 1：Python 代码调用

```python
from src.services.lt23_excel_handler import copy_tonumbers_to_csv

# 自定义路径
success = copy_tonumbers_to_csv(
    temp_file_path=r"D:\File\AI\TAWA\temp\TONUMBER0339.XLSX",
    main_csv_path=r"D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New_updated.csv"
)

if success:
    print("TO numbers copied successfully!")
```

### 方法 2：使用默认路径的独立函数

```python
from src.services.lt23_excel_handler import standalone_copy_tonumbers_to_csv

# 使用默认路径
success = standalone_copy_tonumbers_to_csv()
```

### 方法 3：命令行测试

```bash
# 运行测试脚本
python test_copy_tonumbers.py
```

## Excel 文件格式

### 支持的格式

#### SAP LT23 导出格式（带表头）
```
Transfer Order Number | Transfer order item | Article | ...
2611985              | 1                   | 1318120 | ...
2611986              | 1                   | 1330055 | ...
2611986              | 2                   | 1330056 | ...
```

#### 简单格式（无表头）
```
2611985 | 1
2611986 | 1
2611986 | 2
```

函数会自动识别格式并正确读取。

## CSV 文件格式

### 输入
主 CSV 文件应包含以下列：
- TO, TO item, OB, Item, Article, UOM, Ordered, Picked, Operation, Dif

### 输出
在原有列基础上添加/更新：
- **M 列**: TO 号码
- **N 列**: TO Item

示例：
```
Page Number,TO,TO item,OB,...,M,N
1,2611950,1,801313041,...,2611985,1
1,2611950,2,801313041,...,2611986,1
1,2611950,3,801313041,...,2611986,2
...
```

## 错误处理

### 文件被占用
如果主 CSV 文件被占用（例如在 Excel 中打开），函数会自动创建备份文件：
```
OCR_for_Picking_New_updated_backup_20251001_101530.csv
```

### 其他错误
- 源文件不存在：返回 False 并打印错误信息
- 目标文件不存在：返回 False 并打印错误信息
- 读取失败：返回 False 并打印详细的异常信息

## 测试

### 运行完整测试
```bash
python test_copy_tonumbers.py
```

### 测试输出示例
```
============================================================
STANDALONE TO NUMBERS COPY TO CSV
============================================================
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

## 对应 VBA/VBS 功能

此功能对应原 VBA 代码中的以下操作：

```vba
' 打开导出的文件
Workbooks.Open "C:\TEMP\TONUMBERXXYY.XLSX"
Columns("A:B").Select
Selection.Copy

' 切换到主操作文件
Windows("OCR for Picking New.xlsm").Activate
Range("M1").Select
ActiveSheet.Paste

' 关闭临时文件
Workbooks("TONUMBERXXYY.XLSX").Close
```

**主要改进：**
1. 支持 CSV 格式（不仅限于 Excel）
2. 自动识别 SAP 导出格式
3. 更好的错误处理
4. 文件占用时自动创建备份
5. 详细的日志输出

## 相关文件

- **实现文件**: `src/services/lt23_excel_handler.py`
- **测试脚本**: `test_copy_tonumbers.py`
- **原 VBA 代码**: `data/inbox/Module1.bas` (行 270-280)
- **原 VBS 脚本**: `scripts/sap_standalone_script.vbs` (行 370-376)

