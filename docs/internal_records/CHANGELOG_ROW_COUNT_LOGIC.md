# 切图循环基数逻辑修改说明

## 修改日期
2025-10-08

## 修改目标
还原并改进切图循环基数逻辑，使用 `row_count = max(len(row_boxes2), ocr_row_count, len(LLM Items))` 作为循环基数，并对不足的 Items 补占位。

## 核心改动

### 1. 新增 OCR 行数检测 (第937-974行)
```python
# 通过聚类表格区域的OCR token y坐标来检测行数
ocr_row_count = 0
try:
    # OCR masked_image 获取文本位置
    gray = cv2.cvtColor(np.array(masked_image), cv2.COLOR_RGB2GRAY)
    ocr_data = pytesseract.image_to_data(gray, output_type=pytesseract.Output.DICT)
    
    # 收集表格区域（header下方，页面左半部分）的y坐标
    table_y_positions = []
    for i, txt in enumerate(ocr_data.get('text', [])):
        if txt.strip() and x_pos < half_w and y_pos > header_bottom:
            table_y_positions.append(y_pos + h_pos // 2)
    
    # 聚类y坐标计算行数
    if table_y_positions:
        # 使用header高度作为聚类容忍度
        tolerance = h2
        # 聚类逻辑...
        ocr_row_count = len(clusters)
except Exception as e:
    ocr_row_count = 0
```

**作用:** 通过OCR识别的文本位置独立计算行数，作为第三个数据源

### 2. 计算最终行数 (第976-979行)
```python
# 从三个来源取最大值
row_count = max(num_detected_rows, ocr_row_count, num_llm_items)
print(f"📏 Row count sources: detected_rows={num_detected_rows}, ocr_rows={ocr_row_count}, llm_items={num_llm_items}")
print(f"📏 Final row_count = max({num_detected_rows}, {ocr_row_count}, {num_llm_items}) = {row_count}")
```

**来源说明:**
- `num_detected_rows`: 基于表格线检测的行数 (来自 `row_boxes2`)
- `ocr_row_count`: 基于OCR文本位置聚类的行数
- `num_llm_items`: LLM提取的Items数量

**逻辑:** 取三者最大值，确保不遗漏任何行

### 3. LLM Items 补占位 (第981-998行)
```python
if num_llm_items < row_count:
    items_to_add = row_count - num_llm_items
    print(f"⚠️ Padding {items_to_add} placeholder items to LLM Items")
    
    if 'Items' not in llm_analysis:
        llm_analysis['Items'] = []
    
    # 添加占位符
    for i in range(items_to_add):
        placeholder_item = {
            "Line#": {"value": None, "confidence": 0.0},
            "Item": {"value": f"PLACEHOLDER_{num_llm_items + i + 1}", "confidence": 0.0},
            "Qty Order": {"value": None, "confidence": 0.0},
            "UOM": {"value": None, "confidence": 0.0},
            "Picked": {"value": None, "confidence": 0.0}
        }
        llm_analysis['Items'].append(placeholder_item)
```

**作用:** 当LLM识别的Items少于实际行数时，补充占位符以保持对齐

### 4. 循环基数更新 (第1039行, 第1145行)
**原本:**
```python
for idx in range(num_items):  # 仅基于LLM Items数量
```

**现在:**
```python
for idx in range(row_count):  # 基于三个来源的最大值
```

**影响范围:**
- 第一个循环 (Picked列切图): 第1039行
- 第二个循环 (第二手写列切图): 第1145行

### 5. 统计日志改进 (第1137-1138行)
**原本:**
```python
print(f"📊 Page {page_num}: items={num_items}, crops={num_crops}, missing={num_missing}")
```

**现在:**
```python
print(f"📊 Page {page_num}: row_count={row_count}, crops={num_crops}, llm_items={num_llm_items}, detected_rows={num_detected_rows}, ocr_rows={ocr_row_count}")
```

**改进:** 显示所有数据源的详细信息，便于调试

### 6. 修复缺失变量 (第48-53行)
```python
# Google Vision API availability flag
try:
    from google.cloud import vision
    GOOGLE_VISION_AVAILABLE = True
except ImportError:
    GOOGLE_VISION_AVAILABLE = False
```

**作用:** 修复 `GOOGLE_VISION_AVAILABLE` 未定义的警告

## 逻辑流程图

```
开始处理PDF页面
    ↓
检测表格网格 → num_detected_rows (row_boxes2)
    ↓
OCR文本聚类 → ocr_row_count
    ↓
LLM提取 → num_llm_items
    ↓
计算 row_count = max(num_detected_rows, ocr_row_count, num_llm_items)
    ↓
num_llm_items < row_count?
    ├─ 是 → 补充占位符至 row_count 个
    └─ 否 → 继续
    ↓
for idx in range(row_count):
    ├─ 计算行位置 (检测或估算)
    ├─ 裁剪 Picked 列
    └─ 裁剪第二手写列
    ↓
保存结果
```

## 优势

1. **更鲁棒**: 三个数据源互补，降低单一来源失败的风险
2. **更准确**: 即使LLM漏识别，OCR或表格检测也能补充
3. **可追溯**: 详细日志记录每个来源的数值
4. **数据对齐**: 占位符确保 Items 数组与切图数量一致

## 示例输出

```
📊 OCR detected 12 text rows in table area
📏 Row count sources: detected_rows=10, ocr_rows=12, llm_items=11
📏 Final row_count = max(10, 12, 11) = 12
⚠️ Padding 1 placeholder items to LLM Items (current: 11, target: 12)
✅ LLM Items padded to 12 items
📏 Average row height: 45.2, Detected rows: 10, Total row_count: 12
🔍 DEBUG: Saved crop for page 1, row 1 at ...
...
📊 Page 1: row_count=12, crops=12, llm_items=12, detected_rows=10, ocr_rows=12
```

## 影响范围

- ✅ `process_pdf()` 方法
- ✅ Picked列切图循环
- ✅ 第二手写列切图循环
- ✅ LLM分析结果的Items数组
- ✅ 统计日志输出

## 测试建议

1. **场景1**: LLM识别完整，OCR/检测行数更多
   - 验证：占位符正确添加
   
2. **场景2**: 表格检测失败，依赖OCR行数
   - 验证：OCR聚类准确性
   
3. **场景3**: 三个来源数值相同
   - 验证：无占位符添加，循环正常

4. **场景4**: OCR聚类失败 (ocr_row_count=0)
   - 验证：回退到 max(detected_rows, llm_items)

## 向后兼容性

✅ **完全兼容**: 当三个来源一致时，行为与原逻辑相同
✅ **增强模式**: 当来源不一致时，提供更完整的处理

---

**修改完成日期:** 2025-10-08  
**修改人员:** AI Assistant  
**审核状态:** 待测试

