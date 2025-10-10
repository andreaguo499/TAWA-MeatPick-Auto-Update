# TAWA Main.py - 最新架构说明

## 🎯 核心架构：双 CSV 分离存储与处理

### 📁 **关键文件路径**

```
D:\File\AI\TAWA\data\inbox\
├── Input/                                    # 原始 Excel 文件
│   ├── 20251008_xxx_v1.xlsx
│   └── Complete/                            # 处理完成后移动到这里
│
├── Generate/                                # ⭐ 转换结果存储（只读）
│   └── OCR_for_Picking_New.csv             # 存档用，不参与 SAP 处理
│
└── OCR_for_Picking_New.csv                 # ⭐ SAP Loop1-3 处理文件
```

---

## 🔄 完整流程

```
1️⃣ Excel 转换
   Input/xxx.xlsx 
   → Generate/OCR_for_Picking_New.csv (存档，不变)
   → OCR_for_Picking_New.csv (处理，会变)

2️⃣ Loop1: 初始 TO 确认
   读写: OCR_for_Picking_New.csv
   不动: Generate/OCR_for_Picking_New.csv

3️⃣ Loop2: OB/Item 聚合
   读写: OCR_for_Picking_New.csv
   不动: Generate/OCR_for_Picking_New.csv

4️⃣ Loop3: 批量 TO 处理
   读写: OCR_for_Picking_New.csv
   不动: Generate/OCR_for_Picking_New.csv

5️⃣ 文件归档
   xxx.xlsx → Input/Complete/
```

---

## 📊 两个 CSV 的区别

| 特性 | Generate 文件夹 | Main Inbox |
|------|----------------|------------|
| **路径** | `data/inbox/Generate/OCR_for_Picking_New.csv` | `data/inbox/OCR_for_Picking_New.csv` |
| **用途** | 📦 **存储/存档** | 🔄 **SAP 处理** |
| **修改** | ❌ 转换后不再修改 | ✅ Loop1/2/3 会修改 |
| **内容** | 原始转换结果 | 最终处理结果 |

---

## ⚙️ 功能特性

### ✅ **Excel 转换（自动）**
- 去除 TO 前导 0
- 生成 TO item 序号
- **清理 OB 格式**（去除 `/`, `-`, 空格）
- **验证 OB 格式**（9位数字 + 以8开头）
- Item → Article 映射
- **双输出**: Generate (存档) + Main (处理)

### ✅ **SAP 处理（Loop1-3）**
- **Loop1**: LT21 查询 + LT11 确认
- **Loop2**: 聚合数量 + VL02N 调整
- **Loop3**: LT03 创建 + LT23 导出 + LT11 确认
- **仅修改**: `data/inbox/OCR_for_Picking_New.csv`

### ✅ **文件管理（自动）**
- 自动选择最旧的 Excel 文件
- 处理完成后移动到 Complete 文件夹
- Generate 文件夹保留原始转换结果

---

## 🚀 使用命令

```bash
# 自动处理（选择最旧文件）
python main.py

# 测试模式
python main.py --dry-run

# 手动指定文件
python main.py --input data/inbox/Input/xxx.xlsx
```

---

## 📝 输出日志示例

```
[INFO] Input is Excel file, preprocessing required
[INFO] Source: data/inbox/Input/20251008_xxx_v1.xlsx
[INFO] Storage location: data/inbox/Generate/OCR_for_Picking_New.csv
[INFO] Processing location: data/inbox/OCR_for_Picking_New.csv

============================================================
PREPROCESSING: Excel to CSV Conversion
============================================================
Reading Excel file: data/inbox/Input/20251008_xxx_v1.xlsx
[OK] Excel loaded: 23 rows
[OK] CSV saved to Generate (storage): data\inbox\Generate\OCR_for_Picking_New.csv
[OK] CSV copied for processing: data\inbox\OCR_for_Picking_New.csv
[OK] Output structure: 23 rows, 14 columns
[INFO] OB Validation: 23/23 rows have valid OB format (9 digits starting with 8)

============================================================
LOOP1: Initial TO Confirmation
============================================================
...
```

---

## 💡 为什么使用双 CSV？

| 优势 | 说明 |
|------|------|
| 🔒 **数据安全** | 原始转换结果永久保存 |
| 🔄 **便于恢复** | 处理出错可以从 Generate 恢复 |
| 📊 **便于对比** | 可以对比转换前后的变化 |
| 🔍 **故障排查** | 保留原始数据便于调试 |

---

## 🔍 故障恢复

如果 SAP 处理出错，可以从 Generate 文件夹恢复：

```powershell
# 恢复原始转换结果
Copy-Item data\inbox\Generate\OCR_for_Picking_New.csv data\inbox\OCR_for_Picking_New.csv

# 然后重新运行
python main.py
```

---

## 🎯 关键点总结

1. ✅ **Generate 文件夹**: 只存储，不参与 SAP 处理
2. ✅ **Main Inbox 文件**: Loop1-3 的输入和输出
3. ✅ **自动双输出**: 转换时自动保存到两个位置
4. ✅ **OB 格式**: 自动清理为 9 位数字（以8开头）
5. ✅ **文件归档**: 处理完成后自动移动到 Complete

**一个命令，完整流程，数据安全！** 🚀


