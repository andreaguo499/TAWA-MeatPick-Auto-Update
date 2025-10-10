# Jupyter Notebook 输入文件指南

## 📋 各 Cell 使用的输入文件总览

### 主输入文件
**核心Excel文件**: `D:\File\AI\TAWA\data\inbox\OCR for Picking New.xlsm`
- Sheet名称: `ReviewData`
- 这是**整个流程的源头文件**

### 各 Cell 输入文件详情

| Cell | 功能 | 输入文件 | 说明 |
|------|------|---------|------|
| Cell 1 | 初始化 | 无 | 导入模块 |
| Cell 2 | 加载配置 | `OCR for Picking New.xlsm` | 从配置加载 |
| Cell 3 | 加载数据 | `OCR for Picking New.xlsm` | **主数据源** |
| Cell 4 | 调试数据流 | 使用Cell 3加载的数据 | 无新文件 |
| Cell 5 | SAP连接测试 | 无 | 测试SAP |
| Cell 6 | SAP字段填充测试 | 使用Cell 3加载的数据 | 无新文件 |
| Cell 7 | Loop1 确认 | 使用Cell 3加载的数据 | 无新文件 |
| Cell 8 | Loop2 调整 | `OCR_for_Picking_New.csv` | **CSV版本** |
| Cell 9 | OB批处理 | `OCR_for_Picking_New_updated.csv` | **Loop2输出** |
| Cell 10 | 检查状态 | 日志文件 | 查看运行日志 |
| Cell 11 | 配置工具 | 无 | 配置管理 |

---

## 📁 文件流转关系

```
1. 主输入文件 (手动维护)
   └─> OCR for Picking New.xlsm (ReviewData sheet)
       └─> Cell 2, 3, 4, 6, 7 使用

2. CSV转换 (Loop1输出)
   └─> OCR_for_Picking_New.csv
       └─> Cell 8 (Loop2) 使用

3. 更新后的CSV (Loop2输出)
   └─> OCR_for_Picking_New_updated.csv (带M、N列)
       └─> Cell 9 (OB批处理) 使用
```

---

## ✅ 如何添加新数据

### 方法一：推荐方式（只维护一个文件）
**直接在主Excel文件添加数据：**
```
D:\File\AI\TAWA\data\inbox\OCR for Picking New.xlsm
```

**在 `ReviewData` sheet 中添加新行，包含以下列：**
- Page Number
- TO
- TO item
- OB
- Ship To
- Item
- Article
- UOM
- Ordered
- Picked
- Operation
- Dif

**然后按顺序运行：**
1. Cell 3 - 重新加载数据
2. Cell 7 - Loop1 确认
3. Cell 8 - Loop2 调整
4. Cell 9 - OB批处理

### 方法二：高级方式（仅Loop2/Loop3）
如果只需要运行Loop2或OB批处理，可以直接编辑：
```
D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New.csv
```

---

## 🔄 文件更新流程

### 完整流程
```
步骤1: 编辑主Excel
  ↓
OCR for Picking New.xlsm
  ↓
步骤2: 运行Cell 3 (加载数据)
  ↓
步骤3: 运行Cell 7 (Loop1)
  ↓
生成: OCR_for_Picking_New.csv
  ↓
步骤4: 运行Cell 8 (Loop2)
  ↓
生成: OCR_for_Picking_New_updated.csv (带M、N列)
  ↓
步骤5: 运行Cell 9 (OB批处理)
  ↓
完成所有SAP事务
```

### 快速流程（跳过Loop1）
```
编辑: OCR_for_Picking_New.csv
  ↓
运行Cell 8 (Loop2)
  ↓
运行Cell 9 (OB批处理)
```

---

## 📝 重要提示

### ⚠️ 数据一致性
- **主源**: `OCR for Picking New.xlsm` 是唯一的主数据源
- **衍生文件**: CSV文件都是从Excel衍生的
- **建议**: 始终在Excel中维护数据，保持单一数据源

### 📊 必需列
Excel文件必须包含以下列：
- **TO** - Transfer Order号
- **TO item** - TO项目号
- **OB** - Outbound Delivery号
- **Item** - 项目编号
- **Ordered** - 订购数量
- **Picked** - 拣货数量

### 🔧 M和N列
- **M列**: Loop2输出的新TO号
- **N列**: Loop2输出的新TO项目号
- 这两列由Loop2自动生成，用于Loop3/OB批处理

---

## 🎯 推荐工作流

### 日常使用
1. **只编辑一个文件**: `OCR for Picking New.xlsm`
2. **按顺序运行Cell**: 3 → 7 → 8 → 9
3. **CSV文件自动更新**: 无需手动维护

### 调试特定步骤
- **只测试Loop1**: 运行Cell 3, 7
- **只测试Loop2**: 运行Cell 8
- **只测试OB批处理**: 运行Cell 9

---

## 📂 文件位置汇总

```
D:\File\AI\TAWA\data\inbox\
├── OCR for Picking New.xlsm          ← 主输入文件 (手动维护)
├── OCR_for_Picking_New.csv           ← Loop1输出
└── OCR_for_Picking_New_updated.csv   ← Loop2输出 (带M、N列)

D:\File\AI\TAWA\temp\
└── TONUMBER_*.xlsx                    ← LT23导出的TO列表
```

---

## 💡 常见问题

**Q: 我需要在哪里添加新数据？**
A: 在 `OCR for Picking New.xlsm` 的 `ReviewData` sheet 中添加新行。

**Q: 能否直接编辑CSV文件？**
A: 可以，但不推荐。建议只在Excel中维护数据，保持单一数据源。

**Q: M和N列从哪里来？**
A: 由Cell 8 (Loop2) 自动生成，存储在 `OCR_for_Picking_New_updated.csv` 中。

**Q: 如何重新开始整个流程？**
A: 
1. 编辑 `OCR for Picking New.xlsm`
2. 依次运行 Cell 3, 7, 8, 9
3. 所有中间文件会自动更新




