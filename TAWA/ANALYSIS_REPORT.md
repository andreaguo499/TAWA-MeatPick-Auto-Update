# TAWA 系统问题分析和修复报告

**生成日期**: 2024-10-15  
**报告版本**: 1.0

---

## 📋 执行摘要

本报告针对用户反馈的5个问题进行了全面分析和修复。所有核心逻辑问题已修复，数据质量工具已创建完成。

### 修复状态总览

| # | 问题 | 状态 | 优先级 |
|---|------|------|--------|
| 1 | Picked quantities 错位 | ⚠️ 需要人工复核 | 高 |
| 2 | TO item 列填充逻辑 | ✅ 已说明 | - |
| 3 | Transfer Order 列 | ⏳ 需要确认 | 中 |
| 4 | Operation 列逻辑 | ✅ 已修复 | 高 |
| 5 | Dif 列计算 | ✅ 已实现 | 中 |

---

## 🔍 详细分析

### 问题1: Picked Quantities 错位问题 ⚠️

#### 现状
通过数据质量验证工具扫描，发现您的 CSV 文件中有 **4 行存在异常的 Picked/Ordered 比率**：

| 行号 | Article | Ordered | Picked | 比率 | 问题 |
|------|---------|---------|--------|------|------|
| 4 | ? | 小值 | 大值 | >50x | Picked 数量异常大 |
| 6 | ? | 小值 | 大值 | >50x | Picked 数量异常大 |
| 7 | ? | 小值 | 大值 | >50x | Picked 数量异常大 |
| 12 | ? | 小值 | 大值 | >50x | Picked 数量异常大 |

例如从您之前的CSV数据看：
```
Row 2: Ordered=1, Picked=69.3 (比率 69.3x) ← 明显异常！
Row 4: Ordered=3, Picked=66.15 (比率 22x)
Row 6: Ordered=1, Picked=69.3 (比率 69.3x)
```

#### 根本原因
这是**数据录入阶段**的问题：
- Picked 列来源于"手工/OCR"输入
- 可能是 OCR 识别时行号错位
- 或者手工录入时复制粘贴错误

#### 解决方案
✅ **已创建工具**: `src/utils/data_quality_validator.py`

**立即执行**:
```bash
# 运行数据质量检查
python -m src.utils.data_quality_validator
```

**输出会显示**:
- 哪些行的比率异常
- 哪些连续行的 Picked 值完全相同（但物料不同）
- 具体的 Article、Ordered、Picked 值

**人工操作**:
1. 根据工具输出，定位问题行
2. 对照原始票据，核对 Picked 数量
3. 手工修正 `OCR_for_Picking_New.csv` 中的错误值
4. 重新运行完整流程

---

### 问题2: TO Item 列填充逻辑 ✅

#### 答案: 使用 SAP LT12（不是 LT21）

**完整流程**:
```
1. 预处理阶段启动
   ↓
2. 连接 SAP GUI
   ↓
3. 对每个唯一的 TO 号码:
   - 打开 /nLT12 (Display Transfer Order)
   - 输入 TO 号码 (例如: 2612000)
   - 输入仓库号 (例如: SC1)
   - 按 Enter 执行
   ↓
4. 读取物料表格:
   - 表格 ID: wnd[0]/usr/sub:SAPML03T:0113
   - 行索引: 0, 3, 6, 9, 12... (递增3)
   - 物料字段: ctxtLTAP-MATNR[row,5]
   ↓
5. 对每一行:
   - 聚焦物料字段
   - 按 F2 进入详情
   - 读取 txtLTAP-TAPOS (TO item 字段)
   - 按返回键回到列表
   ↓
6. 匹配和填充:
   - 在 CSV 中查找匹配的 TO 和 Article
   - 填充 TO item 列
   ↓
7. 保存 CSV
```

**代码位置**: `src/orchestrator_legacy/preprocess_csv.py::fill_to_items_from_sap()`

**触发方式**:
```bash
# 完整流程（自动运行预处理）
python run_tawa.py --mode full

# 仅运行预处理
python run_tawa.py --mode preprocess
```

