# TAWA Main.py 完整功能说明

## ✅ 已实现功能

### 1. **Excel 自动预处理** (新增)
- ✅ 自动检测输入文件类型（Excel 或 CSV）
- ✅ 如果是 Excel，自动转换为标准 CSV 格式
- ✅ 与 Jupyter Notebook Cell 1 功能完全一致

### 2. **三个循环完整实现**
- ✅ Loop1: 初始 TO 确认
- ✅ Loop2: OB/Item 聚合和 VL02N 调整
- ✅ Loop3: OB 批量处理

---

## 📁 输入输出流程

### **输入方式 1: Excel 文件**（推荐）
```bash
python main.py --input data/inbox/Input/review_task_xxx.xlsx
```

**处理流程**:
```
Excel 文件
  ↓ [自动预处理]
  1. 去除 TO 前导 0
  2. 生成 TO item 序号
  3. Item 列 → Article 列
  4. 创建空 Item 列
  5. 添加新列（Operation, Dif, Transfer Order Number, Transfer order item）
  ↓
CSV 文件 (data/inbox/OCR_for_Picking_New.csv)
  ↓ [Loop1: 查询 Item、计算 Operation]
  ↓ [Loop2: 聚合数量、调整 DN]
  ↓ [Loop3: 创建新 TO、确认 TO]
  ↓
最终结果 CSV（原地更新）
```

### **输入方式 2: CSV 文件**
```bash
python main.py --input data/inbox/OCR_for_Picking_New.csv
```

**说明**: 如果 CSV 已经是标准格式，跳过预处理，直接进入 Loop1

---

## 📊 输入输出详细说明

### **输入 (Input)**

#### Excel 格式要求:
**必需列**:
- `Page Number`: 页码
- `TO`: Transfer Order 号（可以有前导 0，会自动去除）
- `OB`: Outbound Delivery 号
- `Ship To`: 收货方
- `Item`: 物料号
- `UOM`: 单位
- `Ordered`: 订购数量
- `Picked`: 拣货数量

**示例**:
```
Page Number | TO         | OB        | Ship To | Item    | UOM | Ordered | Picked
1           | 0002686523 | 801498310 | 10      | 1318120 | LB  | 1       | 13.2
```

#### CSV 格式（预处理后）:
**14 列结构**:
```
Page Number, TO, TO item, OB, Ship To, Item, Article, UOM, Ordered, Picked, 
Operation, Dif, Transfer Order Number, Transfer order item
```

### **输出 (Output)**

#### 主结果文件:
```
data/inbox/OCR_for_Picking_New.csv
```

**更新内容**:
- Loop1 填充: `Item`（从 SAP 查询）、`Operation`（POST/POSTWITHDIF/TORECREATE）
- Loop2 更新: `Picked`（聚合）、`Operation`（合并）
- Loop3 填充: `Transfer Order Number`、`Transfer order item`

#### 临时文件:
```
temp/TONUMBER_<OB>.xlsx
```
- Loop3 生成的 LT23 导出文件
- 用于回写新创建的 TO 号

---

## 🚀 使用方法

### **快速开始**

```bash
# 1. 准备 Excel 文件
#    放到: data/inbox/Input/ 目录

# 2. 运行测试（推荐首次）
python main.py --input data/inbox/Input/你的文件.xlsx --dry-run

# 3. 正式运行（需要 SAP GUI 已登录）
python main.py --input data/inbox/Input/你的文件.xlsx
```

### **完整命令示例**

```bash
# 示例 1: 测试模式（不执行真实 SAP 操作）
python main.py --input data/inbox/Input/20251008_68e6939a160ece14cb776d7a_v1.xlsx --dry-run

# 示例 2: 生产模式（执行真实 SAP 操作）
python main.py --input data/inbox/Input/20251008_68e6939a160ece14cb776d7a_v1.xlsx

# 示例 3: 生产环境
python main.py --input data/inbox/Input/20251008_68e6939a160ece14cb776d7a_v1.xlsx --env PRD

# 示例 4: 使用默认配置文件路径
python main.py
```

---

## 🆚 对比：Jupyter Notebook vs Main.py

