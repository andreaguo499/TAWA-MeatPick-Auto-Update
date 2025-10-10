# TAWA 文件路径说明 - 双 CSV 架构

## 📁 文件夹结构

```
D:\File\AI\TAWA\
├── data/
│   └── inbox/
│       ├── Input/                              # 📥 原始 Excel 文件
│       │   ├── 20251008_xxx_v1.xlsx
│       │   ├── 20251008_xxx_v2.xlsx
│       │   └── Complete/                       # ✅ 已处理文件存档
│       │       └── 20251008_xxx_v1.xlsx
│       │
│       ├── Generate/                           # 📦 转换结果存储（只读）
│       │   └── OCR_for_Picking_New.csv         # 存档用，不参与 SAP 处理
│       │
│       └── OCR_for_Picking_New.csv             # 🔄 SAP Loop1-3 处理文件
```

---

## 🎯 双 CSV 架构说明

### **架构设计**

系统使用**两个 CSV 文件**来分离存储和处理：

| 位置 | 文件路径 | 用途 | 是否修改 |
|------|---------|------|---------|
| **Generate** | `data/inbox/Generate/OCR_for_Picking_New.csv` | 📦 **存储/存档** | ❌ 不修改 |
| **Main Inbox** | `data/inbox/OCR_for_Picking_New.csv` | 🔄 **SAP 处理** | ✅ 会修改 |

---

## 🔄 完整工作流程

### **阶段 1: Excel 转换**

```
输入: data/inbox/Input/20251008_xxx_v1.xlsx
  ↓
[预处理转换]
  - 去除 TO 前导 0
  - 生成 TO item 序号
  - 清理 OB 格式
  - Item → Article 映射
  ↓
输出到两个位置:
  1. data/inbox/Generate/OCR_for_Picking_New.csv     ← 存档
  2. data/inbox/OCR_for_Picking_New.csv              ← 处理
```

**输出日志**:
```
[OK] CSV saved to Generate (storage): data\inbox\Generate\OCR_for_Picking_New.csv
[OK] CSV copied for processing: data\inbox\OCR_for_Picking_New.csv
```

---

### **阶段 2: SAP Loop 处理**

```
读取: data/inbox/OCR_for_Picking_New.csv
  ↓
Loop1: 初始 TO 确认
  - 查询 Item (LT21)
  - 计算 Operation
  - LT11 确认
  - 更新文件: data/inbox/OCR_for_Picking_New.csv
  ↓
Loop2: OB/Item 聚合
  - 聚合数量
  - VL02N 调整
  - 更新文件: data/inbox/OCR_for_Picking_New.csv
  ↓
Loop3: 批量 TO 处理
  - LT03 创建 TO
  - LT23 导出
  - LT11 确认
  - 更新文件: data/inbox/OCR_for_Picking_New.csv
```

**注意**: 
- ✅ 只有 `data/inbox/OCR_for_Picking_New.csv` 被 Loop1-3 修改
- ❌ `data/inbox/Generate/OCR_for_Picking_New.csv` 保持原始转换状态

---

## 📊 文件内容对比

### **转换后（两个文件内容相同）**

```csv
Page Number,TO,TO item,OB,Ship To,Item,Article,UOM,Ordered,Picked,Operation,Dif,...
1,2611973,1,801312131,10,,1318120,LB,0.5,0.3,,,
```

### **Loop1 处理后（只有 Main Inbox 被修改）**

**Generate 文件** (保持不变):
```csv
Page Number,TO,TO item,OB,Ship To,Item,Article,UOM,Ordered,Picked,Operation,Dif,...
1,2611973,1,801312131,10,,1318120,LB,0.5,0.3,,,
```

**Main Inbox 文件** (被 Loop1 更新):
```csv
Page Number,TO,TO item,OB,Ship To,Item,Article,UOM,Ordered,Picked,Operation,Dif,...
1,2611973,1,801312131,10,10,1318120,LB,0.5,0.3,TORECREATE,,
```
↑ 注意：Item 列被填充为 "10"，Operation 被填充为 "TORECREATE"

---

## 💡 为什么使用双 CSV 架构？

### **优点**

| 优点 | 说明 |
|------|------|
| 🔒 **保留原始数据** | Generate 文件夹保存转换后的原始数据 |
| 🔄 **安全处理** | SAP 处理不会影响存档文件 |
| 📊 **便于对比** | 可以对比处理前后的变化 |
| 🔍 **故障排查** | 出错时可以查看原始转换结果 |
| 📦 **存档管理** | Generate 文件夹可以按日期归档 |