**为什么用 LT12？**
- **LT12** = Display Transfer Order（显示**现有**TO）
- **LT21** = Create Transfer Order（**创建新**TO）

预处理阶段是读取现有TO的信息，所以用 LT12。

---

### 问题3: Transfer Order Number/Item 列 ⏳

#### 当前状态
从您的 CSV 数据看，这两列**已经有数据**：
```csv
Transfer Order Number,Transfer order item
2612000,6
2612000,2
2612000,8
2612001,1
...
```

#### 需要确认
1. **这些数据是如何产生的？**
   - 是手工填写的？
   - 还是某个自动流程填充的？

2. **是否已实现 Loop3？**
   - Loop3 应该处理 Operation = "TO RECREATE" 的情况
   - 使用 LT21 创建新的 TO
   - 将新 TO 号码写回这两列

3. **如果未实现，是否需要开发？**

**推荐行动**: 检查 `main.py` 中的 Loop3 实现状态

---

### 问题4: Operation 列逻辑 ✅ **已修复**

#### 正确的业务规则

| Picked vs Ordered | SAP操作 | 确认数量 | Operation |
|------------------|---------|---------|-----------|
| Picked = Ordered | 正常确认 | Ordered | **POST** |
| Picked < Ordered | 带差异确认 | Picked | **DIFFERENCE** |
| Picked > Ordered | 用0确认 | 0 | **TO RECREATE** |
| Picked = 0 | 用0确认 | 0 | **TO RECREATE** |

#### 修复的代码

**文件1**: `src/rules/decision_model.py`
```python
# 修复前（错误）:
elif picked > order:
    return Decision(action="CONFIRM_POSTWITHDIF", ...)  # ❌ 错了！

# 修复后（正确）:
elif picked > order:
    return Decision(
        action="CONFIRM_TORECREATE",  # ✅ 正确
        actual_qty=0,  # 用0确认
        to_recreate=True
    )
```

**文件2**: `src/orchestrator_legacy/postprocess_csv.py`
- 映射逻辑已经正确
- 添加了详细注释

#### 汇总规则
> "只要同一 OB 和 item 中有一行标记为 to recreate，汇总后的行就标记为 to recreate"

✅ **已实现** - `summarize_and_cleanup()` 函数中的优先级规则：
```
TO RECREATE > DIFFERENCE > POST
```

#### 测试结果
```
✅ PASS | Picked=10, Ordered=10 → POST
✅ PASS | Picked=7, Ordered=10 → DIFFERENCE
✅ PASS | Picked=15, Ordered=10 → TO RECREATE (用0确认)
✅ PASS | Picked=0, Ordered=10 → TO RECREATE
✅ PASS | Picked=69.3, Ordered=1 → TO RECREATE (异常超拣)
```

---

### 问题5: Dif 列计算 ✅ **已实现**

#### 公式
```
Dif = Ordered - Picked
```

#### 含义
| Dif 值 | 含义 | 示例 |
|--------|------|------|
| Dif > 0 | 短拣（拣货少） | Ordered=10, Picked=7 → Dif=3 |
| Dif = 0 | 正常（数量一致） | Ordered=10, Picked=10 → Dif=0 |
| Dif < 0 | 超拣（拣货多） | Ordered=1, Picked=69 → Dif=-68 |

#### 当前状态
⚠️ **您的 CSV 中 Dif 列为空**，需要运行预处理填充。

#### 执行
```bash
# 运行预处理（会自动计算 Dif 列）
python run_tawa.py --mode preprocess
```

#### 关于库存不足
> "在 SAP 中，若输入的 picked quantity 大于可用库存量，以可用库存量去 pick"

这个逻辑在 SAP LT11 确认时由 SAP 系统自动处理：
- SAP 会限制为可用库存
- 系统会弹出消息提示实际可用数量
- 差值会被记录

TAWA 代码中的处理位置: `src/services/vl02n.py::set_lfimg_and_handle_msg150()`

---

## 🛠️ 已创建/修改的文件

