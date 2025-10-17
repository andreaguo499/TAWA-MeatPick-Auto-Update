# TAWA 业务逻辑完整说明

## 📋 概述

本文档详细说明 TAWA 系统的核心业务逻辑，特别是 TO 确认和 Operation 标记的规则。

---

## 🔄 核心流程

### 1. 数据输入（OCR_for_Picking_New.csv）

**数据来源**:
- **手工/OCR**: Page Number, TO, OB, Ship To, Item, Article, UOM, Ordered, Picked
- **SAP LT12**: TO item（通过预处理自动填充）
- **自动计算**: Dif（Ordered - Picked）
- **SAP处理结果**: Operation（POST / DIFFERENCE / TO RECREATE）
- **待实现**: Transfer Order Number, Transfer order item

---

## ✅ TO 确认逻辑（LT11）

### 业务规则

根据 **Picked** 和 **Ordered** 的关系，系统会做出不同的确认决策：

| 情况 | Picked vs Ordered | 操作 | SAP确认数量 | Operation标记 | 说明 |
|------|------------------|------|------------|-------------|------|
| 1 | **Picked = Ordered** | CONFIRM_POST | Ordered | **POST** | 正常确认，数量一致 ✅ |
| 2 | **Picked < Ordered** | CONFIRM_POSTWITHDIF | Picked | **DIFFERENCE** | 短拣，带差异标记 ⚠️ |
| 3 | **Picked > Ordered** | CONFIRM_TORECREATE | 0 | **TO RECREATE** | 超拣，用0确认，需重建TO ❌ |
| 4 | **Picked = 0** | CONFIRM_TORECREATE | 0 | **TO RECREATE** | 零拣，退回库存 🔄 |

### 详细说明

#### 情况1: Picked = Ordered ✅
```
例子: Ordered = 10, Picked = 10
→ Action: CONFIRM_POST
→ SAP确认数量: 10
→ Operation: POST
→ 含义: 完全按订单数量拣货，正常确认
```

#### 情况2: Picked < Ordered ⚠️
```
例子: Ordered = 10, Picked = 7
→ Action: CONFIRM_POSTWITHDIF
→ SAP确认数量: 7（实际拣货量）
→ Operation: DIFFERENCE
→ Dif: 3（Ordered - Picked）
→ 含义: 短拣，拣货量少于订单量
→ SAP行为: 确认7个，并设置差异标记
```

#### 情况3: Picked > Ordered ❌
```
例子: Ordered = 1, Picked = 69.3
→ Action: CONFIRM_TORECREATE
→ SAP确认数量: 0（用零确认）
→ Operation: TO RECREATE
→ Dif: -68.3（Ordered - Picked）
→ 含义: 超拣，拣货量超过订单量
→ SAP行为: 用0确认当前TO，后续需要重新创建TO
```

#### 情况4: Picked = 0 🔄
```
例子: Ordered = 10, Picked = 0
→ Action: CONFIRM_TORECREATE
→ SAP确认数量: 0
→ Operation: TO RECREATE
→ 含义: 未拣货，需要退回库存
→ SAP行为: 用0确认，取消当前TO
```

---

## 📊 Dif 列计算

### 公式
```
Dif = Ordered - Picked
```

### 含义
- **Dif > 0**: 短拣（拣货量 < 订单量）
- **Dif = 0**: 正常（拣货量 = 订单量）
- **Dif < 0**: 超拣（拣货量 > 订单量）

### 示例
```
Ordered = 10, Picked = 7  → Dif = 3  (短拣3个)
Ordered = 10, Picked = 10 → Dif = 0  (正常)
Ordered = 1,  Picked = 69 → Dif = -68 (超拣68个)
```

---

## 🔧 SAP 事务码使用

### LT12 - Display Transfer Order
**用途**: 查询 TO item 编号  
**时机**: 预处理阶段  
**操作**:
1. 输入 TO 号码和仓库号
2. 读取物料列表
3. 进入每行获取 TO item（TAPOS字段）
4. 匹配 Article 号码填充到 CSV

