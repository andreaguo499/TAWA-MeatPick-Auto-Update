# Bug Fix: Loop1 Item Column Mapping Issue

## 问题描述

Loop1 在执行 LT21 查询后，无法将 Item 数据正确写入 CSV 文件的 `Item` 列。

### 根本原因

在 `main.py` 中，Loop1 使用了错误的列名映射：

**错误代码 (修复前):**
```python
# Line 349 (old)
ob_col, ob_item_col = self.cm.get("ob_number", "ob_number"), self.cm.get("ob_item", "ob_item")
```

这导致：
1. 代码查找 `ob_item` 键，但 `column_map.yml` 中不存在该键
2. 使用默认值 `"ob_item"`，将数据写入错误的列
3. CSV 中的 `Item` 列保持空白，而 `ob_item` 列被填充

### 列结构对比

#### 修复前的 CSV 结构:
```csv
Page Number,TO,TO item,OB,Ship To,Item,Article,UOM,Ordered,Picked,Operation,Dif,Transfer Order Number,Transfer order item,ob_number,ob_item,operation
1,2611988,1,801312131,1006-CA,,1330055,LB,0.5,1.4,,,,,,50,TORECREATE
                                       ↑ 空的                                                            ↑ 被写入这里 (错误)
```

#### 修复后的 CSV 结构:
```csv
Page Number,TO,TO item,OB,Ship To,Item,Article,UOM,Ordered,Picked,Operation,Dif,Transfer Order Number,Transfer order item
1,2611988,1,801312131,1006-CA,50,1330055,LB,0.5,1.4,TORECREATE,,,
                                ↑ 正确写入这里
```

## 修复方案

### 1. 修正 `main.py` 中的列映射 (Line 349)

**修复后:**
```python
ob_col, ob_item_col = self.cm.get("delivery", "OB"), self.cm.get("posnr_hint", "Item")
op_col = self.cm.get("operation", "Operation")
```

### 2. 修正 `_ensure_cols` 方法 (Line 231)

**修复后:**
```python
need = [
    self.cm["to_number"], self.cm["to_item"], self.cm["picked_qty"], self.cm["order_qty"],
    self.cm.get("delivery", "OB"), self.cm.get("posnr_hint", "Item"),
    self.cm.get("operation", "Operation"),
]
```

### 3. 清理冗余列

从 CSV 中移除以下冗余列：
- `ob_number` (重复的 OB 列)
- `ob_item` (错误的 Item 列)
- `operation` (小写的 Operation 列)

## 配置文件映射

### `config/column_map.yml` 中的正确映射:
```yaml
columns:
  to_number: TO          # TO 号码
  to_item: TO item       # TO 项目
  order_qty: Ordered     # 订单数量
  picked_qty: Picked     # 拣货数量
  delivery: OB           # OB 号码
  posnr_hint: Item       # Item 号码 ← 正确的 Item 列映射
  operation: Operation   # 操作类型 (默认值)
```

## 测试验证

### 运行测试:
```bash
# 1. 列映射测试 (已通过)
python test_loop1_fix.py

# 2. Dry run 测试
python main.py --dry-run

# 3. 实际运行
python main.py
```

### 预期结果:
- LT21 查询成功获取 Item 号码
- Item 数据写入 CSV 的 `Item` 列
- 不再出现冗余列 (`ob_number`, `ob_item`, `operation`)

## 影响范围

### 修改的文件:
1. `main.py` - 修正列映射逻辑
2. `data/inbox/OCR_for_Picking_New.csv` - 清理冗余列

### 不受影响:
- `config/column_map.yml` - 配置文件保持不变
- 其他 Loop (Loop2, Loop3) - 不受影响
- VBS 脚本 - 不受影响

## 修复日期
2025-10-09

## 修复人员
AI Assistant (Claude Sonnet 4.5)

---

**注意:** 修复后需要重新运行 Loop1 以正确填充 Item 列数据。

