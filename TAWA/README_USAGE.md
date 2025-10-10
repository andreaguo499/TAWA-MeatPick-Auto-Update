# TAWA Orchestrator 使用说明

## 📋 快速开始

### 方式 1: 使用 Excel 文件（推荐）

```bash
# 直接使用 Excel 文件，系统会自动转换为 CSV
python main.py --input data/inbox/Input/review_task_68df470dd33d54f2b7f5f2e6.xlsx
```

**流程：**
```
Excel 文件 (review_task_xxx.xlsx)
  ↓ 自动预处理
CSV 文件 (OCR_for_Picking_New.csv)
  ↓ Loop1: 查询 Item、计算 Operation
  ↓ Loop2: 聚合数量、调整 DN
  ↓ Loop3: 创建新 TO、确认 TO
最终结果 (OCR_for_Picking_New.csv)
```

### 方式 2: 使用 CSV 文件

```bash
# 如果已经有 CSV 文件，直接使用
python main.py --input data/inbox/OCR_for_Picking_New.csv
```

### 方式 3: 使用配置文件的默认路径

```bash
# 使用 config/config.yml 中配置的默认路径
python main.py
```

---

## 📁 输入输出详解

### 输入文件格式

#### Excel 格式（原始输入）
**路径**: `data/inbox/Input/review_task_xxx.xlsx`

**必需列**:
- `Page Number`: 页码
- `TO`: Transfer Order 号（带前导0）
- `OB`: Outbound Delivery 号
- `Ship To`: 收货方
- `Item`: 物料号
- `UOM`: 单位
- `Ordered`: 订购数量
- `Picked`: 拣货数量

**示例**:
```
Page Number | TO        | OB        | Ship To | Item    | UOM | Ordered | Picked
1           | 0002611973| 801312131 | 10      | 1318120 | LB  | 0.5     | 0.3
```

#### CSV 格式（处理后）
**路径**: `data/inbox/OCR_for_Picking_New.csv`

**列结构**（自动生成）:
- `Page Number`: 页码
- `TO`: Transfer Order 号（去除前导0）
- `TO item`: TO 行项目序号（自动生成）
- `OB`: Outbound Delivery 号
- `Ship To`: 收货方
- `Item`: 物料行项目（Loop1 填充）
- `Article`: 物料号（从原 Item 映射）
- `UOM`: 单位
- `Ordered`: 订购数量
- `Picked`: 拣货数量
- `Operation`: 操作类型（Loop1 计算）
- `Dif`: 差异数量（Loop2 填充）
- `Transfer Order Number`: 新 TO 号（Loop3 填充）
- `Transfer order item`: 新 TO 行项目（Loop3 填充）

---

## 🔄 处理流程

### 预处理阶段（仅 Excel 输入需要）

**自动执行的转换**:
1. ✅ 去除 TO 前导 0 (000 → 空)
2. ✅ 生成 TO item 序号（按 TO 分组递增）
3. ✅ 原 Item 列 → Article 列
4. ✅ 创建空 Item 列（供 Loop1 填充）
5. ✅ 添加空列: Operation, Dif, Transfer Order Number, Transfer order item

### Loop1: 初始 TO 确认
- 通过 LT21 查询 Item
- 计算 Operation 类型:
  - `POST`: picked == ordered
  - `POSTWITHDIF`: picked > ordered
  - `TORECREATE`: picked < ordered
- 使用 LT11 执行相应操作

### Loop2: DN 数量调整
- 聚合相同 OB + Item 的 Picked 数量
- 合并 Operation（有 TORECREATE 则标记为 TORECREATE）
- 使用 VL02N 调整数量（仅 TORECREATE）

### Loop3: 批量 TO 创建和确认
- 按 OB 批量处理
- LT03: 创建新 TO
- LT23: 导出 TO 列表
- 回写 TO Number 和 TO item
- LT11: 确认每个 TO
- VL02N: PGI（暂未实现）

---

## 🎯 使用示例

### 示例 1: 测试模式（推荐首次运行）

```bash
# 使用 Excel 文件，干运行模式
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

### 示例 2: 生产模式

```bash
# 真实 SAP 操作（需要 SAP GUI 已登录）
python main.py --input data/inbox/Input/review_task_68df470dd33d54f2b7f5f2e6.xlsx --env PRD
```

### 示例 3: 仅使用 CSV（跳过预处理）

```bash
# 如果已经有处理好的 CSV 文件
python main.py --input data/inbox/OCR_for_Picking_New.csv
```

---

## ⚙️ 命令行参数

```bash
python main.py [OPTIONS]

Options:
  --env ECQ|PRD          环境选择 (默认: ECQ)
  --dry-run              干运行模式，不执行真实 SAP 操作
  --input PATH           输入文件路径（支持 Excel 或 CSV）

示例:
  python main.py                           # 使用默认配置
  python main.py --dry-run                 # 干运行模式
  python main.py --input data/test.xlsx   # 指定 Excel 输入
  python main.py --env PRD                 # 生产环境
```

---

## 📊 输出文件

### 1. 主结果文件
**路径**: `data/inbox/OCR_for_Picking_New.csv`
- 原地更新，包含所有处理结果
- 包含 Loop1/2/3 的所有填充字段

### 2. 临时文件
**路径**: `temp/TONUMBER_<OB>.xlsx`
- Loop3 生成的 LT23 导出文件
- 用于获取新创建的 TO 号

### 3. SAP 操作
- LT11: TO 确认（Loop1 & Loop3）
- VL02N: DN 数量调整（Loop2）
- LT03: 新 TO 创建（Loop3）
- LT23: TO 列表导出（Loop3）

---

## ⚠️ 注意事项

1. **Excel 文件要求**:
   - 必须包含所有必需列
   - TO 列可以有前导 0（会自动去除）
   - 数字列会强制转为字符串（避免精度丢失）

2. **CSV 文件要求**:
   - 必须是标准格式（包含所有 14 列）
   - 编码支持: UTF-8-SIG, Latin-1, CP1252

3. **SAP 连接**:
   - 非 dry-run 模式需要 SAP GUI 已登录
   - 确保有足够的权限执行 LT11, LT21, LT23, LT03, VL02N

4. **文件覆盖**:
   - CSV 输出会原地更新
   - 建议备份原始文件

---

## 🐛 故障排除

### 问题 1: "Excel file not found"
**解决**: 检查文件路径是否正确，确保文件存在

### 问题 2: "Missing required columns"
**解决**: 确保 Excel 文件包含所有必需列（见上文）

### 问题 3: "SAP session check failed"
**解决**: 
- 检查 SAP GUI 是否运行
- 确保已登录 SAP 系统
- 使用 `--dry-run` 测试

### 问题 4: Unicode encoding error
**解决**: 已自动处理，支持多种编码格式

---

## 🚀 最佳实践

1. **首次使用**: 先用 `--dry-run` 测试
2. **文件备份**: 处理前备份原始 Excel
3. **逐步测试**: 可以只运行单个 Loop（需修改代码）
4. **日志查看**: 关注终端输出的每一步状态

---

## 📞 支持

如有问题，请检查：
1. 终端输出的错误信息
2. 输入文件格式是否正确
3. SAP 连接是否正常
4. 是否有必要的 Python 依赖

依赖列表:
```bash
pip install pandas openpyxl pyyaml pywin32
```