### LT11 - Confirm Transfer Order
**用途**: 确认 TO  
**时机**: 主处理阶段  
**操作**:
- **POST**: 正常确认，输入订单数量
- **POSTWITHDIF**: 确认实际拣货量，勾选差异标记
- **TORECREATE**: 输入0，勾选差异标记

### LT21 - Create Transfer Order
**用途**: 创建新的 TO（用于重建）  
**时机**: Loop3 阶段（待实现）  
**场景**: 处理 Operation = "TO RECREATE" 的情况

---

## 📝 数据列说明

### 自动填充列

| 列名 | 填充时机 | 数据源 | 计算方式 |
|-----|---------|-------|---------|
| **TO item** | 预处理 | SAP LT12 | 根据TO和Article匹配 |
| **Dif** | 预处理 | 计算 | Ordered - Picked |
| **Operation** | 后处理 | LT11结果 | 根据确认操作映射 |
| Transfer Order Number | Loop3（待实现） | SAP LT21 | 新建TO后获取 |
| Transfer order item | Loop3（待实现） | SAP LT21 | 新建TO后获取 |

---

## ⚠️ 常见问题和注意事项

### 1. Picked 数量错位问题
**问题**: 报告中的 Picked 数量与实际票据不符，很多抓取了上一行的重量

**原因**:
- OCR 识别错误
- 手工录入时复制粘贴错位
- 数据对齐问题

**解决方案**:
- 使用数据质量验证工具检测
- 人工复核异常数据
- 改进 OCR 识别流程

### 2. Operation 列全部为 POSTWITHDIF
**问题**: 所有行都显示 POSTWITHDIF，没有正确区分

**原因**:
- 可能使用了旧版本代码（逻辑相反）
- 后处理未正确运行

**解决方案**:
- 使用最新版本代码（已修复）
- 重新运行完整流程

### 3. Dif 列为空
**问题**: Dif 列没有数据

**原因**: 预处理未运行或失败

**解决方案**:
```bash
# 单独运行预处理
python run_tawa.py --mode preprocess
```

### 4. TO item 列为空
**问题**: TO item 列没有填充

**原因**:
- SAP LT12 中找不到对应的 TO
- Article 编号不匹配
- SAP 连接失败

**解决方案**:
- 检查 TO 号码是否正确
- 在 SAP 中手工验证 LT12 能否查到
- 检查 SAP 连接状态

---

## 🔍 数据质量验证

### 使用验证工具
```python
from src.utils.data_quality_validator import validate_csv_quality

result = validate_csv_quality("data/inbox/OCR_for_Picking_New.csv")
```

### 验证项目
1. ✅ 必需列是否存在
2. ✅ Picked 数量对齐检查
3. ✅ 数量合理性检查（负数、异常比率）
4. ✅ 缺失值检查
5. ✅ Dif 列计算验证
6. ✅ Operation 值合法性检查

---

## 📌 最佳实践

### 1. 完整流程顺序
```bash
# 方式1: 完整流程（推荐）
python run_tawa.py --mode full

# 方式2: 分步执行
python run_tawa.py --mode preprocess    # 步骤1: 预处理
python run_tawa.py --mode simple        # 步骤2: 主处理
python run_tawa.py --mode postprocess   # 步骤3: 后处理
```

### 2. 数据验证
```bash
# 运行前验证
python -c "from src.utils.data_quality_validator import validate_csv_quality; validate_csv_quality('data/inbox/OCR_for_Picking_New.csv')"
```

### 3. 测试模式
```bash
# 使用 dry-run 模式测试（不调用真实SAP）
python run_tawa.py --mode simple --dry-run
```

---

## 📚 相关文档

- [工作流程改进说明](WORKFLOW_IMPROVEMENTS.md)
- [列说明](../data/inbox/README_CSV_COLUMNS.md)
- [快速使用指南](../快速使用指南_更新版.txt)
- [文件路径说明](../文件路径说明_双CSV架构.md)

---

## 🆘 获取帮助

如果遇到问题：
1. 查看本文档的"常见问题"部分
2. 运行数据质量验证工具
3. 检查日志文件: `logs/ecq_run_log.csv`
4. 查看状态报告: `reports/ecq/sap_status.json`

---

**最后更新**: 2024-10-15  
**版本**: 2.0


