# Catchweight 规则处理实现文档

## 概述

本文档描述了 Phase 3: Outbound Delivery Update 中 Catchweight 规则处理的完整实现，包括：

- UOM = LB 的手写重量处理
- UOM ≠ LB 的手写 vs 打印数量比较
- 物料号定位逻辑
- 特定异常处理（有机鸡肉、肉类短缺）
- 多 TO 到单 OB 的处理逻辑
- 库存重量更新

## 核心功能

### 1. Catchweight 规则处理 (`services/catchweight_rules.py`)

#### 主要功能
- **UOM = LB**: 直接使用手写重量
- **UOM ≠ LB**: 比较手写与打印数量，手写 > 打印时跳过并标记异常
- **有机鸡肉特殊处理**: 手写 < 打印时使用实际重量，剩余数量标记为手动审核
- **肉类短缺处理**: 自动记录到肉类短缺报告

#### 关键方法
```python
def process_catchweight_rule(material, uom, handwritten_qty, printed_qty, ob_number, to_number=None)
```

#### 处理逻辑
1. **LB 单位**: 使用手写重量
2. **非 LB 单位**:
   - 手写 ≤ 打印: 使用手写数量
   - 手写 > 打印: 跳过并标记异常
3. **有机鸡肉**: 手写 < 打印时标记剩余数量
4. **肉类材料**: 短缺时记录到报告

### 2. 物料号定位逻辑 (`services/vl02n.py`)

#### 新增功能
- `locate_material_in_ob(ob, material)`: 在 OB 中按物料号定位项目
- 返回项目号、UOM、订购数量等信息
- 支持 dry-run 模式

#### 实现方式
- 遍历 OB 项目列表
- 匹配物料号
- 返回项目详细信息

### 3. 多 TO 聚合处理 (`services/multi_to_aggregator.py`)

#### 主要功能
- 多个 TO 聚合到单个 OB
- TO 数量统计
- 按物料和 UOM 分组
- 应用 Catchweight 规则

#### 关键方法
```python
def aggregate_tos_to_ob(ob_number, to_data)
def get_to_statistics(to_data)
def validate_to_aggregation(ob_number, to_data)
```

### 4. 异常处理与报告

#### 异常类型
- `HANDWRITTEN_EXCEEDS_PRINTED`: 手写数量超过打印数量
- `ORGANIC_CHICKEN_RESIDUAL`: 有机鸡肉剩余数量
- `MEAT_SHORTAGE`: 肉类短缺
- `MATERIAL_NOT_FOUND`: 物料未找到

#### 报告生成 (`reports/exception_report_generator.py`)
- 异常汇总报告
- 有机鸡肉报告
- 肉类短缺报告
- 手写超过打印报告
- Phase 3 活动报告

### 5. Phase 3 集成 (`orchestrator/phase3_catchweight.py`)

#### 完整流程
1. 加载配置和输入数据
2. 按 OB 分组处理
3. 应用 Catchweight 规则
4. 定位物料在 OB 中的位置
5. 更新交货单数量
6. 处理异常和报告
7. 更新库存重量（LB 物料）

## 使用方法

### 1. 运行 Phase 3 处理

```bash
# 使用默认配置
python orchestrator/phase3_catchweight.py

# 指定 dry-run 模式
python orchestrator/phase3_catchweight.py --dry-run true

# 处理特定 OB
python orchestrator/phase3_catchweight.py --ob-number 1234567890

# 使用自定义输入文件
python orchestrator/phase3_catchweight.py --input-file data/picked_items.csv
```

### 2. 运行集成版本（Phase 2-4）

```bash
# 运行完整的 Phase 2-4 流程（包含 Catchweight 规则）
python orchestrator/phase2_4.py --dry-run true
```

### 3. 生成异常报告

```bash
# 从运行日志生成异常报告
python reports/exception_report_generator.py D:/File/AI/TAWA/logs/ecq_run_log_backup.csv

# 指定报告名称
python reports/exception_report_generator.py D:/File/AI/TAWA/logs/ecq_run_log_backup.csv "Custom_Report.xlsx"
```

### 4. 测试功能

```bash
# 运行完整测试套件
python test_catchweight_functionality.py
```

## 配置说明

### 配置文件 (`config/config.yml`)

