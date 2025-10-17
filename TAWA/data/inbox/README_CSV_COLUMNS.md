# OCR_for_Picking_New.csv - Column Reference

## ColumnDescription (Column Description)

| Column名 | Description | Data来源 | Example |
|-----|------|---------|------|
| Page Number | Page Number | 手工/OCR | 1 |
| TO | 转储订单Number | 手工/OCR | 2612000 |
| **TO item** | TO Line ItemNumber | **自动Fill（SAP LT12）** | 1 |
| OB | 外向Delivery NoteNumber | 手工/OCR | 801313038 |
| Ship To | 收货地点 | 手工/OCR | 1009-CA |
| Item | OB Line ItemNumber | 手工/OCR | (空白) |
| Article | Material Number | 手工/OCR | 1320070 |
| UOM | 计量Unit | 手工/OCR | LB |
| Ordered | Order Quantity | 手工/OCR | 1 |
| Picked | Picked Quantity | 手工/OCR | 69.3 |
| **Operation** | Confirmationoperations结果 | **自动Fill（LT11 ConfirmationAfter）** | POST / DIFFERENCE / TO RECREATE |
| **Dif** | QuantityDifference | **自动Calculate（Ordered - Picked）** | -68.3 |
| Transfer Order Number | 新Create的 TO Number | 未实现 | (空白) |
| Transfer order item | 新Create的 TO item | 未实现 | (空白) |

---

## 自动FillDescription

### 1. TO item Column
- **何时Fill**: 预Processing阶段
- **Data来源**: SAP LT12
- **匹配逻辑**: Based on TO Number Code和 Article（Material Number）匹配
- **如何触发**: 
  ```bash
  # 方法1: Run完整Workflow（自动Execute）
  python -m src.orchestrator_legacy.main
  
  # 方法2: 单独Run预Processing
  python -m src.orchestrator_legacy.preprocess_csv
  ```

### 2. Operation Column
- **何时Fill**: AfterProcessing阶段
- **Data来源**: LT11 Confirmation结果（From run_log.csv）
- **可能的Value**:
  - `POST`: 正常Confirmation（Picked = Ordered）
  - `DIFFERENCE`: 带DifferenceConfirmation（Picked < Ordered）
  - `TO RECREATE`: Need Rebuild TO（Picked > Ordered 或 Picked = 0）
- **如何触发**:
  ```bash
  # Run完整Workflow（自动Execute）
  python -m src.orchestrator_legacy.main
  ```

### 3. Dif Column
- **何时Fill**: 预Processing阶段
- **Calculate公式**: `Dif = Ordered - Picked`
- **含义**:
  - `Dif > 0`: Short Pick（订单量 > Picking量）
  - `Dif = 0`: 精确Picking
  - `Dif < 0`: Over Pick（Picking量 > 订单量）
- **高级模式**: 启用 SAP InventoryCheck时，如果 `Picked > Available Stock`，则 `Dif = Picked - Available Stock`

---

## DataExample

### Processing前
```csv
Page Number,TO,TO item,OB,Ship To,Item,Article,UOM,Ordered,Picked,Operation,Dif,Transfer Order Number,Transfer order item
1,2612000,,801313038,1009-CA,,1320070,LB,1,69.3,,,,
1,2612000,,801313038,1009-CA,,1320550,LB,2,58.6,,,,
```

### 预After Processing（TO item 和 Dif 已Fill）
```csv
Page Number,TO,TO item,OB,Ship To,Item,Article,UOM,Ordered,Picked,Operation,Dif,Transfer Order Number,Transfer order item
1,2612000,1,801313038,1009-CA,,1320070,LB,1,69.3,,-68.3,,
1,2612000,2,801313038,1009-CA,,1320550,LB,2,58.6,,-56.6,,
```

### AfterAfter Processing（Operation 已Fill）
```csv
Page Number,TO,TO item,OB,Ship To,Item,Article,UOM,Ordered,Picked,Operation,Dif,Transfer Order Number,Transfer order item
1,2612000,1,801313038,1009-CA,,1320070,LB,1,69.3,TO RECREATE,-68.3,,
1,2612000,2,801313038,1009-CA,,1320550,LB,2,58.6,TO RECREATE,-56.6,,
```

---

## Operation Value决策逻辑

| Picked vs Ordered | Operation | SAP LT11 operations |
|------------------|-----------|-------------|
| Picked = 0 | TO RECREATE | ConfirmationQuantity = 0，Difference标识 = 2 |
| Picked = Ordered | POST | ConfirmationQuantity = Ordered，无Difference标识 |
| Picked > Ordered | TO RECREATE | ConfirmationQuantity = 0，Difference标识 = 2 |
| Picked < Ordered | DIFFERENCE | ConfirmationQuantity = Picked，Difference标识 = 2 |

---

## 汇总规则

Create汇总File `OCR_for_Picking_New_summary.csv` 时：
- by **OB** 和 **Item** grouping
- QuantityField（Ordered, Picked, Dif）求和
- **特殊规则**: 如果同一组中有任何一Row是 `TO RECREATE`，整组都标记为 `TO RECREATE`

---

## 故障排查

### Issue: TO item Column为空
**Original因**: 预Processing未Run或Failed  
**解决**: 
1. Ensure SAP GUI 正在Run
2. Check配置 `run_preprocessing: true`
3. 手动Run: `python -m src.orchestrator_legacy.preprocess_csv`

### Issue: Operation Column为空
**Original因**: AfterProcessing未Run或 run_log.csv 不存在  
**解决**: 
1. Ensure主Processing已Run
2. Check `logs/ecq_run_log.csv` 是否存在
3. Check配置 `run_postprocessing: true`

### Issue: Dif Column为空或Error
**Original因**: 预Processing未Run或 Ordered/Picked Column有无效Data  
**解决**: 
1. Check Ordered 和 Picked Column是否为数Value
2. 手动Run: `python -m src.orchestrator_legacy.preprocess_csv`

---

## 相关文档

- 完整Description: `../../IMPLEMENTATION_SUMMARY.md`
- Details文档: `../../docs/IssueSolution_中文.md`
- 英文文档: `../../docs/WORKFLOW_IMPROVEMENTS.md`

---

**最After更新**: 2025-10-15

