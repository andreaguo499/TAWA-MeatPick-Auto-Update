# Copy TO Numbers to CSV - Quick Start

## 功能概述

将从 SAP LT23 导出的 TO 列表从 Excel 文件复制到主 CSV 文件的 M 和 N 列。

## 快速使用

### 方法 1：使用默认路径

```python
from src.services.lt23_excel_handler import standalone_copy_tonumbers_to_csv

# 默认路径：
# - Excel: D:\File\AI\TAWA\temp\TONUMBER0339.XLSX
# - CSV:   D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New_updated.csv

success = standalone_copy_tonumbers_to_csv()
```

### 方法 2：使用自定义路径

```python
from src.services.lt23_excel_handler import copy_tonumbers_to_csv

success = copy_tonumbers_to_csv(
    temp_file_path=r"D:\File\AI\TAWA\temp\TONUMBER0339.XLSX",
    main_csv_path=r"D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New_updated.csv"
)
```

### 方法 3：命令行测试

```bash
# 运行测试
python test_copy_tonumbers.py

# 运行示例
python examples/copy_tonumbers_example.py
```

## 工作流程

1. **从 SAP 导出 TO 列表**
   - 使用 LT23 导出 TO 列表到 Excel
   - 文件保存到：`D:\File\AI\TAWA\temp\TONUMBER{OB}.XLSX`

2. **运行复制函数**
   ```python
   from src.services.lt23_excel_handler import standalone_copy_tonumbers_to_csv
   standalone_copy_tonumbers_to_csv()
   ```

3. **检查结果**
   - TO 号码复制到 CSV 的 M 列
   - TO Item 复制到 CSV 的 N 列

## 输出示例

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

## 支持的 Excel 格式

### SAP LT23 导出格式（自动识别）

```
Transfer Order Number | Transfer order item | Article | ...
2611985              | 1                   | 1318120 | ...
2611986              | 1                   | 1330055 | ...
```

### 简单格式

```
2611985 | 1
2611986 | 1
2611986 | 2
```

## 错误处理

- **文件被占用**：自动创建备份文件（带时间戳）
- **文件不存在**：返回 False 并打印错误信息
- **读取失败**：打印详细异常并返回 False

## 相关文档

- 详细文档：[docs/COPY_TONUMBERS_TO_CSV.md](docs/COPY_TONUMBERS_TO_CSV.md)
- 示例代码：[examples/copy_tonumbers_example.py](examples/copy_tonumbers_example.py)
- 测试脚本：[test_copy_tonumbers.py](test_copy_tonumbers.py)

## 对应的原始功能

此功能替代了原 VBA/VBS 代码中的以下操作：

```vba
' 打开 TONUMBERXXYY.XLSX
' 复制 A:B 列
' 粘贴到主文件 M:N 列
' 关闭 TONUMBERXXYY.XLSX
```

**主要改进**：
- ✅ 支持 CSV 格式
- ✅ 自动识别 SAP 格式
- ✅ 更好的错误处理
- ✅ 文件占用时自动备份
- ✅ 详细的日志输出