| 功能 | Jupyter Notebook | Main.py |
|------|------------------|---------|
| Excel 转 CSV | ✅ Cell 1 手动运行 | ✅ 自动运行 |
| Loop1 执行 | ✅ Cell 8 手动运行 | ✅ 自动运行 |
| Loop2 执行 | ✅ Cell 9 手动运行 | ✅ 自动运行 |
| Loop3 执行 | ✅ Cell 10 手动运行 | ✅ 自动运行 |
| 一键执行 | ❌ 需要逐个 Cell 运行 | ✅ 一个命令全部完成 |
| 调试能力 | ✅ 强（可以单步） | ⚠️ 弱（但可以用 --dry-run） |
| 生产使用 | ❌ 不推荐 | ✅ 推荐 |

---

## 📝 数据转换详解

### **Excel → CSV 转换规则**

1. **TO 列处理**:
   - 输入: `0002686523`
   - 输出: `2686523` (去除前导的 3 个 0)

2. **TO item 生成**:
   ```
   TO       → TO item
   2686523  → 1 (第一行)
   2686523  → 2 (第二行)
   2686523  → 3 (第三行)
   2686524  → 1 (新 TO，重新计数)
   ```

3. **Item/Article 映射**:
   ```
   原 Excel:         转换后 CSV:
   Item: 1318120  →  Item: (空)
                     Article: 1318120
   ```

4. **新增空列**:
   - `Operation`: Loop1 填充 (POST/POSTWITHDIF/TORECREATE)
   - `Dif`: Loop2 填充（差异数量）
   - `Transfer Order Number`: Loop3 填充（新 TO 号）
   - `Transfer order item`: Loop3 填充（新 TO 项目号）

---

## ⚙️ 配置文件说明

### **config/config.yml**

```yaml
# 输入文件配置
excel:
  input_path: "data/inbox/OCR for Picking New.xlsm"  # 默认输入路径

# 运行模式
guards:
  dry_run: false  # false = 真实 SAP 操作, true = 测试模式
```

**注意**: 
- 命令行参数会覆盖配置文件
- `--dry-run` 标志会强制开启测试模式
- `--input` 参数会覆盖配置文件中的路径

---

## ✅ 优势

### **相比 Jupyter Notebook**:
1. ✅ 一键执行，无需手动运行多个 Cell
2. ✅ 更适合生产环境使用
3. ✅ 自动化程度更高
4. ✅ 错误处理更完善
5. ✅ 支持命令行参数，更灵活

### **相比原来的 main.py**:
1. ✅ 新增 Excel 自动预处理功能
2. ✅ 支持直接输入 Excel 文件
3. ✅ 保留了 Notebook Cell 1 的所有转换逻辑
4. ✅ 更完整的数据流程

---

## 🎯 关键点总结

### **输入**:
- ✅ **Excel 文件**: 会自动转换为 CSV（推荐）
- ✅ **CSV 文件**: 直接使用（跳过预处理）

### **输出**:
- ✅ **CSV 文件**: `data/inbox/OCR_for_Picking_New.csv`（原地更新）
- ✅ **临时文件**: `temp/TONUMBER_<OB>.xlsx`（Loop3 生成）

### **前处理功能**:
- ✅ **已集成**: 与 Jupyter Notebook Cell 1 完全一致
- ✅ **自动运行**: 检测到 Excel 输入时自动执行
- ✅ **无需手动**: 不需要单独运行转换脚本

---

## 🚨 注意事项

1. **Excel 文件要求**:
   - 必须包含所有必需列（见上文）
   - 建议使用 `.xlsx` 格式
   - 确保数据格式正确

2. **SAP 连接**:
   - 非 dry-run 模式需要 SAP GUI 已登录
   - 确保有足够权限执行 LT11, LT21, LT23, LT03, VL02N

3. **文件覆盖**:
   - CSV 输出会原地更新
   - 建议备份原始 Excel 文件

4. **首次使用**:
   - 强烈建议先用 `--dry-run` 测试
   - 确认流程正确后再正式运行

---

## 📞 支持

### **依赖安装**:
```bash
pip install pandas openpyxl pyyaml pywin32
```

### **常见问题**:
1. **Excel 文件找不到**: 检查路径是否正确
2. **Missing required columns**: 确保 Excel 包含所有必需列
3. **SAP session failed**: 确保 SAP GUI 已登录，或使用 `--dry-run`

---

## 🎉 完成！

现在您可以：
- ✅ 直接使用 Excel 文件作为输入
- ✅ 一个命令完成所有处理
- ✅ 不需要手动运行 Jupyter Notebook Cell 1
- ✅ 完全自动化的 TAWA 流程

**享受自动化带来的便利！** 🚀


