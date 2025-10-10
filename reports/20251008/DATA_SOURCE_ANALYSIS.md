# 数据来源分析报告

## 问题描述
用户发现CSV文件中的数字与PDF对应正确，但网页上显示的数字不对。

## 数据来源对比分析

### 1. CSV文件数据来源
**文件**: `line_mapping_report_unknown_20251008_002955.csv`
**数据来源**: 直接从Gemini LLM的JSON输出文件解析
**处理流程**:
```
PDF → Gemini LLM → JSON文件 → CSV报告生成器
```

**关键字段**:
- `AI_Picked`: 直接从JSON中的`Picked.value`字段获取
- `Confidence`: 从JSON中的`Picked.confidence`字段获取
- `Qty_Order`: 从JSON中的`Qty Order.value`字段获取

### 2. 网页数据来源
**数据来源**: 数据库中的任务记录，经过复杂的转换处理
**处理流程**:
```
PDF → Gemini LLM → JSON文件 → 数据库存储 → API转换 → 网页显示
```

**关键转换逻辑** (在`_convert_doc_to_dict`方法中):

#### 2.1 初始Picked值获取
```python
# 从整页Gemini结果获取初始Picked值
picked_value_whole_page = item.get("Picked", {}).get("value")
picked_value_whole_page = self._clean_numeric_value(picked_value_whole_page)
```

#### 2.2 特殊处理逻辑
```python
# 特殊处理：当UOM=CV时，使用handwritten_qty2的值替换Picked值
if uom == "CV" and item_index < len(handwritten_qty2):
    handwritten_data = handwritten_qty2[item_index]
    if handwritten_data.get("value") is not None:
        picked_value_final = handwritten_data["value"]
elif uom == "LB" and item_index < len(picked_overrides):
    # 使用裁剪图像结果（更准确）作为优先级
    picked_overrides_data = picked_overrides[item_index]
    if picked_overrides_data.get("value") is not None:
        picked_value_final = picked_overrides_data["value"]
```

#### 2.3 Selection数组构建
```python
# 构建selection数组
selection.append(self._clean_numeric_value(picked_value_final))

# 只有在有意义的差异时才添加第二个选择
if (uom == "LB" and 
    item_index < len(picked_overrides) and 
    picked_overrides[item_index].get("value") is not None and
    picked_value_whole_page != self._clean_numeric_value(picked_overrides[item_index]["value"]) and
    self._clean_numeric_value(picked_overrides[item_index]["value"]) != 0):
    selection.append(self._clean_numeric_value(picked_overrides[item_index]["value"]))
```

## 数据差异的根本原因

### 1. 数据来源不同
- **CSV**: 直接使用Gemini原始输出
- **网页**: 使用经过多层处理的数据库数据

### 2. 处理逻辑不同
- **CSV**: 简单的字段提取
- **网页**: 复杂的业务逻辑，包括：
  - `handwritten_qty2`数组处理（用于UOM=CV）
  - `picked_overrides`数组处理（用于UOM=LB）
  - 多重数据源优先级选择
  - 数据清理和转换

### 3. 字段映射不同
- **CSV中的`AI_Picked`**: 直接来自`Picked.value`
- **网页中的`Picked`**: 经过业务逻辑处理后的最终值
- **网页中的`Selection`**: 包含多个候选值的数组

## 具体差异示例

根据您提供的图片描述，网页上显示的数据包括：

### Qty Image列
- 这些是原始图像识别数据，可能来自`picked_crops_bboxes`
- 与CSV中的`AI_Picked`字段可能不同

### Selection列
- 包含多个候选值（如`13.2 13.2`）
- 来自`selection`数组，包含处理后的多个数据源

### Picked列
- 最终确定的拣货数量
- 经过业务逻辑处理后的值

## 解决方案建议

### 1. 数据一致性检查
需要验证以下数据源的一致性：
- `Picked.value` (Gemini原始输出)
- `picked_overrides` (裁剪图像OCR结果)
- `handwritten_qty2` (手写数量识别)

### 2. 调试信息添加
在网页API中添加调试信息，显示：
- 原始Gemini值
- 裁剪图像OCR值
- 最终确定值
- 选择原因

### 3. 数据验证
创建一个数据验证工具，对比：
- CSV报告数据
- 数据库原始数据
- 网页显示数据

## 技术细节

### 关键代码位置
1. **CSV生成**: `simple_line_mapping_generator.py`
2. **网页数据转换**: `api/task_review_handler.py` 的 `_convert_doc_to_dict` 方法
3. **图像映射**: `_build_line_based_image_mapping` 方法

### 数据流向
```
PDF → Gemini → JSON → Database → API → Frontend
  ↓
CSV Generator (直接读取JSON)
```

这解释了为什么CSV数据与PDF对应正确，而网页数据经过多层处理后可能出现差异。
