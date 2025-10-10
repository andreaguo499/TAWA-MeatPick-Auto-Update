# TAWA Main Orchestrator 使用指南

## 📋 输入输出流程说明

### 当前 main.py 的输入输出

#### **输入 (Input)**
```
data/inbox/OCR_for_Picking_New.csv
```
- 这是经过预处理的CSV文件
- 必须包含以下列：
  - `Page Number`, `TO`, `TO item`, `OB`, `Ship To`
  - `Item`, `Article`, `UOM`, `Ordered`, `Picked`
  - `Operation`, `Dif`, `Transfer Order Number`, `Transfer order item`

#### **输出 (Output)**
```
1. 原地更新：data/inbox/OCR_for_Picking_New.csv
   - Loop1: 填充 Item 列、Operation 列
   - Loop2: 聚合 Picked 数量、更新 Operation
   - Loop3: 填充 Transfer Order Number 和 Transfer order item

2. 临时文件：temp/TONUMBER_<OB>.xlsx
   - Loop3 生成的 LT23 导出文件

3. SAP 操作结果
   - LT11 确认 TO
   - VL02N 调整 DN 数量
   - LT03 创建新 TO
```

---

## ❌ 当前问题

**Jupyter Notebook Cell 1 的 Excel 转 CSV 功能在 main.py 中被移除了！**

这意味着：
- ❌ 无法直接从原始 Excel 文件开始
- ❌ 用户需要手动运行 Notebook Cell 1 来生成 CSV
- ❌ 不够自动化

---

## ✅ 解决方案

我将为您添加两个功能：

### 方案 1: 在 main.py 中添加 Excel 预处理功能
- 自动检测输入是 Excel 还是 CSV
- 如果是 Excel，自动转换为标准格式的 CSV
- 保持与 Notebook Cell 1 相同的转换逻辑

### 方案 2: 创建独立的预处理脚本
- `preprocess.py`: 将原始 Excel 转为标准 CSV
- `main.py`: 只处理标准 CSV

---

## 推荐：方案 1 (集成到 main.py)

### 优点
- ✅ 一键执行，完全自动化
- ✅ 用户只需关心原始 Excel 文件
- ✅ 减少手动步骤

### 使用��式
```bash
# 直接使用原始 Excel 文件
python main.py --input data/inbox/Input/review_task_xxx.xlsx

# 系统会自动：
# 1. 检测到是 Excel 文件
# 2. 转换为标准 CSV 格式
# 3. 运行三个循环
```

---

## 📁 完整的数据流程

```
原始数据
  ↓
data/inbox/Input/review_task_xxx.xlsx
  ↓ (自动转换)
data/inbox/OCR_for_Picking_New.csv  ← main.py 读取
  ↓
Loop1: 查询 Item、计算 Operation
  ↓
Loop2: 聚合数量、调整 DN
  ↓
Loop3: 创建新 TO、确认 TO
  ↓
data/inbox/OCR_for_Picking_New.csv  ← 最终结果 (原地更新)
```

---

## 🚀 下一步

您希望我：
1. **在 main.py 中添加 Excel 预处理功能** (推荐)
2. **创建独立的 preprocess.py 脚本**
3. **保持当前方式，手动准备 CSV**

请告诉我您的选择，我会立即实现！


