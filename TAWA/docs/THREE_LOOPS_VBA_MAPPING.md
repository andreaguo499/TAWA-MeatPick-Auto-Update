# 三个Loop与VBA脚本的对应关系

## 概述

我们的Python实现完全按照 `D:\File\AI\TAWA\data\inbox\Module1.bas` 中的VBA宏流程设计，实现了三个处理循环，与VBA脚本的一一对应关系如下：

## 一一对应关系

### Loop 1（初始 TO 确认，T-code: LT11）

**VBA脚本对应（`D:\File\AI\TAWA\data\inbox\Module1.bas`）：** 第一段 `For i = 2 To lastrow ... 'lt11 to confirm ...`

**规则判定（用Excel第8/9列对比）：**

| VBA条件 | VBA结果 | 我们的实现 | LT11参数 |
|---------|---------|------------|----------|
| `ws.Cells(i,8) = ws.Cells(i,9)` | `signal="POST"` | `action="CONFIRM_POST"` | `NISTA = 订单数量`，直接确认 |
| `ws.Cells(i,8) > ws.Cells(i,9)` | `signal="POSTWITHDIF"` | `action="CONFIRM_POSTWITHDIF"` | `KZDIF=2, NQUIT='S', NISTA = Picked`，差异过账 |
| `ws.Cells(i,8) < ws.Cells(i,9)` | `signal="TORECREATE"` | `action="CONFIRM_TORECREATE"` | `KZDIF=2, NQUIT='S', NISTA=0`，先以0确认，后面重建TO |

**实现文件：** `orchestrators/loop1_confirm.py`
- 调用 `services/lt11.confirm_post / confirm_with_diff / confirm_zero`
- 把返回写 `run_log.csv`
- 添加 `signal` 字段记录决策结果

### Loop 2（改 DN 数量，T-code: LT21 → VL02N）

**VBA脚本对应（`D:\File\AI\TAWA\data\inbox\Module1.bas`）：** 第二段 `For i = 2 To lastrow ... '/nlt21 ... VL02N ... Message 150 ...`

**处理流程：**

1. **LT21：** 由 TO号+Item+仓库(SC1) 取出 VBELN(OB) 与 POSNR
2. **VL02N：** 定位到 OB 的该行，把 LFIMG 改为 Picked(第9列)
3. **Msg150处理：** 状态栏 MessageNumber=150（可用量不足）时：
   - 从状态文本里抽出 available
   - 用它回填 LFIMG
   - `ws.Cells(i,11) = Picked - available` 记录差异

**实现文件：** `orchestrators/loop2_adjust_dn.py`
- 调用 `services/lt21.get_dn_item_by_to` → `services/vl02n.update_delivery`
- 处理 Msg150，解析 available 数量
- 日志写 `IssueType=INSUFFICIENT_STOCK/DIFF_RECORDED`
- 记录 `diff_qty` 字段对应VBA的 `ws.Cells(i,11)`

### Loop 3（重建并批量确认 TO，T-code: LT03 → LT23 → LT11）

**VBA脚本对应（`D:\File\AI\TAWA\data\inbox\Module1.bas`）：** 第三段 `For i = 2 To lastrow ... '/nlt03 ... '/nlt23 ... 导出 ... 二重循环 LT11 确认`

**处理流程：**

1. **按OB分组：** 针对 `signal="TORECREATE"` 的每个 OB（`ws.Cells(i,4)`）只处理一次
2. **LT03：** 根据 OB + 仓库(SC1) 创建新的 TO
3. **LT23：** 选择变式（例里写了 "test"），按 OB 过滤出所有 open TO
4. **导出处理：** VBA脚本（`D:\File\AI\TAWA\data\inbox\Module1.bas`）导出到 `C:\TEMP\TONUMBERXXYY.XLSX` 再复制回模板 M/N 列
5. **LT11确认：** 遍历导出的 (TO, Item)，用 `NISTA=NSOLA` 逐行确认
6. **清理标记：** 清理 M/N 列，标记该 OB `signal2="PROCESSED"`

**实现文件：** `orchestrators/loop3_create_confirm_to.py`
- 调用 `services/lt03.create_to_by_dn` → `services/lt23.list_open_to_by_dn` → `services/lt11.confirm_post(NISTA=NSOLA)`
- 不依赖剪贴板，用 pandas 直接读导出文件或直接从 LT23 屏幕抓值
- 按 OB 分组避免重复创建
- 添加 `signal2="PROCESSED"` 标记

## 列语义对应

**VBA脚本注释（`D:\File\AI\TAWA\data\inbox\Module1.bas`）：** 脚注①说明POST分支把 `NISTA=ws.Cells(i,8)` 并注释"actual quantity is order quantity"

**我们的映射：**
- 第8列(Ordered) = 系统/订单数量 = `row["order_qty"]`
- 第9列(Picked) = 实际拣货数量 = `row["picked_qty"]`

**配置文件：** `config/column_map.yml`
```yaml
columns:
  order_qty: "Ordered"    # 第8列，系统/订单数量
  picked_qty: "Picked"    # 第9列，实际拣货数量
```

## 信号字段对应

**VBA脚本（`D:\File\AI\TAWA\data\inbox\Module1.bas`）：**
- `signal` = "POST"/"POSTWITHDIF"/"TORECREATE"
- `signal2` = "PROCESSED" (Loop3完成标记)

**我们的实现：**
- `run_log.csv` 中添加 `signal` 字段
- Loop3完成后添加 `signal2="PROCESSED"` 字段
- 支持按信号类型过滤和统计

## 差异处理对应

**VBA脚本（`D:\File\AI\TAWA\data\inbox\Module1.bas`）：**
- `ws.Cells(i,11) = Picked - available` 记录Msg150差异

**我们的实现：**
- `run_log.csv` 中添加 `diff_qty` 字段
- `available_qty` 字段记录解析出的可用数量
- `issue_type` 字段标记问题类型（INSUFFICIENT_STOCK/DIFF_RECORDED）

## 测试验证

**测试文件：** `test_simple.py`
- 验证决策逻辑与VBA脚本一致
- 测试Msg150解析功能
- 模拟三个loop的完整工作流程
- 确认按OB分组处理逻辑

**测试结果：**
```
✓ 规则判定与VBA脚本一致 (POST/POSTWITHDIF/TORECREATE)
✓ Msg150解析能正确提取available数量
✓ 三个loop的流程与VBA脚本对应
✓ 按OB分组处理，避免重复创建TO
✓ Signal和Signal2字段正确标记状态
```

## 使用方式

1. **Loop1：** 运行 `orchestrators/loop1_confirm.py`
2. **Loop2：** 运行 `orchestrators/loop2_adjust_dn.py`（自动读取Loop1的TORECREATE记录）
3. **Loop3：** 运行 `orchestrators/loop3_create_confirm_to.py`（自动读取Loop1的TORECREATE记录）

或者使用集成测试：`python test_simple.py`

## 总结

我们的Python实现完全按照 `D:\File\AI\TAWA\data\inbox\Module1.bas` 中的VBA宏流程设计，保持了：
1. **相同的决策逻辑** - 三个分支的判定规则
2. **相同的处理流程** - LT11→LT21→VL02N→LT03→LT23→LT11
3. **相同的参数设置** - KZDIF=2, NQUIT='S', NISTA值设置
4. **相同的数据记录** - signal字段、差异记录、处理标记
5. **相同的分组策略** - 按OB分组避免重复处理

这样确保了从 `D:\File\AI\TAWA\data\inbox\Module1.bas` 的VBA脚本迁移到Python实现后，业务逻辑和处理结果完全一致。