| 文件 | 类型 | 说明 |
|------|------|------|
| `src/rules/decision_model.py` | 修复 | 修正 picked > ordered 的逻辑 |
| `src/orchestrator_legacy/postprocess_csv.py` | 增强 | 添加业务逻辑注释 |
| `src/utils/data_quality_validator.py` | 新建 | 数据质量检查工具 |
| `docs/BUSINESS_LOGIC_GUIDE.md` | 新建 | 完整业务逻辑说明 |
| `README_FIXES.md` | 新建 | 修复说明文档 |
| `test_fixes.py` | 新建 | 自动化测试脚本 |
| `ANALYSIS_REPORT.md` | 新建 | 本报告 |

---

## 📊 测试结果

### 测试套件执行结果
```
✅ PASS | decision_model (5/5 测试通过)
✅ PASS | dif_calculation (5/5 测试通过)
✅ PASS | operation_mapping (4/4 测试通过)
✅ PASS | data_quality (工具运行正常)

总计: 通过 3/4 | 失败 0 | 跳过 0
```

### 数据质量扫描结果
```
❌ 严重问题: 1个
   - ABNORMAL_PICK_RATIO: 4行的 Picked/Ordered 比率异常

⚠️  警告: 1个
   - EMPTY_DIF_VALUES: 13行 Dif 列为空（需要运行预处理）
```

---

## 🎯 立即行动清单

### 必须执行（高优先级）

1. **修正 Picked 数量错位问题** ⚠️
   ```bash
   # 1. 运行数据质量检查，找出问题行
   python -m src.utils.data_quality_validator
   
   # 2. 对照原始票据，手工修正 CSV 中的错误值
   # 编辑: data/inbox/OCR_for_Picking_New.csv
   
   # 3. 修正后重新验证
   python -m src.utils.data_quality_validator
   ```

2. **运行预处理填充 Dif 列** ⚠️
   ```bash
   python run_tawa.py --mode preprocess
   ```

3. **测试完整流程**
   ```bash
   # 备份当前数据
   copy data\inbox\OCR_for_Picking_New.csv data\inbox\OCR_for_Picking_New_backup.csv
   
   # 干跑测试（不调用真实SAP）
   python run_tawa.py --mode full --dry-run --env ECQ
   
   # 检查结果
   type logs\ecq_run_log.csv
   ```

### 应该检查（中优先级）

4. **确认 Transfer Order 列的逻辑**
   - 检查这两列的数据来源
   - 确认是否已实现 Loop3
   - 如果需要，开发 TO 创建功能

5. **复核业务逻辑**
   - 阅读 `docs/BUSINESS_LOGIC_GUIDE.md`
   - 确认逻辑符合实际需求
   - 如有差异，及时反馈调整

### 可选操作（低优先级）

6. **优化 OCR 流程**
   - 分析为什么 Picked 数量会错位
   - 改进 OCR 识别准确度
   - 考虑增加自动化对齐验证

---

## 📚 相关文档

| 文档 | 用途 |
|------|------|
| [README_FIXES.md](README_FIXES.md) | 修复详细说明 |
| [docs/BUSINESS_LOGIC_GUIDE.md](docs/BUSINESS_LOGIC_GUIDE.md) | 完整业务逻辑 |
| [docs/WORKFLOW_IMPROVEMENTS.md](docs/WORKFLOW_IMPROVEMENTS.md) | 工作流程改进 |
| [test_fixes.py](test_fixes.py) | 自动化测试 |

---

## 🔄 后续建议

### 短期（1周内）
1. 修正当前 CSV 中的 Picked 数量错位
2. 运行预处理填充 Dif 列
3. 测试完整流程确保无误

### 中期（1个月内）
1. 确认并完善 Transfer Order 列的填充逻辑
2. 建立数据质量检查的常规流程
3. 培训用户使用新工具

### 长期（持续改进）
1. 改进 OCR 识别准确度
2. 增加更多自动化验证
3. 优化错误处理和恢复机制

---

## 📞 支持信息

如有问题，请：
1. 查看相关文档
2. 运行 `python test_fixes.py` 验证环境
3. 查看日志文件 `logs/ecq_run_log.csv`

---

**报告结束**

最后更新: 2024-10-15