### **使用场景**

1. **对比分析**: 比较转换结果和最终处理结果
   ```
   Compare: Generate/OCR_for_Picking_New.csv
            vs
            OCR_for_Picking_New.csv
   ```

2. **重新处理**: 如果处理出错，可以从 Generate 文件恢复
   ```bash
   # 恢复原始转换结果
   copy data\inbox\Generate\OCR_for_Picking_New.csv data\inbox\OCR_for_Picking_New.csv
   ```

3. **数据审计**: 验证转换是否正确
   ```bash
   # 查看原始转换结果
   type data\inbox\Generate\OCR_for_Picking_New.csv
   ```

---

## 🔍 文件内容追踪

### **转换阶段**
```
Excel → Generate/OCR_for_Picking_New.csv (存档)
     ↘ OCR_for_Picking_New.csv (处理)

两个文件内容相同
```

### **Loop1 后**
```
Generate/OCR_for_Picking_New.csv
  - Item 列: 空
  - Operation 列: 空

OCR_for_Picking_New.csv
  - Item 列: 填充 (如: 10, 20, 30)
  - Operation 列: 填充 (如: POST, TORECREATE)
```

### **Loop2 后**
```
Generate/OCR_for_Picking_New.csv
  - 保持不变

OCR_for_Picking_New.csv
  - 行数可能减少（聚合）
  - Picked 列: 聚合后的值
  - Operation 列: 合并后的值
```

### **Loop3 后**
```
Generate/OCR_for_Picking_New.csv
  - 保持不变

OCR_for_Picking_New.csv
  - Transfer Order Number: 填充
  - Transfer order item: 填充
```

---

## 📋 配置说明

### **代码中的路径配置**

```python
# 在 TAWAOrchestrator.__init__ 中
if input_path.endswith(('.xlsx', '.xlsm', '.xls')):
    self.generate_csv = 'data/inbox/Generate/OCR_for_Picking_New.csv'  # 存储
    self.input_csv = 'data/inbox/OCR_for_Picking_New.csv'              # 处理
```

### **处理流程日志**

```
[INFO] Input is Excel file, preprocessing required
[INFO] Source: data/inbox/Input/20251008_xxx_v1.xlsx
[INFO] Storage location: data/inbox/Generate/OCR_for_Picking_New.csv
[INFO] Processing location: data/inbox/OCR_for_Picking_New.csv
```

---

## 🚨 注意事项

### **1. Generate 文件夹用途**
- ✅ **用于**: 存储原始转换结果
- ✅ **用于**: 数据审计和对比
- ✅ **用于**: 故障恢复
- ❌ **不用于**: SAP 处理

### **2. Main Inbox 文件**
- ✅ **用于**: Loop1/2/3 处理
- ✅ **会被修改**: 每个 Loop 都会更新内容
- ⚠️ **不要手动编辑**: 会被 Loop 覆盖

### **3. 文件生命周期**
```
Excel 文件
  ↓ 转换
Generate CSV (存档，不变)
Main CSV (初始)
  ↓ Loop1
Main CSV (更新)
  ↓ Loop2
Main CSV (更新)
  ↓ Loop3
Main CSV (最终结果)
```

---

## 📁 存档建议

### **按日期归档 Generate 文件夹**

```bash
# 每天结束后，可以归档当天的 Generate 文件
# 创建日期文件夹
mkdir data\inbox\Generate\Archive\20251008

# 复制当天生成的 CSV
copy data\inbox\Generate\OCR_for_Picking_New.csv data\inbox\Generate\Archive\20251008\

# 或者重命名保存
copy data\inbox\Generate\OCR_for_Picking_New.csv data\inbox\Generate\Archive\20251008_OCR_for_Picking_New.csv
```

---

## 🎯 总结

| 特性 | Generate CSV | Main CSV |
|------|-------------|----------|
| **位置** | `data/inbox/Generate/` | `data/inbox/` |
| **用途** | 📦 存储/存档 | 🔄 SAP 处理 |
| **是否修改** | ❌ 不修改 | ✅ 会修改 |
| **内容** | 原始转换结果 | Loop 处理结果 |
| **生命周期** | 永久保存 | 每次覆盖 |

**双 CSV 架构确保数据安全和可追溯性！** ✨


