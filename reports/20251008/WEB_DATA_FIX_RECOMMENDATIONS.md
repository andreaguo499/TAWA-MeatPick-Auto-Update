# 网页数据显示修复建议

## 问题总结
用户发现CSV文件中的数字与PDF对应正确，但网页上显示的数字不对。

## 根本原因分析

### 1. 数据格式问题
- **JSON存储格式**: 使用欧洲格式 `"61,62"` (逗号作为小数点)
- **CSV显示格式**: 使用英文格式 `61.62` (点作为小数点)
- **网页处理**: API转换时可能没有正确处理格式差异

### 2. 数据来源差异
- **CSV数据**: 直接从Gemini JSON输出生成，数据路径简单
- **网页数据**: 经过数据库存储和API多层转换，数据路径复杂

### 3. 处理逻辑差异
网页API使用了额外的处理逻辑：
- `picked_overrides` 数组 (裁剪图像OCR结果)
- `handwritten_qty2` 数组 (手写数量识别)
- `_clean_numeric_value` 函数的数据清理

## 具体修复建议

### 1. 修复数据格式问题

#### 在 `_clean_numeric_value` 函数中添加欧洲格式支持：
```python
def _clean_numeric_value(self, value: Any) -> float:
    """Clean and convert a value to float, handling various text formats"""
    if value is None:
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        # Remove common non-numeric characters and clean the string
        cleaned = value.strip()
        
        # Handle European format (comma as decimal separator)
        if ',' in cleaned and '.' not in cleaned:
            # European format: 61,62 -> 61.62
            cleaned = cleaned.replace(',', '.')
        
        # Remove trailing letters (like 't', 'kg', 'lb', etc.)
        import re
        cleaned = re.sub(r'[a-zA-Z]+$', '', cleaned)
        
        # Remove commas and other separators, keep decimal point
        cleaned = cleaned.replace(',', '').replace(' ', '')
        
        try:
            return float(cleaned) if cleaned else 0.0
        except ValueError:
            logger.warning(f"Could not convert '{value}' to float, using 0.0")
            return 0.0
    return 0.0
```

### 2. 统一数据源

#### 选项A: 修改网页API使用与CSV相同的数据源
```python
# 在 _convert_doc_to_dict 方法中
# 直接使用 Gemini 原始输出，跳过复杂的处理逻辑
picked_value_final = picked_value_whole_page  # 使用原始值
```

#### 选项B: 改进CSV生成器使用与网页相同的数据处理
```python
# 在 simple_line_mapping_generator.py 中
# 应用与网页API相同的处理逻辑
```

### 3. 添加数据验证

#### 创建数据一致性检查工具：
```python
def validate_data_consistency(csv_data, web_api_data):
    """验证CSV和网页API数据的一致性"""
    differences = []
    for item in csv_data:
        # 查找对应的网页数据
        web_item = find_corresponding_web_item(item, web_api_data)
        if web_item:
            # 比较关键字段
            if abs(item['AI_Picked'] - web_item['Picked']) > 0.01:
                differences.append({
                    'Line#': item['Line#'],
                    'CSV_Picked': item['AI_Picked'],
                    'Web_Picked': web_item['Picked'],
                    'Difference': item['AI_Picked'] - web_item['Picked']
                })
    return differences
```

### 4. 调试信息增强

#### 在网页API中添加调试信息：
```python
# 在 _convert_doc_to_dict 方法中添加调试日志
logger.debug(f"Line {line_no}: Original={picked_value_whole_page}, "
             f"Override={picked_overrides_value}, "
             f"Final={picked_value_final}")
```

## 推荐的修复步骤

### 第一步: 修复格式问题
1. 更新 `_clean_numeric_value` 函数支持欧洲格式
2. 测试数据转换是否正确

### 第二步: 验证数据一致性
1. 运行数据对比工具
2. 确认格式修复后数据一致

### 第三步: 统一处理逻辑
1. 决定使用哪种数据源作为标准
2. 修改相应的代码以保持一致性

### 第四步: 添加监控
1. 添加数据一致性检查
2. 定期验证数据准确性

## 预期结果

修复后应该达到：
- ✅ CSV和网页显示相同的数字
- ✅ 正确处理欧洲格式数字
- ✅ 数据源一致性
- ✅ 可追溯的数据处理流程

## 测试验证

修复后请验证：
1. 运行 `python data_comparison_tool.py` 应该显示 "✅ 未发现数据差异"
2. 网页上显示的数字应该与CSV文件一致
3. 所有数字格式应该正确显示（英文小数点格式）