```yaml
guards:
  dry_run: true  # 启用 dry-run 模式

warehouse_default: "SC1"  # 默认仓库

logging:
  run_log: "D:/File/AI/TAWA/logs/ecq_run_log_backup.csv"  # 运行日志路径
```

### 物料配置

在 `services/catchweight_rules.py` 中配置：

```python
# 有机鸡肉物料列表
organic_chicken_materials = [
    "ORGANIC_CHICKEN_001",
    "ORGANIC_CHICKEN_002", 
    "ORG_CHK_",
    "CHICKEN_ORG_"
]

# 肉类物料列表
meat_materials = [
    "BEEF_",
    "PORK_", 
    "CHICKEN_",
    "LAMB_",
    "TURKEY_",
    "MEAT_"
]
```

## 输入数据格式

### 运行日志格式
CSV 文件包含以下列：
- `timestamp`: 时间戳
- `phase`: 阶段（"3" 表示 Phase 3）
- `ob`: 交货单号
- `to`: 传输订单号
- `item`: 项目号
- `material`: 物料号
- `order_qty`: 订购数量
- `picked_qty`: 拣货数量
- `uom`: 单位
- `action`: 操作类型
- `code`: 结果代码
- `severity`: 严重程度
- `success`: 是否成功
- `message`: 消息
- `artifacts`: 附加信息（JSON 格式）

### 拣货数据格式
```python
picked_items = [
    {
        "material": "CHICKEN_001",
        "uom": "LB",
        "handwritten_qty": 25.5,
        "printed_qty": 25.0,
        "to_number": "2610749",
        "to_item": "001",
        "ob_number": "1234567890"
    }
]
```

## 输出报告

### 异常报告位置
根据记忆规则，报告保存在：
```
D:\File\AI\pmo\code\reports\YYYYMMDD\
```

### 报告类型
1. **Exception_Report_YYYYMMDD_HHMMSS.xlsx**: 主异常报告
2. **meat_shortage_report.xlsx**: 肉类短缺报告
3. **to_aggregation_report_YYYYMMDD_HHMMSS.xlsx**: TO 聚合报告

### 报告内容
- **Exception_Summary**: 异常类型汇总
- **Material_Summary**: 物料异常汇总
- **Organic_Chicken**: 有机鸡肉处理记录
- **Meat_Shortage**: 肉类短缺记录
- **Handwritten_Exceeds**: 手写超过打印记录
- **Phase3_Activities**: 所有 Phase 3 活动
- **Material_Location_Issues**: 物料定位问题

## 错误处理

### 常见错误类型
1. **UI_CONTROL_NOT_FOUND**: SAP UI 控件未找到
2. **AUTH_NOT_AUTHORIZED**: 权限不足
3. **MATERIAL_NOT_FOUND**: 物料未找到
4. **INSUFFICIENT_STOCK**: 库存不足

### 重试机制
- 自动重试最多 3 次
- 记录重试次数和原因
- 最终失败时记录详细错误信息

## 性能考虑

### 优化建议
1. 批量处理多个 OB
2. 使用 dry-run 模式进行测试
3. 定期清理运行日志
4. 监控异常报告生成时间

### 资源使用
- 内存使用：取决于数据量
- 磁盘空间：日志和报告文件
- 网络：SAP 连接（非 dry-run 模式）

## 扩展功能

### 未来增强
1. 实时库存重量更新
2. 更多物料类型支持
3. 自动化异常处理
4. 性能监控和优化
5. 用户界面集成

### 自定义规则
可以通过修改 `CatchweightProcessor` 类来添加自定义规则：

```python
class CustomCatchweightProcessor(CatchweightProcessor):
    def process_catchweight_rule(self, ...):
        # 自定义处理逻辑
        pass
```

## 故障排除

### 常见问题
1. **物料定位失败**: 检查物料号格式和 OB 状态
2. **权限错误**: 确认 SAP 用户权限
3. **报告生成失败**: 检查磁盘空间和路径权限
4. **数据格式错误**: 验证输入数据格式

### 调试模式
启用详细日志：
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### 支持联系
如遇到问题，请检查：
1. 运行日志中的错误信息
2. 异常报告中的详细信息
3. 配置文件设置
4. SAP 系统状态

---

**注意**: 本实现基于 dry-run 模式进行开发，生产环境使用前请充分测试并确保 SAP 系统兼容性。
